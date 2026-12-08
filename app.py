
import streamlit as st
import pandas as pd
from io import BytesIO
import html

import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

from tools.nominatim import get_coordinates
from tools.categories import BUSINESS_CATEGORIES
from tools.business_discovery import search_nearby_businesses
from tools.overture_downloader import download_overture_places


# --------------------------------
# CATEGORY MARKER COLOURS
# --------------------------------

CATEGORY_COLORS = {
    "restaurants": "red",
    "hospitals": "green",
    "hotels": "blue",
    "gyms": "purple",
    "jewellery shops": "orange",
    "supermarkets": "lightgreen",
    "educational institutions": "darkblue",
    "barber shops": "cadetblue",
    "cafes": "beige"
}


def get_category_color(category):

    category_name = str(category).strip().lower()

    return CATEGORY_COLORS.get(category_name, "gray")


# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="Twinn Live",
    page_icon="📍",
    layout="wide"
)


# --------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------

session_defaults = {
    "search_results": None,
    "search_latitude": None,
    "search_longitude": None,
    "search_address": None,
    "search_radius": None,
    "search_selected_categories": [],
    "search_category_tags": {}
}

for key, value in session_defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------
# APPLICATION TITLE
# --------------------------------

st.title("📍 Twinn Live")

st.subheader("Location-Based Business Data Scraper Agent")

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

st.write("Choose one or more categories.")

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

            if category not in selected_categories:
                selected_categories.append(category)

            selected_category_tags[category] = categories[category]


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

    st.info("Please select at least one category.")


st.divider()


# --------------------------------
# SEARCH BUSINESSES
# --------------------------------

st.header("4. Search Businesses")

search_clicked = st.button(
    "🔍 Search Nearby Businesses",
    use_container_width=True
)


if search_clicked:

    st.session_state.search_results = None
    st.session_state.pop("map_category_filter", None)

    if not location.strip():

        st.error("Please enter a location.")

    elif not selected_categories:

        st.error("Please select at least one category.")

    else:

        try:

            # STEP 1: GET LOCATION COORDINATES

            with st.spinner("Finding location coordinates..."):

                coordinates = get_coordinates(location)

            if coordinates is None:

                st.error(
                    "Location not found. Try another address."
                )

            else:

                latitude = coordinates["latitude"]
                longitude = coordinates["longitude"]

                # STEP 2: DOWNLOAD OVERTURE DATA

                with st.spinner(
                    "Downloading business data from Overture Maps..."
                ):

                    data_file = download_overture_places(
                        latitude=latitude,
                        longitude=longitude,
                        radius_km=radius
                    )

                st.success(
                    "Business data downloaded successfully!"
                )

                # STEP 3: FIND NEARBY BUSINESSES

                with st.spinner(
                    "Finding nearby businesses..."
                ):

                    df = search_nearby_businesses(
                        latitude=latitude,
                        longitude=longitude,
                        radius_km=radius,
                        selected_categories=selected_categories,
                        data_file=data_file
                    )

                # SAVE RESULTS

                st.session_state.search_results = df

                st.session_state.search_latitude = latitude
                st.session_state.search_longitude = longitude

                st.session_state.search_address = (
                    coordinates["display_name"]
                )

                st.session_state.search_radius = radius

                st.session_state.search_selected_categories = (
                    selected_categories.copy()
                )

                st.session_state.search_category_tags = (
                    selected_category_tags.copy()
                )

        except Exception as error:

            st.error(f"Something went wrong: {error}")


# --------------------------------
# DISPLAY SEARCH RESULTS
# --------------------------------

df = st.session_state.search_results

if df is not None:

    st.divider()

    st.subheader("📍 Location Details")

    st.write(
        f"**Address:** {st.session_state.search_address}"
    )

    st.write(
        f"**Latitude:** {st.session_state.search_latitude}"
    )

    st.write(
        f"**Longitude:** {st.session_state.search_longitude}"
    )

    st.write(
        f"**Search Radius:** {st.session_state.search_radius} km"
    )

    if not df.empty:

        st.success(f"Found {len(df)} businesses!")

        search_categories = (
            st.session_state.search_selected_categories
        )

        df = df.copy()

        # --------------------------------
        # CATEGORY DEBUG INFORMATION
        # --------------------------------

        with st.expander(
            "🔧 Category Debug Information",
            expanded=False
        ):

            st.write(
                "These are the friendly category names "
                "returned by business_discovery.py."
            )

            if "Category" in df.columns:

                st.write("**Unique category values:**")

                st.write(
                    df["Category"].dropna().unique().tolist()
                )

                st.write("**Category value counts:**")

                st.dataframe(
                    df["Category"]
                    .value_counts(dropna=False)
                    .rename_axis("Category")
                    .reset_index(name="Business Count"),
                    use_container_width=True,
                    hide_index=True
                )

                st.write("**Business name and category:**")

                debug_columns = [
                    "Business Name",
                    "Category"
                ]

                if "Overture Category" in df.columns:
                    debug_columns.append("Overture Category")

                st.dataframe(
                    df[debug_columns].head(30),
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.warning(
                    "The Category column is missing from the results."
                )

        # --------------------------------
        # ASSIGN DISPLAY CATEGORY
        # --------------------------------

        df["Display Category"] = df["Category"]

        # --------------------------------
        # BUSINESS CATEGORY SUMMARY
        # --------------------------------

        st.subheader("📊 Business Category Summary")

        category_summary = []

        for category in search_categories:

            count = int(
                (df["Display Category"] == category).sum()
            )

            category_summary.append({
                "Category": category,
                "Businesses Found": count
            })

        summary_df = pd.DataFrame(category_summary)

        st.dataframe(
            summary_df,
            use_container_width=True,
            hide_index=True
        )

        # --------------------------------
        # AVAILABLE CATEGORIES
        # --------------------------------

        available_categories = [
            category
            for category in search_categories
            if (df["Display Category"] == category).any()
        ]

        # --------------------------------
        # BUSINESS TABLE
        # --------------------------------

        st.subheader("Nearby Businesses")

        display_columns = [
            "Business Name",
            "Display Category",
            "Address",
            "Phone",
            "Website",
            "Distance (km)"
        ]

        available_display_columns = [
            column
            for column in display_columns
            if column in df.columns
        ]

        st.dataframe(
            df[available_display_columns],
            use_container_width=True,
            hide_index=True
        )

        # --------------------------------
        # INTERACTIVE MAP
        # --------------------------------

        st.subheader("🗺️ Nearby Businesses Map")

        latitude = st.session_state.search_latitude
        longitude = st.session_state.search_longitude
        radius = st.session_state.search_radius

        # --------------------------------
        # MAP CATEGORY FILTERS
        # --------------------------------

        st.markdown("### 🔎 Filter Businesses on Map")

        if available_categories:

            selected_map_categories = st.multiselect(
                "Select categories to display:",
                options=available_categories,
                default=available_categories,
                key="map_category_filter"
            )

            map_df = df[
                df["Display Category"].isin(
                    selected_map_categories
                )
            ].copy()

        else:

            map_df = df.iloc[0:0].copy()

            st.info(
                "No matching business categories were found."
            )

        st.write(
            f"Displaying **{len(map_df)}** out of "
            f"**{len(df)}** businesses on the map."
        )

        # --------------------------------
        # CREATE MAP
        # --------------------------------

        business_map = folium.Map(
            location=[latitude, longitude],
            zoom_start=max(
                8,
                min(15, int(14 - radius / 5))
            ),
            control_scale=True
        )

        # SEARCH LOCATION MARKER

        folium.Marker(
            location=[latitude, longitude],
            popup="Your Search Location",
            tooltip="Search Location",
            icon=folium.Icon(
                color="red",
                icon="home"
            )
        ).add_to(business_map)

        # SEARCH RADIUS CIRCLE

        folium.Circle(
            location=[latitude, longitude],
            radius=radius * 1000,
            color="red",
            fill=True,
            fill_opacity=0.05,
            tooltip=f"Search radius: {radius} km"
        ).add_to(business_map)

        # --------------------------------
        # BUSINESS MARKERS
        # --------------------------------

        marker_cluster = MarkerCluster().add_to(business_map)

        displayed_categories = {}

        for _, row in map_df.iterrows():

            if (
                pd.notna(row["Latitude"])
                and pd.notna(row["Longitude"])
            ):

                business_name = html.escape(
                    str(row["Business Name"])
                )

                category = str(
                    row["Display Category"]
                ).strip()

                safe_category = html.escape(category)

                address = html.escape(
                    str(row["Address"])
                )

                phone = html.escape(
                    str(row["Phone"])
                )

                distance = html.escape(
                    str(row["Distance (km)"])
                )

                marker_color = get_category_color(category)

                displayed_categories[category] = marker_color

                popup_html = f"""
                <div style="width:250px">
                    <h4>{business_name}</h4>
                    <b>Category:</b> {safe_category}<br>
                    <b>Address:</b> {address}<br>
                    <b>Phone:</b> {phone}<br>
                    <b>Distance:</b> {distance} km
                </div>
                """

                folium.Marker(
                    location=[
                        row["Latitude"],
                        row["Longitude"]
                    ],
                    popup=folium.Popup(
                        popup_html,
                        max_width=300
                    ),
                    tooltip=business_name,
                    icon=folium.Icon(
                        color=marker_color,
                        icon="info-sign"
                    )
                ).add_to(marker_cluster)

        # --------------------------------
        # MAP LEGEND
        # --------------------------------

        st.markdown("### 📌 Map Legend")

        if displayed_categories:

            legend_html = """
            <div style="
                display:flex;
                flex-wrap:wrap;
                gap:16px;
                padding:10px 0;
            ">
            """

            for category, color in displayed_categories.items():

                legend_html += (
                    '<div style="display:flex; align-items:center; gap:6px;">'
                    f'<span style="display:inline-block; width:12px; height:12px; '
                    f'border-radius:50%; background:{color};"></span>'
                    f'<span>{html.escape(category)}</span></div>'
                )

            legend_html += "</div>"

            st.markdown(
                legend_html,
                unsafe_allow_html=True
            )

        else:

            st.info("No business markers to display.")

        # DISPLAY MAP

        st_folium(
            business_map,
            use_container_width=True,
            height=550,
            key="business_map"
        )

        # --------------------------------
        # DOWNLOAD CSV AND EXCEL
        # --------------------------------

        st.subheader("Download Business Data")

        col1, col2 = st.columns(2)

        # CSV

        csv = df.to_csv(index=False).encode("utf-8")

        with col1:

            st.download_button(
                label="📥 Download CSV",
                data=csv,
                file_name="twinn_live_businesses.csv",
                mime="text/csv",
                use_container_width=True
            )

        # EXCEL

        excel_buffer = BytesIO()

        with pd.ExcelWriter(
            excel_buffer,
            engine="openpyxl"
        ) as writer:

            df.to_excel(
                writer,
                index=False,
                sheet_name="Businesses"
            )

        with col2:

            st.download_button(
                label="📊 Download Excel",
                data=excel_buffer.getvalue(),
                file_name="twinn_live_businesses.xlsx",
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),
                use_container_width=True
            )

    else:

        st.warning(
            "No businesses found. "
            "Try another category or increase the radius."
        )


# --------------------------------
# FOOTER
# --------------------------------

st.divider()

st.caption(
    "Twinn Live | Location-Based Business Intelligence"
)
