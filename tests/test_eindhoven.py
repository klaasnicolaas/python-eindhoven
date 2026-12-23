"""Basic tests for the Open Data Platform API of Eindhoven."""

import asyncio
from unittest.mock import patch

import pytest
from aiohttp import ClientError, ClientSession
from aiohttp.web import BaseRequest
from aresponses import Response, ResponsesMockServer

from eindhoven import ODPEindhoven
from eindhoven.exceptions import (
    ODPEindhovenConnectionError,
    ODPEindhovenError,
    ODPEindhovenResultsError,
)

from . import load_fixtures


async def test_json_request(
    aresponses: ResponsesMockServer,
    odp_eindhoven_client: ODPEindhoven,
) -> None:
    """Test JSON response is handled correctly."""
    aresponses.add(
        "data.eindhoven.nl",
        "/api/explore/v2.1/catalog/datasets/parkeerplaatsen/test",
        "GET",
        aresponses.Response(
            status=200,
            headers={"Content-Type": "application/json"},
            text=load_fixtures("1_parkings.json"),
        ),
    )
    response = await odp_eindhoven_client._request("/test")
    assert response is not None
    await odp_eindhoven_client.close()


async def test_json_keys_are_preserved(
    aresponses: ResponsesMockServer,
    odp_eindhoven_client: ODPEindhoven,
) -> None:
    """Keep distinct keys separate, including the disclosed orjson hash collision."""
    aresponses.add(
        "data.eindhoven.nl",
        "/api/explore/v2.1/catalog/datasets/parkeerplaatsen/test",
        "GET",
        aresponses.Response(
            status=200,
            headers={"Content-Type": "application/json"},
            text='{"admin":false,"group:tkim2bobgfja6gmln7n":true}',
        ),
    )
    assert await odp_eindhoven_client._request("/test") == {
        "admin": False,
        "group:tkim2bobgfja6gmln7n": True,
    }


async def test_invalid_json_encoding(
    aresponses: ResponsesMockServer,
    odp_eindhoven_client: ODPEindhoven,
) -> None:
    """Wrap invalid UTF-8 in the existing results error."""
    aresponses.add(
        "data.eindhoven.nl",
        "/api/explore/v2.1/catalog/datasets/parkeerplaatsen/test",
        "GET",
        aresponses.Response(
            status=200,
            headers={"Content-Type": "application/json"},
            body=b'{"value":"\xff"}',
        ),
    )
    with pytest.raises(ODPEindhovenResultsError, match="Invalid Eindhoven"):
        await odp_eindhoven_client._request("/test")


async def test_internal_session(aresponses: ResponsesMockServer) -> None:
    """Test internal session is handled correctly."""
    aresponses.add(
        "data.eindhoven.nl",
        "/api/explore/v2.1/catalog/datasets/parkeerplaatsen/test",
        "GET",
        aresponses.Response(
            status=200,
            headers={"Content-Type": "application/json"},
            text=load_fixtures("1_parkings.json"),
        ),
    )
    async with ODPEindhoven() as client:
        await client._request("/test")


async def test_timeout(aresponses: ResponsesMockServer) -> None:
    """Test request timeout is handled correctly."""

    # Faking a timeout by sleeping
    async def reponse_handler(_: BaseRequest) -> Response:
        await asyncio.sleep(0.2)
        return aresponses.Response(
            body="Goodmorning!",
            text=load_fixtures("parking.json"),
        )

    aresponses.add(
        "data.eindhoven.nl",
        "/api/explore/v2.1/catalog/datasets/parkeerplaatsen/test",
        "GET",
        reponse_handler,
    )

    async with ClientSession() as session:
        client = ODPEindhoven(session=session, request_timeout=0.1)
        with pytest.raises(ODPEindhovenConnectionError):
            assert await client._request("/test")


async def test_content_type(
    aresponses: ResponsesMockServer,
    odp_eindhoven_client: ODPEindhoven,
) -> None:
    """Test request content type error is handled correctly."""
    aresponses.add(
        "data.eindhoven.nl",
        "/api/explore/v2.1/catalog/datasets/parkeerplaatsen/test",
        "GET",
        aresponses.Response(
            status=200,
            headers={"Content-Type": "blabla/blabla"},
        ),
    )
    with pytest.raises(ODPEindhovenError):
        assert await odp_eindhoven_client._request("/test")


async def test_client_error() -> None:
    """Test request client error is handled correctly."""
    async with ClientSession() as session:
        client = ODPEindhoven(session=session)
        with (
            patch.object(
                session,
                "request",
                side_effect=ClientError,
            ),
            pytest.raises(ODPEindhovenConnectionError),
        ):
            assert await client._request("/test")
