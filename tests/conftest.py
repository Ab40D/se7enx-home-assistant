"""Static tests only: the end-to-end suite (real SE7ENX server) lives in the SE7ENX repository."""

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load custom_components/se7enx."""
