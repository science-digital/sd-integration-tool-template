from typing import Any, Final

import logging

from test_utils.service_client import ServiceClientProtocol

logger = logging.getLogger(__name__)


REQUEST_SCHEMA: Final[str] = "urn:sd:schema.is-prime.request.1"
RESULT_SCHEMA: Final[str] = "urn:sd:schema.is-prime.result.1"


def assert_last_result_received(client: ServiceClientProtocol) -> dict[str, Any]:
    result = client.last_result
    assert result is not None, "No result was received from the service but one should have been."
    return result


def when_checking_number(client: ServiceClientProtocol, number: int) -> None:
    logger.info(f"When Checking Number: number={number}")
    body = {
        "$schema": REQUEST_SCHEMA,
        "number": number,
    }
    client.send_request(body)


def then_response_should_be_ok(client: ServiceClientProtocol) -> None:
    logger.info("Then Response should be OK")
    assert client.last_status == 200, f"{client.last_status} == 200"


def then_result_should_have_result_schema(client: ServiceClientProtocol) -> None:
    logger.info(f"Then Result should have result schema: schema={RESULT_SCHEMA}")
    last_result = assert_last_result_received(client)
    assert last_result["$schema"] == RESULT_SCHEMA, f"{last_result['$schema']!r} == {RESULT_SCHEMA!r}"


def then_result_should_echo_number(client: ServiceClientProtocol, number: int) -> None:
    logger.info(f"Then Result should echo number: number={number}")
    last_result = assert_last_result_received(client)
    assert last_result["number"] == number, f"{last_result['number']} == {number}"


def then_number_should_be_reported_prime(client: ServiceClientProtocol) -> None:
    logger.info("Then Number should be reported prime")
    last_result = assert_last_result_received(client)
    assert last_result["is_prime"] is True, f"{last_result['is_prime']!r} == True"


def then_number_should_be_reported_not_prime(client: ServiceClientProtocol) -> None:
    logger.info("Then Number should be reported not prime")
    last_result = assert_last_result_received(client)
    assert last_result["is_prime"] is False, f"{last_result['is_prime']!r} == False"
