import os
import geopandas as gpd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/darjeeling_mhrm")

_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(DATABASE_URL)
    return _engine

def _find_geometry_column(table_name, engine):
    """Looks up PostGIS's own catalog to find the real geometry column name
    for this table, instead of guessing common names one by one."""
    query = text("""
        SELECT f_geometry_column FROM geometry_columns
        WHERE f_table_name = :table_name
        LIMIT 1;
    """)
    with engine.connect() as conn:
        result = conn.execute(query, {"table_name": table_name}).fetchone()
        return result[0] if result else None

def read_vector_table(table_name):
    """Reads a full vector table from PostGIS as a GeoDataFrame.

    Looks up the actual geometry column name from PostGIS's geometry_columns
    catalog (rather than assuming 'geometry' or 'geom') -- QGIS's various
    import tools (Export to PostgreSQL, DB Manager) don't always agree on
    what to call it. The result is always renamed to 'geometry' afterward,
    so app code can rely on that name consistently no matter which table it
    came from or which QGIS tool created it.
    """
    engine = get_engine()
    geom_col = _find_geometry_column(table_name, engine)

    if geom_col is None:
        # Fall back to the two most common names if the catalog lookup
        # itself came back empty for some reason.
        for candidate in ["geometry", "geom", "wkb_geometry"]:
            try:
                gdf = gpd.read_postgis(f"SELECT * FROM {table_name}", engine, geom_col=candidate)
                return gdf.rename_geometry("geometry") if gdf.geometry.name != "geometry" else gdf
            except Exception:
                continue
        raise ValueError(f"Could not find a geometry column for table '{table_name}'.")

    gdf = gpd.read_postgis(f"SELECT * FROM {table_name}", engine, geom_col=geom_col)
    return gdf.rename_geometry("geometry") if gdf.geometry.name != "geometry" else gdf
