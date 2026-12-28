"""Test the models."""

from __future__ import annotations

import pytest
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from eindhoven import (
    Geometry,
    ODPEindhoven,
    ParkingCollection,
    ParkingData,
    ParkingSpot,
    ParkingType,
)

from . import load_fixtures


@pytest.mark.parametrize("parking_type", list(ParkingType))
async def test_parking_model(
    aresponses: ResponsesMockServer,
    snapshot: SnapshotAssertion,
    odp_eindhoven_client: ODPEindhoven,
    parking_type: ParkingType,
) -> None:
    """Parse each category through the same endpoint and typed model."""
    aresponses.add(
        "data.eindhoven.nl",
        "/api/explore/v2.1/catalog/datasets/parkeerplaatsen/records",
        "GET",
        aresponses.Response(
            status=200,
            headers={"Content-Type": "application/json"},
            text=load_fixtures(f"{parking_type.value}.json"),
        ),
    )
    locations = await odp_eindhoven_client.locations(parking_type=parking_type)
    assert locations == snapshot
    assert locations[0].geometry.latitude == 51.4
    assert locations[0].geometry.longitude == 5.4


def test_source_record_mashumaro_round_trip() -> None:
    """Parse validated raw v2 fields and preserve them through typed serialization."""
    source = {
        "objectid": 42,
        "type": ParkingType.DISABLED_PARKING.value,
        "straatnaam": None,
        "type_parkeerplaats": "Algemene gehandicaptenparkeerplaats",
        "extra": {"nested": [None, "unchanged", 7]},
        "geo_point_2d": {"lon": 5.4, "lat": 51.4},
        "geo_shape": {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[5, 51], [6, 51], [5, 52], [5, 51]]],
            },
        },
    }
    spot = ODPEindhoven._parking_spot(source, ParkingType.DISABLED_PARKING)
    assert isinstance(spot, ParkingSpot)
    assert spot.id == "42"
    assert spot.source_attributes == source
    assert isinstance(spot.geometry, Geometry)
    assert isinstance(spot.data, ParkingData)
    assert spot.geometry.coordinates == [5.4, 51.4]
    assert spot.data.street is None
    assert spot.data.description == "Algemene gehandicaptenparkeerplaats"
    assert spot.data.parking_type == ParkingType.DISABLED_PARKING.value
    assert ParkingSpot.from_json(spot.to_json()) == spot
    assert ParkingSpot.from_dict(spot.to_dict()) == spot
    assert spot.to_dict()["source_attributes"]["straatnaam"] is None


def test_collection_mashumaro_round_trip() -> None:
    """Deserialize nested records as ParkingSpot while retaining the common envelope."""
    payload = {
        "records": [
            {
                "id": "42",
                "source_attributes": {
                    "objectid": 42,
                    "type_parkeerplaats": "Algemene gehandicaptenparkeerplaats",
                },
                "data": {
                    "type": ParkingType.DISABLED_PARKING.value,
                    "straatnaam": None,
                    "type_parkeerplaats": "Algemene gehandicaptenparkeerplaats",
                },
                "geometry": {"type": "Point", "coordinates": [5.4, 51.4]},
            }
        ],
        "total_count": 1,
        "pages_fetched": 1,
        "source_version": "opaque-revision",
        "complete": True,
    }
    collection = ParkingCollection.from_dict(payload)
    assert isinstance(collection.records[0], ParkingSpot)
    assert collection.to_dict() == payload
    assert ParkingCollection.from_json(collection.to_json()) == collection


def test_empty_collection_mashumaro_round_trip() -> None:
    """Serialize empty collections and unknown revision tokens without defaults."""
    collection = ParkingCollection([], 0, 1, None)
    assert ParkingCollection.from_json(collection.to_json()) == collection
    assert collection.to_dict()["source_version"] is None
    assert collection.to_dict()["records"] == []
