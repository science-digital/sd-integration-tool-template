"""Pytest options for the integration tests."""

import pytest

from test_utils.framework import add_service_target_option


def pytest_addoption(parser: pytest.Parser) -> None:
    add_service_target_option(parser)
