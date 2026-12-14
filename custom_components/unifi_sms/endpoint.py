"""Resolve an explicitly selected sensor when a new modem connection is opened."""
from collections.abc import Callable
from ipaddress import ip_address

from homeassistant.core import HomeAssistant, valid_entity_id

from .api import U5GConnectionError


def modem_endpoint(hass: HomeAssistant, host: str) -> str | Callable[[], str]:
    """Static addresses and DNS names pass through to the SSH client."""
    if not host.startswith("entity:"):
        return host

    entity_id = host.removeprefix("entity:")

    def resolve() -> str:
        if not valid_entity_id(entity_id) or not entity_id.startswith("sensor."):
            raise U5GConnectionError("Expected entity:sensor.<name> for the modem address")
        state = hass.states.get(entity_id)
        try:
            address = ip_address(state.state.strip() if state else "")
            if address.is_unspecified or address.is_loopback or address.is_multicast or str(address) == "255.255.255.255":
                raise ValueError
            return str(address)
        except ValueError as err:
            raise U5GConnectionError(f"{entity_id} has no usable modem IP address") from err

    return resolve
