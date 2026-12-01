"""Open and close assigned device connections for a phase."""

import asyncio
from contextlib import asynccontextmanager
from contextvars import ContextVar

from shared.devices import check_device
from unitelabs.sdk import Client, get_logger
from unitelabs.sdk.core.error import TransportError

_connections: ContextVar[dict | None] = ContextVar("device_connections", default=None)


async def _close(device: str, client: Client) -> None:
    try:
        await client.close()
    except Exception:
        get_logger().exception("Could not close SDK client for %s", device)


@asynccontextmanager
async def device_connections():
    """Keep SDK sessions and discovered service proxies for sequential steps in a phase."""
    if _connections.get() is not None:
        yield
        return
    connections = {}
    token = _connections.set(connections)
    try:
        yield
    finally:
        _connections.reset(token)
        for device, (client, _) in connections.items():
            await _close(device, client)


async def _invoke(service, feature: str, action: str, first_value: bool, parameters: dict):
    controller = getattr(service, feature)
    result = await getattr(controller, action)(**parameters)
    if not first_value:
        return result

    async with asyncio.timeout(10), result as subscription:
        async for value in subscription:
            # The SDK sends subscription metadata before the property value.
            if not isinstance(value, dict) or "source" not in value:
                return value
    raise RuntimeError(f"No value returned for {action}")


async def command(device: str, feature: str, action: str, *, first_value: bool = False, **parameters):
    connections = _connections.get()
    if connections is not None and device in connections:
        _, service = connections[device]
        return await _invoke(service, feature, action, first_value, parameters)

    service_id = check_device(device)
    client = Client()
    try:
        try:
            service = await client.get_service(service_id)
        except TransportError as error:
            get_logger().warning("Service discovery for %s failed: %s. Retrying once.", device, error)
            service = await client.get_service(service_id)
    except BaseException:
        await _close(device, client)
        raise
    if connections is not None:
        connections[device] = (client, service)
        return await _invoke(service, feature, action, first_value, parameters)

    try:
        return await _invoke(service, feature, action, first_value, parameters)
    finally:
        await _close(device, client)
