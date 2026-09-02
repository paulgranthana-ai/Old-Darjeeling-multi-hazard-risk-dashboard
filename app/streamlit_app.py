"""
Darjeeling + Kalimpong Multi-Hazard Risk Dashboard (PostGIS-connected version)
"""
import os
import sys
import numpy as np
import pandas as pd
import rasterio
import folium
from streamlit_folium import st_folium
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import streamlit as st

sys.path.append(os.path.dirname(__file__))
from utils.db import read_vector_table

st.set_page_config(page_title="Darjeeling Multi-Hazard Risk Dashboard", layout="wide")

RASTER_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "rasters")
TABLE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "tables")

LAYER_FILES = {
    "Multi-Hazard Risk Index": "multi_hazard_risk_index_classified.tif",
    "Hazard (CMHI)": "cmhi_ahp_classified.tif",
    "Exposure Index": "exposure_index.tif",
    "Vulnerability (SVI)": "svi_ahp.tif",
}

CLASS_LABELS = {1: "Very Low", 2: "Low", 3: "Moderate", 4: "High", 5: "Very High"}
CLASS_COLORS = ["#1a9850", "#91cf60", "#fee08b", "#fc8d59", "#d73027"]

NAME_COLUMN_CANDIDATES = ["Name", "name", "subdistric", "block", "district_h", "sub_distri"]


@st.cache_data
def load_raster_array(filename):
    path = os.path.join(RASTER_DIR, filename)
    if not os.path.exists(path):
        return None
    with rasterio.open(path) as src:
        arr = src.read(1).astype("float32")
        nodata = src.nodata
        arr = np.where(arr == nodata, np.nan, arr) if nodata is not None else arr
        return {"array": arr, "transform": src.transform, "bounds": src.bounds}


@st.cache_data(ttl=300)
def load_vector_cached(table_name):
    try:
        gdf = read_vector_table(table_name)
        if gdf.crs is None:
            gdf = gdf.set_crs(4326)
        return gdf.to_crs(4326)
    except Exception as e:
        return str(e)


def array_to_overlay(arr, filename):
    is_classified = "class" in filename
    if is_classified:
        cmap = mcolors.ListedColormap(CLASS_COLORS)
        norm = mcolors.BoundaryNorm([0.5, 1.5, 2.5, 3.5, 4.5, 5.5], cmap.N)
    else:
        cmap = plt.cm.YlOrRd
        norm = mcolors.Normalize(vmin=np.nanmin(arr), vmax=np.nanmax(arr))
    rgba = cmap(norm(arr))
    rgba[np.isnan(arr)] = [0, 0, 0, 0]
    return rgba


def query_point_value(lat, lon, raster_info):
    arr, transform = raster_info["array"], raster_info["transform"]
    col, row = ~transform * (lon, lat)
    row, col = int(row), int(col)
    if 0 <= row < arr.shape[0] and 0 <= col < arr.shape[1]:
        val = arr[row, col]
        return float(val) if not np.isnan(val) else None
    return None


def add_legend(m, filename, selected_layer, arr):
    is_classified = "class" in filename

    if is_classified:
        rows = "".join(
            f'<div style="display:flex;align-items:center;margin:3px 0;">'
            f'<span style="width:14px;height:14px;background:{color};display:inline-block;'
            f'margin-right:8px;border:1px solid #555;flex-shrink:0;"></span>'
            f'<span>{label}</span></div>'
            for label, color in zip(CLASS_LABELS.values(), CLASS_COLORS)
        )
        body = rows
    else:
        vmin, vmax = float(np.nanmin(arr)), float(np.nanmax(arr))
        sample_colors = [mcolors.rgb2hex(plt.cm.YlOrRd(i / 4)) for i in range(5)]
        gradient_css = f"linear-gradient(to right, {', '.join(sample_colors)})"
        body = f'''
            <div style="background:{gradient_css};height:14px;border:1px solid #555;
                        border-radius:2px;margin-bottom:4px;"></div>
            <div style="display:flex;justify-content:space-between;font-size:11px;color:#333;">
                <span>{vmin:.2f} (low)</span><span>{vmax:.2f} (high)</span>
            </div>
        '''

    legend_html = f'''
    <div style="position: fixed; bottom: 30px; left: 30px; z-index: 9999;
                background: white; padding: 10px 14px; border-radius: 8px;
                box-shadow: 0 2px 6px rgba(0,0,0,0.3); font-family: sans-serif;
                font-size: 12px; color: #222; max-width: 200px;">
        <div style="font-weight: 700; margin-bottom: 6px;">{selected_layer}</div>
        {body}
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))


st.sidebar.title("Darjeeling + Kalimpong")
st.sidebar.caption("Multi-Hazard Risk Dashboard")
st.sidebar.caption("Vector layers live in PostGIS")

selected_layer = st.sidebar.selectbox("Map layer", list(LAYER_FILES.keys()))
show_roads = st.sidebar.checkbox("Show roads", value=False)
show_schools = st.sidebar.checkbox("Show schools", value=False)
show_hospitals = st.sidebar.checkbox("Show hospitals", value=True)
show_admin = st.sidebar.checkbox("Show CD block boundaries", value=True)

st.sidebar.markdown("---")
st.sidebar.markdown("**Note:** boundaries reflect the old, undivided Darjeeling district (pre-2017, includes Kalimpong).")

st.title("Darjeeling + Kalimpong Multi-Hazard Risk Dashboard")

filename = LAYER_FILES[selected_layer]
raster_info = load_raster_array(filename)

if raster_info is None:
    st.error(f"Raster file not found: data/rasters/{filename}. Copy your Notebook exports into that folder.")
else:
    rgba = array_to_overlay(raster_info["array"], filename)
    b = raster_info["bounds"]
    bounds = [[b.bottom, b.left], [b.top, b.right]]
    center_lat = (bounds[0][0] + bounds[1][0]) / 2
    center_lon = (bounds[0][1] + bounds[1][1]) / 2

    m = folium.Map(location=[center_lat, center_lon], zoom_start=10, tiles="OpenStreetMap")
    folium.raster_layers.ImageOverlay(image=rgba, bounds=bounds, opacity=0.7, name=selected_layer).add_to(m)

    if show_admin:
        admin_gdf = load_vector_cached("admin_units")
        if isinstance(admin_gdf, str):
            st.sidebar.warning(f"admin_units: {admin_gdf}")
        else:
            st.sidebar.caption(f"admin_units: {len(admin_gdf)} features")
            folium.GeoJson(admin_gdf[["geometry"]], name="CD Blocks", style_function=lambda x: {"fillOpacity": 0, "color": "black", "weight": 1.5}).add_to(m)

            name_col = next((c for c in NAME_COLUMN_CANDIDATES if c in admin_gdf.columns), None)
            if name_col:
                centroids = admin_gdf.geometry.centroid
                for label_text, centroid in zip(admin_gdf[name_col], centroids):
                    if label_text is None:
                        continue
                    label_html = (
                        f'<div style="font-size:11px; font-weight:700; color:#111; '
                        f'text-shadow: 1px 1px 2px white, -1px -1px 2px white, '
                        f'1px -1px 2px white, -1px 1px 2px white; white-space:nowrap;">'
                        f'{label_text}</div>'
                    )
                    folium.Marker(
                        location=[float(centroid.y), float(centroid.x)],
                        icon=folium.DivIcon(html=label_html),
                    ).add_to(m)
            else:
                st.sidebar.caption("(No CD block name column found for labels)")

    if show_roads:
        roads_gdf = load_vector_cached("roads")
        if isinstance(roads_gdf, str):
            st.sidebar.warning(f"roads: {roads_gdf}")
        else:
            st.sidebar.caption(f"roads: {len(roads_gdf)} features")
            folium.GeoJson(roads_gdf[["geometry"]], name="Roads", style_function=lambda x: {"color": "gray", "weight": 1}).add_to(m)

    if show_schools:
        schools_gdf = load_vector_cached("schools")
        if isinstance(schools_gdf, str):
            st.sidebar.warning(f"schools: {schools_gdf}")
        else:
            st.sidebar.caption(f"schools: {len(schools_gdf)} features")
            schools_fg = folium.FeatureGroup(name="Schools", show=True)
            for geom in schools_gdf.geometry:
                folium.CircleMarker(location=[float(geom.y), float(geom.x)], radius=8, color="white", weight=2, fill=True, fill_color="blue", fill_opacity=1.0, opacity=1.0).add_to(schools_fg)
            schools_fg.add_to(m)

    if show_hospitals:
        hospitals_gdf = load_vector_cached("hospitals")
        if isinstance(hospitals_gdf, str):
            st.sidebar.warning(f"hospitals: {hospitals_gdf}")
        else:
            st.sidebar.caption(f"hospitals: {len(hospitals_gdf)} features")
            hospitals_fg = folium.FeatureGroup(name="Hospitals", show=True)
            for geom in hospitals_gdf.geometry:
                folium.CircleMarker(location=[float(geom.y), float(geom.x)], radius=9, color="white", weight=2, fill=True, fill_color="red", fill_opacity=1.0, opacity=1.0).add_to(hospitals_fg)
            hospitals_fg.add_to(m)

    folium.LayerControl().add_to(m)
    add_legend(m, filename, selected_layer, raster_info["array"])

    st.caption("Click anywhere on the map to see the value at that point.")
    map_data = st_folium(m, width=1100, height=600)

    if map_data and map_data.get("last_clicked"):
        lat = map_data["last_clicked"]["lat"]
        lon = map_data["last_clicked"]["lng"]
        value = query_point_value(lat, lon, raster_info)
        if value is not None:
            if "class" in filename:
                label = CLASS_LABELS.get(int(round(value)), "Unknown")
                st.info(f"Point ({lat:.4f}, {lon:.4f}) - {selected_layer}: {label} (class {int(value)})")
            else:
                st.info(f"Point ({lat:.4f}, {lon:.4f}) - {selected_layer}: {value:.3f}")
        else:
            st.warning("No data at that point (outside the AOI or a no-data pixel).")

st.markdown("---")
st.subheader("Summary statistics")

pop_risk_path = os.path.join(TABLE_DIR, "population_by_risk_class.csv")
if os.path.exists(pop_risk_path):
    pop_df = pd.read_csv(pop_risk_path)
    col1, col2 = st.columns([1, 1])
    with col1:
        st.dataframe(pop_df, hide_index=True)
    with col2:
        high_risk = pop_df[pop_df["risk_class"].isin(["High", "Very High"])]["population"].sum()
        total = pop_df["population"].sum()
        st.metric("Population in High/Very High risk areas", f"{high_risk:,.0f}", f"{100*high_risk/total:.1f}% of total")
else:
    st.info("Copy population_by_risk_class.csv from Notebook 8 into data/tables/ to show this panel.")
