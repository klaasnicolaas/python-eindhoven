"""Asynchronous Python client for the Open Data Platform API of Eindhoven."""

import asyncio

from eindhoven import ODPEindhoven, ParkingType


async def main() -> None:
    """Show example on using the Open Data Platform API of Eindhoven."""
    async with ODPEindhoven() as client:
        locations = await client.locations(
            limit=200,
            parking_type=ParkingType.DISABLED_PARKING,
        )
        print(locations)

        count: int = len(locations)
        for item in locations:
            print("__________________________")
            print(f"Spot ID: {item.id}")
            print(f"Parking type: {item.data.parking_type}")
            print(f"Street: {item.data.street}")
            print(f"Description: {item.data.description}")
            print()
            print("GEOMETRY")
            print(f"Latitude: {item.geometry.latitude}")
            print(f"Longitude: {item.geometry.longitude}")

        print("__________________________")
        print(f"Total locations found: {count}")


if __name__ == "__main__":
    asyncio.run(main())
