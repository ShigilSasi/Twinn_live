import requests
import streamlit as st


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


@st.cache_data(ttl=86400)
def get_coordinates(location):

    params = {
        "q": location,
        "format": "jsonv2",
        "limit": 1
    }

    headers = {
        "User-Agent": "TwinnLive/0.1 (Location-Based Business Discovery App)"
    }

    try:

        response = requests.get(
            NOMINATIM_URL,
            params=params,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if not data:
            return None

        result = data[0]

        return {
            "latitude": float(result["lat"]),
            "longitude": float(result["lon"]),
            "display_name": result["display_name"]
        }

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"Location service error: {error}"
        ) from error