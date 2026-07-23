from typing import Final

import logging

from test_utils.service_client import ServiceClientProtocol
from tests.steps.prime_steps import (
    when_checking_number,
    then_response_should_be_ok,
    then_result_should_have_result_schema,
    then_result_should_echo_number,
    then_number_should_be_reported_prime,
    then_number_should_be_reported_not_prime,
)

logger = logging.getLogger(__name__)


class TestPrimeChecks:

    def test_prime_number_is_reported_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = 997

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_have_result_schema(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_prime(service_client)


    def test_even_composite_is_reported_not_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = 1000

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_have_result_schema(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_not_prime(service_client)


    def test_odd_composite_is_reported_not_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = 25

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_not_prime(service_client)


    def test_one_is_reported_not_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = 1

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_not_prime(service_client)


    def test_zero_is_reported_not_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = 0

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_not_prime(service_client)


    def test_negative_number_is_reported_not_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = -7

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_not_prime(service_client)


    def test_two_is_reported_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = 2

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_prime(service_client)


    def test_three_is_reported_prime(self, service_client: ServiceClientProtocol) -> None:
        # Test Config
        number: Final[int] = 3

        # Main Test
        when_checking_number(service_client, number)
        then_response_should_be_ok(service_client)
        then_result_should_echo_number(service_client, number)
        then_number_should_be_reported_prime(service_client)
