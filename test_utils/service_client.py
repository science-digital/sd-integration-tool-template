from typing import Any, Final, Optional, Protocol

import json
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


#: Ceiling on a single HTTP request to the service. Deliberately generous; tune it down once the service's
#: typical response time is known.
HTTP_REQUEST_TIMEOUT_SECONDS: Final[int] = 120


class ServiceClientProtocol(Protocol):
    """
    The client interface the step functions rely on. Sends a request to the service and records the outcome (for
    subsequent evaluation). Holds the state between the request and the responce so we can separate action
	from evaluation in our (WHEN and THEN test steps).
    """

    last_status: Optional[int]
    last_result: Optional[dict[str, Any]]

    def send_request(self, body: dict[str, Any]) -> None:
        ...


class HttpServiceClient:
    """
    Thin HTTP client for the service. Posts a request body to the service root and stores the outcome of the most
    recent request for the step functions to assert against. No assertions or test logging live here.
    """

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url
        self.last_status: Optional[int] = None
        self.last_result: Optional[dict[str, Any]] = None

    def send_request(self, body: dict[str, Any]) -> None:
        request = Request(self.base_url,
                          data=json.dumps(body).encode(),
                          headers={"content-type": "application/json"})
        try:
            with urlopen(request, timeout=HTTP_REQUEST_TIMEOUT_SECONDS) as response:
                self.last_status = response.status
                self.last_result = json.loads(response.read().decode())
        except HTTPError as error:
            self.last_status = error.code
            self.last_result = None


class IVCAPServiceClient:
    """
    Client for the service deployed on IVCAP. Posts each request body through the IVCAP CLI via the poetry plugin
    (`poetry ivcap job-exec`) and stores the outcome of the most recent request for the step functions to assert
    against, mirroring HttpServiceClient. A failed CLI invocation raises RuntimeError (there is no HTTP status to
    record). No assertions or test logging live here.
    """

    def __init__(self, service_repo_dir: Path) -> None:
        self.service_repo_dir = service_repo_dir
        self.last_status: Optional[int] = None
        self.last_result: Optional[dict[str, Any]] = None

    def send_request(self, body: dict[str, Any]) -> None:
        # `poetry ivcap job-exec` only accepts the request body as a file path argument. The file must be closed
        # before the CLI reads it, delete_on_close=False keeps it alive until the with block exits.
        with tempfile.NamedTemporaryFile(mode="w", prefix="service-request-", suffix=".json",
                                         delete_on_close=False) as request_file:
            json.dump(body, request_file)
            # Close the file so the IVCAP CLI can read the contents.
            request_file.close()
            completed_job = subprocess.run(["poetry", "ivcap", "job-exec", request_file.name],
                                           capture_output=True,
                                           text=True,
                                           cwd=str(self.service_repo_dir))
        if completed_job.returncode != 0:
            raise RuntimeError(f"Ivcap job-exec failed:\n{completed_job.stdout}\n{completed_job.stderr}")

        # The CLI prints progress before the result, so parse from the first '{'.
        json_start = completed_job.stdout.find("{")
        if json_start == -1:
            raise RuntimeError(f"No JSON found in ivcap job-exec output:\n{completed_job.stdout}")
        job_result = json.loads(completed_job.stdout[json_start:])
        self.last_status = 200
        self.last_result = job_result


def wait_until_ready(base_url: str, timeout_seconds: float) -> None:
    """
    Polls the service API endpoint until it responds, raising TimeoutError if it doesn't within timeout_seconds.
    """
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            with urlopen(base_url + "/api") as response:
                if response.status == 200:
                    return
        except (HTTPError, URLError, ConnectionError):
            pass
        time.sleep(1)

    raise TimeoutError(f"Service at {base_url} did not become ready within {timeout_seconds} seconds.")
