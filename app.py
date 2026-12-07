import streamlit as st
from tools.nominatim import get_coordinates
from tools.categories import BUSINESS_CATEGORIES
import pandas as pd
from tools.overpass import search_nearby_businesses


# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="Twinn Live",
    page_icon="📍",
    layout="wide"
)


# --------------------------------
# APPLICATION TITLE
# --------------------------------

st.title("📍 Twinn Live")

st.subheader(
    "Location-Based Business Data Scraper Agent"
)

st.write(
    "Discover nearby businesses using your location, "
    "business categories, and search radius."
)

st.divider()


# --------------------------------
# LOCATION INPUT
# --------------------------------

st.header("1. Enter Location")

location = st.text_input(
    "Enter city, area, or address",
    placeholder="Example: T Nagar, Chennai"
)


# --------------------------------
# SEARCH RADIUS
# --------------------------------

st.header("2. Select Search Radius")

radius = st.slider(
    "Search radius (kilometres)",
    min_value=1,
    max_value=50,
    value=5,
    step=1
)

st.write(f"Selected radius: **{radius} km**")


# --------------------------------
# BUSINESS CATEGORY SELECTION
# --------------------------------

st.header("3. Select Business Categories")

st.write(
    "Choose one or more categories to find nearby businesses."
)

selected_categories = []

selected_category_tags = {}


for group, categories in BUSINESS_CATEGORIES.items():

    with st.expander(group):

        selected = st.multiselect(
            label=f"Select {group}",
            options=list(categories.keys()),
            key=group
        )

        for category in selected:

            selected_categories.append(category)

            selected_category_tags[category] = (
                categories[category]
            )


# --------------------------------
# DISPLAY SELECTED CATEGORIES
# --------------------------------

if selected_categories:

    st.success(
        f"{len(selected_categories)} categories selected."
    )

    st.write("### Your Selected Categories")

    for category in selected_categories:

        st.write(
            f"- **{category}** — "
            f"`{selected_category_tags[category]}`"
        )

else:

    st.info("Please select at least one business category.")


st.divider()



# --------------------------------
# SEARCH BUTTON
# --------------------------------

st.header("4. Search Businesses")

if st.button(
    "🔍 Search Nearby Businesses",
    use_container_width=True
):

    if not location.strip():

        st.error("Please enter a location.")

    elif not selected_categories:

        st.error("Please select at least one category.")

    else:

        try:

            # STEP 1: Find location coordinates

            with st.spinner("Finding location coordinates..."):

                coordinates = get_coordinates(location)

            if coordinates is None:

                st.error("Location not found. Try another address.")

            else:

                st.success("Location found successfully!")

                st.write("### Location Details")

                st.write(
                    f"**Address:** {coordinates['display_name']}"
                )

                st.write(
                    f"**Latitude:** {coordinates['latitude']}"
                )

                st.write(
                    f"**Longitude:** {coordinates['longitude']}"
                )

                st.write(
                    f"**Search Radius:** {radius} km"
                )

                st.write("### Selected Categories")

                for category in selected_categories:
                    st.write(f"- {category}")

                # STEP 2: Search nearby businesses

                with st.spinner("Searching nearby businesses..."):

                    businesses = search_nearby_businesses(
                        latitude=coordinates["latitude"],
                        longitude=coordinates["longitude"],
                        radius_km=radius,
                        selected_categories=selected_categories,
                        selected_category_tags=selected_category_tags
                    )

                # STEP 3: Display results

                if businesses:

                    st.success(
                        f"Found {len(businesses)} businesses!"
                    )

                    df = pd.DataFrame(businesses)

                    st.subheader("Nearby Businesses")

                    # Display useful business information

                    display_columns = [
                        "Business Name",
                        "Category",
                        "Address",
                        "Phone",
                        "Website",
                        "Distance (km)"
                    ]

                    st.dataframe(
                        df[display_columns],
                        use_container_width=True,
                        hide_index=True
                    )

                    # Show additional technical details

                    with st.expander("View technical details"):

                        st.dataframe(
                            df[
                                [
                                    "Business Name",
                                    "Latitude",
                                    "Longitude",
                                    "OSM ID"
                                ]
                            ],
                            use_container_width=True,
                            hide_index=True
                        )

                    # STEP 4: Download CSV

                    csv = df.to_csv(index=False).encode("utf-8")

                    st.download_button(
                        label="📥 Download CSV",
                        data=csv,
                        file_name="twinn_live_businesses.csv",
                        mime="text/csv"
                    )

                else:

                    st.warning(
                        "No businesses found. "
                        "Try another category or increase the radius."
                    )

        except RuntimeError as error:

            st.error(str(error))
# --------------------------------
# FOOTER
# --------------------------------

st.divider()

st.caption(
    "Twinn Live | Location-Based Business Intelligence"
)