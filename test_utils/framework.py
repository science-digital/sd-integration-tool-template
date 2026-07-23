"""Shared pytest layer for integration tests against the service.

Holds the service target selection (--service-target and --service-url options),
the fixture that starts/stops a local service, and the fixture providing a
client for the selected target.
"""

from typing import Final, Generator
from dataclasses import dataclass

import logging
import os
import signal
import subprocess
import tempfile
from pathlib import Path

import pytest

from test_utils.service_client import HttpServiceClient, IVCAPServiceClient, ServiceClientProtocol, wait_until_ready

logger = logging.getLogger(__name__)


#: Root of the service repo (the repo this module lives in), used as the working directory for
#: `poetry ivcap` commands. Correct regardless of which repo the tests run from.
REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

#: URL the fixture-started local service is reached on. Pass --service-url to run the tests against an
#: already-running instance instead of having the fixture start one.
DEFAULT_SERVICE_URL: Final[str] = "http://localhost:8080"

SERVICE_STARTUP_TIMEOUT_SECONDS: Final[int] = 60
SERVICE_SHUTDOWN_TIMEOUT_SECONDS: Final[int] = 10

#: Values of the --service-target pytest option.
SERVICE_TARGET_URL: Final[str] = "url"
SERVICE_TARGET_IVCAP: Final[str] = "ivcap"


@dataclass(frozen=True)
class IVCAPService:
    def __str__(self) -> str:
        return "IVCAP-deployed service"


@dataclass(frozen=True)
class URLService:
    # URL the running service is reached on.
    url: str

    def __str__(self) -> str:
        return f"service at {self.url}"


ServiceConnectionParameters = IVCAPService | URLService


def add_service_target_option(parser: pytest.Parser) -> None:
    """Registers the --service-target and --service-url options; called from each repo's root conftest
    pytest_addoption."""
    parser.addoption(
        "--service-target",
        choices=(SERVICE_TARGET_URL, SERVICE_TARGET_IVCAP),
        default=SERVICE_TARGET_URL,
        help="Service the integration tests run against: one reached by URL (started by the fixture,"
             " or already running via --service-url), or the service deployed on IVCAP",
    )
    parser.addoption(
        "--service-url",
        default=None,
        help="URL of an already-running service to test against instead of having the fixture start one"
             " (only meaningful with --service-target=url)",
    )


@pytest.fixture(scope="session")
def service_connection(request: pytest.FixtureRequest) -> Generator[ServiceConnectionParameters, None, None]:
    # Run tests against external service hosted on IVCAP.
    if request.config.getoption("--service-target") == SERVICE_TARGET_IVCAP:
        logger.info("Using the service deployed on IVCAP, called through the IVCAP CLI")
        yield IVCAPService()
        return

    # Run tests against an existing external service (connect to an already running service via URL).
    service_url = request.config.getoption("--service-url")
    if service_url is not None:
        logger.info(f"Using externally managed service at: {service_url}")
        wait_until_ready(service_url, timeout_seconds=1)
        yield URLService(url=service_url)
        return

    # Start a local service to run tests against.
    service_log = tempfile.NamedTemporaryFile(mode="w", prefix="service-", suffix=".log", delete=False)
    logger.info(f"Starting service with `poetry ivcap run -- --port 8080` [Output logged: {service_log.name}]")
    # start_new_session gives the service its own process group so teardown can kill the poetry-spawned python
    # child along with poetry itself.
    process = subprocess.Popen(["poetry", "ivcap", "run", "--", "--port", "8080"],
                               cwd=REPO_ROOT,
                               stdout=service_log,
                               stderr=subprocess.STDOUT,
                               start_new_session=True)

    try:
        wait_until_ready(DEFAULT_SERVICE_URL, SERVICE_STARTUP_TIMEOUT_SECONDS)
        yield URLService(url=DEFAULT_SERVICE_URL)
    finally:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=SERVICE_SHUTDOWN_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        logger.info(f"Service stopped. Output was written to: {service_log.name}")


@pytest.fixture
def service_client(service_connection: ServiceConnectionParameters) -> Generator[ServiceClientProtocol, None, None]:
    if isinstance(service_connection, IVCAPService):
        yield IVCAPServiceClient(REPO_ROOT)
        return
    yield HttpServiceClient(service_connection.url)
