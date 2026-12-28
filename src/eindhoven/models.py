"""Models for Open Data Platform of Eindhoven."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from mashumaro import field_options
from mashumaro.config import BaseConfig
from mashumaro.mixins.json import DataClassJSONMixin


class ParkingType(StrEnum):
    """Enum representing the parking types."""

    PARKING = "openbaar"
    PERMIT_PARKING = "e9"
    DISABLED_PARKING = "e6a"
    RESERVED_DISABLED_PARKING = "e6b"
    LOADING_UNLOADING_PARKING = "e7"
    ELECTRIC_CHARGING_PARKING = "e8"
    TAXI_PARKING = "e5"
    PRIVATE_PARKING = "prive"


@dataclass(slots=True)
class ParkingData(DataClassJSONMixin):
    """Typed original parking fields without inventing unknown source values."""

    class Config(BaseConfig):
        """Use the original ODSv2 field names in serialized data."""

        serialize_by_alias = True

    parking_type: str = field(metadata=field_options(alias="type"))
    street: str | None = field(metadata=field_options(alias="straatnaam"))
    description: str = field(metadata=field_options(alias="type_parkeerplaats"))


@dataclass(slots=True)
class Geometry(DataClassJSONMixin):
    """Typed WGS84 Point with convenient latitude and longitude access."""

    coordinates: list[float]
    type: str = "Point"

    @property
    def latitude(self) -> float:
        """Return the Point latitude."""
        return self.coordinates[1]

    @property
    def longitude(self) -> float:
        """Return the Point longitude."""
        return self.coordinates[0]


@dataclass(slots=True)
class ParkingSpot(DataClassJSONMixin):
    """Original source record without consumer-specific parking interpretation."""

    id: str
    source_attributes: dict[str, Any]
    geometry: Geometry
    data: ParkingData


@dataclass(slots=True)
class ParkingCollection(DataClassJSONMixin):
    """Complete selection from one unchanged observed source version."""

    records: list[ParkingSpot]
    total_count: int
    pages_fetched: int
    source_version: str | None
    complete: bool = True
