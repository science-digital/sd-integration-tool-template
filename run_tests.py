"""Runs the integration tests against each of the service targets.

Three scenarios are supported, selected with the same options the tests take:

    python3 run_tests.py                                      # against the inbuilt service (started by the test fixture)
    python3 run_tests.py --service-target=ivcap               # against the service deployed on IVCAP
    python3 run_tests.py --service-url=http://localhost:8080  # against an already-running service
    python3 run_tests.py --service-target=all                 # all three scenarios in sequence

For the all-scenarios run the script starts the service itself for the external-service scenario and cleans it
up afterwards.

The runner is reusable: a dependent repo's run_tests.py can load this module and call main() with its own
TestRunConfiguration.
"""

from typing import Final
from dataclasses import dataclass

import argparse
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from test_utils.service_client import wait_until_ready


#: Root of the repo, used as the working directory for every command.
REPO_ROOT: Final[Path] = Path(__file__).resolve().parent

#: The commands each scenario runs, from the repo root.
IVCAP_TESTS_COMMAND: Final[str] = "poetry run pytest --service-target=ivcap"
INBUILT_SERVICE_TESTS_COMMAND: Final[str] = "poetry run pytest"
EXTERNAL_SERVICE_TESTS_COMMAND: Final[str] = "poetry run pytest --service-url={service_url}"
START_SERVICE_COMMAND: Final[str] = "poetry ivcap run -- --port 8080"

#: Where the service started for the external-service scenario is reached; mirrors test_utils.framework.
DEFAULT_SERVICE_URL: Final[str] = "http://localhost:8080"
SERVICE_STARTUP_TIMEOUT_SECONDS: Final[int] = 60
SERVICE_SHUTDOWN_TIMEOUT_SECONDS: Final[int] = 10

#: Values of the --service-target option; url and ivcap mean the same as they do for the tests.
SERVICE_TARGET_URL: Final[str] = "url"
SERVICE_TARGET_IVCAP: Final[str] = "ivcap"
SERVICE_TARGET_ALL: Final[str] = "all"


@dataclass(frozen=True)
class TestRunConfiguration:
    # Directory the test commands run from.
    tests_directory: Path
    # Directory the service start command runs from (the service repo, which may differ from tests_directory).
    service_repo_directory: Path
    ivcap_tests_command: str
    inbuilt_service_tests_command: str
    # Must contain a {service_url} placeholder.
    external_service_tests_command: str
    start_service_command: str = START_SERVICE_COMMAND


#: Configuration to run this repo's own tests.
SERVICE_REPO_CONFIGURATION: Final[TestRunConfiguration] = TestRunConfiguration(
    tests_directory=REPO_ROOT,
    service_repo_directory=REPO_ROOT,
    ivcap_tests_command=IVCAP_TESTS_COMMAND,
    inbuilt_service_tests_command=INBUILT_SERVICE_TESTS_COMMAND,
    external_service_tests_command=EXTERNAL_SERVICE_TESTS_COMMAND,
)


def run_tests(command: str, working_directory: Path) -> int:
    print(f"Running: {command}", flush=True)
    return subprocess.run(command.split(), cwd=working_directory).returncode


def run_tests_against_self_started_service(configuration: TestRunConfiguration) -> int:
    service_log = tempfile.NamedTemporaryFile(mode="w", prefix="service-", suffix=".log", delete=False)
    print(f"Starting service with `{configuration.start_service_command}` [Output logged: {service_log.name}]",
          flush=True)
    # start_new_session gives the service its own process group so cleanup can kill the poetry-spawned python
    # child along with poetry itself.
    process = subprocess.Popen(configuration.start_service_command.split(),
                               cwd=configuration.service_repo_directory,
                               stdout=service_log,
                               stderr=subprocess.STDOUT,
                               start_new_session=True)

    try:
        wait_until_ready(DEFAULT_SERVICE_URL, SERVICE_STARTUP_TIMEOUT_SECONDS)
        return run_tests(configuration.external_service_tests_command.format(service_url=DEFAULT_SERVICE_URL),
                         configuration.tests_directory)
    finally:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=SERVICE_SHUTDOWN_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        print(f"Service stopped. Output was written to: {service_log.name}", flush=True)


def run_all_scenarios(configuration: TestRunConfiguration) -> int:
    exit_codes = {
        "ivcap": run_tests(configuration.ivcap_tests_command, configuration.tests_directory),
        "inbuilt service": run_tests(configuration.inbuilt_service_tests_command, configuration.tests_directory),
        "self-started service": run_tests_against_self_started_service(configuration),
    }

    print("\nScenario results:")
    for scenario, exit_code in exit_codes.items():
        print(f"  {scenario}: {'PASSED' if exit_code == 0 else f'FAILED (exit code {exit_code})'}")

    return 0 if all(exit_code == 0 for exit_code in exit_codes.values()) else 1


def main(configuration: TestRunConfiguration) -> int:
    parser = argparse.ArgumentParser(description="Run the integration tests against a service target.")
    parser.add_argument("--service-target",
                        choices=(SERVICE_TARGET_URL, SERVICE_TARGET_IVCAP, SERVICE_TARGET_ALL),
                        default=SERVICE_TARGET_URL,
                        help="Service the tests run against: one reached by URL (started by the test fixture,"
                             " or already running via --service-url), the service deployed on IVCAP,"
                             " or all scenarios in sequence")
    parser.add_argument("--service-url",
                        default=None,
                        help="URL of an already-running service to test against instead of having the test"
                             " fixture start one (only meaningful with --service-target=url)")
    arguments = parser.parse_args()

    if arguments.service_target == SERVICE_TARGET_IVCAP:
        return run_tests(configuration.ivcap_tests_command, configuration.tests_directory)

    if arguments.service_target == SERVICE_TARGET_ALL:
        return run_all_scenarios(configuration)

    if arguments.service_url is not None:
        return run_tests(configuration.external_service_tests_command.format(service_url=arguments.service_url),
                         configuration.tests_directory)

    return run_tests(configuration.inbuilt_service_tests_command, configuration.tests_directory)


if __name__ == "__main__":
    sys.exit(main(SERVICE_REPO_CONFIGURATION))
