from unittest.mock import AsyncMock, patch

import pytest

from custom_components.unifi_sms.api import U5GConnectionError, U5GModem
from custom_components.unifi_sms.endpoint import modem_endpoint

from .conftest import HOST_KEY, PRIVATE_KEY


async def test_reconnect_resolves_current_sensor_address_with_pinned_key(hass):
    host = modem_endpoint(hass, "entity:sensor.modem_ip")
    modem = U5GModem(host, 2222, "admin", PRIVATE_KEY, HOST_KEY)
    with patch("custom_components.unifi_sms.api.asyncssh.connect", new_callable=AsyncMock) as connect:
        for ip in ("192.0.2.3", "2001:db8::5"):
            hass.states.async_set("sensor.modem_ip", ip)
            await modem._connect()
            assert connect.await_args.args == (ip,)
            assert connect.await_args.kwargs["known_hosts"][0][0].export_public_key().decode().strip() == HOST_KEY
            assert connect.await_args.kwargs["port"] == 2222
        for unusable in ("unavailable", "unknown", "example.invalid", "0.0.0.0", "127.0.0.1", "::", "::1", "ff02::1"):
            hass.states.async_set("sensor.modem_ip", unusable)
            with pytest.raises(U5GConnectionError):
                await modem._connect()
        assert connect.await_count == 2


def test_dns_name_is_passed_through():
    assert modem_endpoint(None, "sensor.home.arpa") == "sensor.home.arpa"

async def test_dropped_sms_response_does_not_repeat_send(hass):
    modem = U5GModem("modem.example", 22, "admin", PRIVATE_KEY, HOST_KEY)
    with patch.object(modem, "_ensure", new_callable=AsyncMock) as ensure:
        conn = ensure.return_value
        conn.run.side_effect = ConnectionError("connection dropped")
        with pytest.raises(U5GConnectionError):
            await modem.send_part("123456789", "test")
        assert conn.run.await_count == 1
