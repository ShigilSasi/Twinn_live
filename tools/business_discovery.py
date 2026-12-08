import json
import math
import pandas as pd


# --------------------------------
# CATEGORY MAPPING
# --------------------------------

CATEGORY_MAPPING = {

    "Cafes": [
        "cafe",
        "coffee_shop"
    ],

    "Restaurants": [
        "restaurant",
        "casual_eatery",
        "fast_food_restaurant",
        "food_court"
    ],

    "Hospitals": [
        "hospital"
    ],

    "Hotels": [
        "hotel"
    ],

    "Supermarkets": [
        "supermarket"
    ],

    "Gyms": [
        "fitness_centre",
        "sports_centre"
    ],

    "Jewellery Shops": [
        "jewelry_store"
    ],

    "Educational Institutions": [
        "school",
        "college",
        "university",
        "specialty_school"
    ],

    "Barber Shops": [
        "hairdresser"
    ]
}


# --------------------------------
# CALCULATE DISTANCE
# --------------------------------

def calculate_distance(lat1, lon1, lat2, lon2):

    earth_radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return earth_radius * c


# --------------------------------
# FORMAT ADDRESS
# --------------------------------

def get_address(properties):

    addresses = properties.get("addresses") or []

    if not addresses:
        return None

    address = addresses[0]

    parts = [
        address.get("freeform"),
        address.get("locality"),
        address.get("region"),
        address.get("postcode")
    ]

    return ", ".join(
        str(part) for part in parts if part
    )


# --------------------------------
# EXTRACT PHONE
# --------------------------------

def get_phone(properties):

    phones = properties.get("phones") or []

    if phones:
        return phones[0]

    return None


# --------------------------------
# EXTRACT WEBSITE
# --------------------------------

def get_website(properties):

    websites = properties.get("websites") or []

    if websites:
        return websites[0]

    return None


# --------------------------------
# BUSINESS DISCOVERY
# --------------------------------

def search_nearby_businesses(
    latitude,
    longitude,
    radius_km,
    selected_categories,
    data_file
):

    # STEP 1: READ GEOJSON FILE

    with open(data_file, "r", encoding="utf-8") as file:

        data = json.load(file)

    # STEP 2: CREATE CATEGORY LOOKUP

    category_lookup = {}

    for display_category, overture_categories in CATEGORY_MAPPING.items():

        for overture_category in overture_categories:

            category_lookup[overture_category] = display_category

    # STEP 3: GET SELECTED OVERTURE CATEGORIES

    selected_overture_categories = []

    for category in selected_categories:

        selected_overture_categories.extend(
            CATEGORY_MAPPING.get(category, [])
        )

    # STEP 4: SEARCH BUSINESSES

    business_records = []

    for feature in data.get("features", []):

        properties = feature.get("properties", {})

        overture_category = properties.get("basic_category")

        # Handle either a single category or a list

        if isinstance(overture_category, list):

            overture_categories = overture_category

        elif overture_category:

            overture_categories = [overture_category]

        else:

            continue

        # Find matching selected category

        matched_category = None
        matched_overture_category = None

        for raw_category in overture_categories:

            if raw_category in selected_overture_categories:

                matched_category = category_lookup.get(raw_category)

                matched_overture_category = raw_category

                break

        if matched_category is None:
            continue

        # STEP 5: GET COORDINATES

        coordinates = (
            feature.get("geometry", {}).get("coordinates")
        )

        if not coordinates or len(coordinates) < 2:
            continue

        business_lon, business_lat = coordinates[:2]

        # STEP 6: CALCULATE DISTANCE

        distance = calculate_distance(
            latitude,
            longitude,
            business_lat,
            business_lon
        )

        # STEP 7: CHECK SEARCH RADIUS

        if distance > radius_km:
            continue

        # STEP 8: GET BUSINESS NAME

        name = properties.get("names", {}).get("primary")

        if not name:
            continue

        # STEP 9: STORE BUSINESS DETAILS

        business_records.append({

            "Business Name": name,

            "Category": matched_category,

            "Overture Category": matched_overture_category,

            "Address": get_address(properties),

            "Phone": get_phone(properties),

            "Website": get_website(properties),

            "Distance (km)": round(distance, 2),

            "Latitude": business_lat,

            "Longitude": business_lon,

            "Business ID": feature.get("id")

        })

    # STEP 10: CONVERT TO DATAFRAME

    df = pd.DataFrame(business_records)

    # STEP 11: REMOVE DUPLICATES

    if not df.empty:

        df = df.drop_duplicates(
            subset=["Business ID"]
        )

        df = df.sort_values(
            by="Distance (km)"
        ).reset_index(drop=True)

    return df