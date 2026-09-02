# Darjeeling + Kalimpong Multi-Hazard Risk Dashboard
**Live demo:**https://old-darjeeling-multi-hazard-risk-dashboard-bdbosttqme84dy5cb2g.streamlit.app/

A Streamlit dashboard, connected to the PostGIS database you already set up
in pgAdmin/QGIS.

## Architecture

- **Vector layers** (roads, schools, hospitals, CD block boundaries) are
  queried live from PostGIS (`darjeeling_mhrm` database) every time the app
  runs.
- **Raster layers** (the 4 index maps) are read from local GeoTIFF files —
  this stays file-based deliberately; browser maps render images, not raw
  database values, so there's no practical benefit to routing these through
  PostGIS too.


## What each layer means

- **Hazard (CMHI)** — physical susceptibility to flood, landslide, and
  earthquake combined.
- **Exposure Index** — population, road, and facility density.
- **Vulnerability (SVI)** — social vulnerability from Census indicators.
- **Multi-Hazard Risk Index** — Hazard × Exposure × Vulnerability, the
  final combined layer.

Click anywhere on the map to see the exact value/class at that point.


 Built as an end-to-end pipeline: Google Earth Engine + Python (hazard modeling) → PostGIS → Streamlit.
See the live demo above to explore hazard, exposure, vulnerability, and combined risk layers interactively.
