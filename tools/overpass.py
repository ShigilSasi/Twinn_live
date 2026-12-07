import requests
import streamlit as st
from math import radians, sin, cos, sqrt, atan2


OVERPASS_URL = "https://overpass-api.de/api/interpreter"


# --------------------------------
# CALCULATE DISTANCE
# --------------------------------

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two geographical coordinates.
    Returns distance in kilometres.
    """

    earth_radius = 6371.0

    lat1 = radians(lat1)
    lon1 = radians(lon1)
    lat2 = radians(lat2)
    lon2 = radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius * c


# --------------------------------
# EXTRACT ADDRESS
# --------------------------------

def extract_address(tags):

    # First check whether a complete address is available

    if tags.get("addr:full"):
        return tags["addr:full"]

    # Otherwise collect individual address fields

    address_fields = [
        "addr:housenumber",
        "addr:street",
        "addr:place",
        "addr:neighbourhood",
        "addr:suburb",
        "addr:district",
        "addr:city",
        "addr:county",
        "addr:state",
        "addr:postcode",
        "addr:country"
    ]

    address_parts = []

    for field in address_fields:

        value = tags.get(field)

        if value and value not in address_parts:
            address_parts.append(value)

    if address_parts:
        return ", ".join(address_parts)

    return "Address not available"


# --------------------------------
# SEARCH NEARBY BUSINESSES
# --------------------------------

@st.cache_data(ttl=3600)
def search_nearby_businesses(
    latitude,
    longitude,
    radius_km,
    selected_categories,
    selected_category_tags
):

    radius_meters = radius_km * 1000

    query_parts = []

    # Build category search query

    for category in selected_categories:

        tags = selected_category_tags.get(category, {})

        for key, value in tags.items():

            query_parts.append(
                f'nwr["{key}"="{value}"]'
                f'(around:{radius_meters},{latitude},{longitude});'
            )

    if not query_parts:
        return []

    query = (
        "[out:json][timeout:25];\n"
        "(\n"
        + "\n".join(query_parts)
        + "\n);\n"
        "out center tags;"
    )

    try:

        response = requests.post(
            OVERPASS_URL,
            data={"data": query},
            headers={
                "User-Agent": "TwinnLive/0.1"
            },
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        if "remark" in data:
            raise RuntimeError(data["remark"])

        businesses = []

        for element in data.get("elements", []):

            tags = element.get("tags", {})

            # --------------------------------
            # GET BUSINESS COORDINATES
            # --------------------------------

            if "lat" in element:

                business_lat = element["lat"]
                business_lon = element["lon"]

            elif "center" in element:

                business_lat = element["center"]["lat"]
                business_lon = element["center"]["lon"]

            else:
                continue

            # --------------------------------
            # CALCULATE DISTANCE
            # --------------------------------

            distance = calculate_distance(
                latitude,
                longitude,
                business_lat,
                business_lon
            )

            # --------------------------------
            # IDENTIFY CATEGORY
            # --------------------------------

            matched_categories = []

            for category in selected_categories:

                category_tags = selected_category_tags.get(
                    category, {}
                )

                if all(
                    tags.get(key) == value
                    for key, value in category_tags.items()
                ):

                    matched_categories.append(category)

            # --------------------------------
            # EXTRACT ADDRESS
            # --------------------------------

            address = extract_address(tags)

            # --------------------------------
            # EXTRACT CONTACT DETAILS
            # --------------------------------

            phone = (
                tags.get("contact:phone")
                or tags.get("phone")
                or "Not available"
            )

            website = (
                tags.get("contact:website")
                or tags.get("website")
                or "Not available"
            )

            # --------------------------------
            # CREATE BUSINESS RECORD
            # --------------------------------

            business = {

                "Business Name": tags.get(
                    "name",
                    "Name not available"
                ),

                "Category": ", ".join(matched_categories),

                "Address": address,

                "Phone": phone,

                "Website": website,

                "Distance (km)": round(distance, 2),

                "Latitude": business_lat,

                "Longitude": business_lon,

                "OSM ID": f"{element['type']}/{element['id']}"
            }

            businesses.append(business)

        # --------------------------------
        # SORT BY DISTANCE
        # --------------------------------

        businesses.sort(
            key=lambda x: x["Distance (km)"]
        )

        return businesses

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"Overpass API connection error: {error}"
        ) from error