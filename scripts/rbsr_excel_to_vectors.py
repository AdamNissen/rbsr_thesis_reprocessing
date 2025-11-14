import os
import re

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

# ----------------------------------------------------------------------
# CONFIGURATION 
# ----------------------------------------------------------------------

# Path to your Excel file with all unknowns
INPUT_EXCEL = r"./data/raw/raw_2025_11_13.xlsx"  #

# Name of the sheet containing the unknowns (or set to None for the first sheet)
SHEET_NAME = "Unknowns"  # 

# Output folder where per-sample files will be written
OUTPUT_DIR = r"./data/processed"

# Choose output format: "GPKG" or "SHP"
OUTPUT_FORMAT = "GPKG"  # or "SHP"

# Column names in the Excel file (update to match your headers)
COL_ANALYSIS = "Analysis"   # Column A (e.g. "01A05A-1", "12A06_87")
COL_RUN      = "Run Number"        # Column B
COL_X        = "x (um)"       # Column C (x in micrometers)
COL_Y        = "y (um)"       # Column D (y in micrometers)
# Columns E–K will just ride along

# CRS for thin section maps
CRS = "EPSG:2220"

# ----------------------------------------------------------------------
# HELPER FUNCTIONS
# ----------------------------------------------------------------------


def extract_sample_id(analysis_value: str) -> str:
    """
    Given an analysis ID like '01A05A-1' or '12A06_87',
    return the sample ID before the dash or underscore, e.g. '01A05A' or '12A06'.
    If there is no dash/underscore, return the whole string.
    """
    if pd.isna(analysis_value):
        return None

    s = str(analysis_value).strip()
    # Find first occurrence of '-' or '_'
    for sep in ("-", "_"):
        if sep in s:
            return s.split(sep)[0]
    return s


def safe_filename(name: str) -> str:
    """
    Make a safe filename from the sample ID by replacing problematic characters.
    """
    if name is None:
        return "unknown"
    return re.sub(r"[^0-9A-Za-z_-]+", "_", str(name))


# ----------------------------------------------------------------------
# MAIN LOGIC
# ----------------------------------------------------------------------


def main():
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Read Excel
    df = pd.read_excel(INPUT_EXCEL, sheet_name=SHEET_NAME)

    # Basic sanity check that key columns exist
    required_cols = [COL_ANALYSIS, COL_RUN, COL_X, COL_Y]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing expected columns in Excel file: {missing}\n"
            f"Available columns: {list(df.columns)}"
        )

    # Add sample_id based on the analysis column
    df["sample_id"] = df[COL_ANALYSIS].apply(extract_sample_id)

    # Mirror the X coordinate (multiply by -1)
    df["X_flipped"] = -1 * df[COL_X]

    # Drop rows without coordinates
    df = df.dropna(subset=["X_flipped", COL_Y])

    # Group by sample_id and create one vector file per sample
    for sample_id, sub in df.groupby("sample_id"):
        if sample_id is None:
            continue

        # Build geometry from flipped X and original Y
        geometry = [Point(xy) for xy in zip(sub["X_flipped"], sub[COL_Y])]

        gdf = gpd.GeoDataFrame(sub.copy(), geometry=geometry, crs=CRS)

        # Construct file name
        safe_id = safe_filename(sample_id)

        if OUTPUT_FORMAT.upper() == "GPKG":
            out_path = os.path.join(OUTPUT_DIR, f"{safe_id}.gpkg")
            # layer name inside the gpkg
            layer_name = "spots"
            gdf.to_file(out_path, layer=layer_name, driver="GPKG")
            print(f"Wrote {out_path} (layer: {layer_name})")

        elif OUTPUT_FORMAT.upper() == "SHP":
            out_path = os.path.join(OUTPUT_DIR, f"{safe_id}.shp")
            gdf.to_file(out_path, driver="ESRI Shapefile")
            print(f"Wrote {out_path}")
        else:
            raise ValueError("OUTPUT_FORMAT must be 'GPKG' or 'SHP'")

    print("Done.")


if __name__ == "__main__":
    main()