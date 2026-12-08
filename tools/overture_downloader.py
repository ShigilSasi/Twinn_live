import math
import subprocess
from pathlib import Path


def calculate_bbox(latitude, longitude, radius_km):
    lat_difference = radius_km / 111.0

    lon_difference = radius_km / (
        111.0 * math.cos(math.radians(latitude))
    )

    south = latitude - lat_difference
    north = latitude + lat_difference
    west = longitude - lon_difference
    east = longitude + lon_difference

    return west, south, east, north


def download_overture_places(
    latitude,
    longitude,
    radius_km,
    output_path="data/search_places.geojson"
):
    west, south, east, north = calculate_bbox(
        latitude, longitude, radius_km
    )

    bbox = f"{west},{south},{east},{north}"

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Remove an old or incomplete download
    if output_file.exists():
        output_file.unlink()

    command = [
        "overturemaps",
        "download",
        "--bbox", bbox,
        "-f", "geojson",
        "-t", "place",
        "-o", str(output_file),
        "--connect_timeout", "60",
        "--request_timeout", "600"
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=900
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"Overture download failed: {result.stderr}"
            )

        return str(output_file)

    except subprocess.TimeoutExpired:
        raise RuntimeError(
            "Overture download timed out. "
            "Try a smaller search radius."
        )