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

## Setup

### 1. Confirm your database is ready

You should already have, from the pgAdmin/QGIS setup:
- PostgreSQL 18 running, with a database named `darjeeling_mhrm`
- The `postgis` extension enabled on it
- Four tables: `roads`, `schools`, `hospitals`, `admin_units`

If any of those are missing, go back and finish that part first — the app
won't have anything to show without them.

### 2. Confirm the database port

Right-click "PostgreSQL 18" in pgAdmin → Properties → Connection tab. Note
the port number (this matters if PostgreSQL 14 is also installed — it may
have taken the default 5432, pushing PostgreSQL 18 to a different port).

### 3. Set up your `.env` file

```bash
cp .env.example .env
```

Edit `.env` and fill in:
- The port you just confirmed (if not 5432)
- Your actual `postgres` user password (the one you set via
  `ALTER USER postgres WITH PASSWORD '...';`)

### 4. Get your raster files ready

Copy these into `data/rasters/` (from your Colab notebooks' Drive exports):
- `cmhi_ahp_classified.tif`, `exposure_index.tif`, `svi_ahp.tif`,
  `multi_hazard_risk_index_classified.tif`

And into `data/tables/`:
- `population_by_risk_class.csv`

**CRS check:** open one `.tif` in QGIS, confirm it's EPSG:4326. If not,
reproject via QGIS: **Raster → Projections → Warp (Reproject)**, target
EPSG:4326, save over the file.

### 5. Install Python dependencies

```bash
python -m venv venv
```
Activate: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux)
```bash
pip install -r requirements.txt
```

### 6. Run it

```bash
streamlit run app/streamlit_app.py
```

Opens at `http://localhost:8501`.

## If something goes wrong

- **"admin_units: ..." / "roads: ..." warnings in the sidebar** → the app
  couldn't reach that table. Check: is the PostgreSQL service actually
  running? Does `.env`'s port/password match pgAdmin exactly? Is the table
  name in PostGIS spelled exactly `admin_units` (not `svi_admin_units`)?
- **Connection refused entirely** → PostgreSQL service isn't running.
  Windows: search "Services" → find `postgresql-x64-18` → Start.
- **Map is in the wrong place / stretched** → a `.tif` file isn't in
  EPSG:4326 — redo the Warp step in Step 4.
- **"Raster file not found"** → check the exact filename in `data/rasters/`
  matches Step 4 (case-sensitive).

## What each layer means

- **Hazard (CMHI)** — physical susceptibility to flood, landslide, and
  earthquake combined.
- **Exposure Index** — population, road, and facility density.
- **Vulnerability (SVI)** — social vulnerability from Census indicators.
- **Multi-Hazard Risk Index** — Hazard × Exposure × Vulnerability, the
  final combined layer.

Click anywhere on the map to see the exact value/class at that point.

## Deploying beyond your own machine (later)

- **Database:** a managed Postgres+PostGIS host (Supabase, Neon, Render)
  means you don't need to keep your own machine's PostgreSQL running —
  point `DATABASE_URL` at it instead of `localhost`, then re-load your 4
  tables there via QGIS the same way you did locally.
- **App:** [Streamlit Community Cloud](https://streamlit.io/cloud) can host
  `app/streamlit_app.py` for free from a GitHub repo, with `DATABASE_URL`
  set in its secrets pointing at your hosted database.
