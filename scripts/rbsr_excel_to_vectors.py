import os
import re
from pathlib import Path

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

# ----------------------------------------------------------------------
# PATH SETUP (ROBUST TO CURRENT WORKING DIRECTORY)
# ----------------------------------------------------------------------

# Folder this script lives in: .../rbsr_thesis_reprocessing/scripts
HERE = Path(__file__).resolve().parent

# Repo root is the parent folder: .../rbsr_thesis_reprocessing
PROJECT_ROOT = HERE.parent

# Data directories (under the repo root, not under scripts/)
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# ----------------------------------------------------------------------
# CONFIGURATION
# ----------------------------------------------------------------------

# Path to your Excel file with all unknowns
INPUT_EXCEL = DATA_RAW_DIR / "raw_2025_11_13.xlsx"

# Name of the sheet containing the unknowns (or set to None for the first sheet)
SHEET_NAME = "Unknowns"

# Output folder where per-sample files will be written
OUTPUT_DIR = DATA_PROCESSED_DIR

# Choose output format: "GPKG" or "SHP"
OUTPUT_FORMAT = "GPKG"  # or "SHP"

# Column names in the Excel file (update to match your headers)
COL_ANALYSIS = "Analysis"      # Column A (e.g. "01A05A-1", "12A06_87")
COL_RUN      = "Run Number"    # Column B
COL_X        = "x (um)"        # Column C (x in micrometers)
COL_Y        = "y (um)"        # Column D (y in micrometers)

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
    # Ensure output directory exists (under repo root)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Project root: {PROJECT_ROOT}")
    print(f"Reading Excel file: {INPUT_EXCEL} (sheet={SHEET_NAME!r})")

    if not INPUT_EXCEL.exists():
        raise FileNotFoundError(f"Input Excel file not found: {INPUT_EXCEL}")

    df = pd.read_excel(INPUT_EXCEL, sheet_name=SHEET_NAME)

    # Basic sanity check that key columns exist
    required_cols = [COL_ANALYSIS, COL_RUN, COL_X, COL_Y]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing expected columns in Excel file: {missing}\n"
            f"Available columns: {list(df.columns)}"
        )

    print(f"Loaded {len(df)} rows from Excel.")

    # Ensure X/Y are numeric
    df[COL_X] = pd.to_numeric(df[COL_X], errors="coerce")
    df[COL_Y] = pd.to_numeric(df[COL_Y], errors="coerce")

    # Add sample_id based on the analysis column
    df["sample_id"] = df[COL_ANALYSIS].apply(extract_sample_id)

    # Mirror the X coordinate (multiply by -1)
    df["X_flipped"] = -1 * df[COL_X]

    # Drop rows without coordinates or sample_id
    before = len(df)
    df = df.dropna(subset=["X_flipped", COL_Y, "sample_id"])
    after = len(df)
    dropped = before - after
    if dropped > 0:
        print(f"Dropped {dropped} rows with missing coords or sample_id.")

    if df.empty:
        print("No valid rows left after cleaning. Nothing to do.")
        return

    # Group by sample_id and create one vector file per sample
    unique_samples = df["sample_id"].nunique()
    print(f"Found {unique_samples} unique samples.")
    print(f"Writing outputs to: {OUTPUT_DIR}")

    for sample_id, sub in df.groupby("sample_id"):
        if sample_id is None:
            continue

        # Build geometry from flipped X and original Y
        geometry = [Point(xy) for xy in zip(sub["X_flipped"], sub[COL_Y])]
        gdf = gpd.GeoDataFrame(sub.copy(), geometry=geometry, crs=CRS)

        safe_id = safe_filename(sample_id)

        if OUTPUT_FORMAT.upper() == "GPKG":
            out_path = OUTPUT_DIR / f"{safe_id}.gpkg"
            layer_name = "spots"
            gdf.to_file(out_path, layer=layer_name, driver="GPKG")
            print(f"[{sample_id}] wrote {out_path} (layer: {layer_name}, n={len(gdf)})")

        elif OUTPUT_FORMAT.upper() == "SHP":
            out_path = OUTPUT_DIR / f"{safe_id}.shp"
            gdf.to_file(out_path, driver="ESRI Shapefile")
            print(f"[{sample_id}] wrote {out_path} (n={len(gdf)})")

        else:
            raise ValueError("OUTPUT_FORMAT must be 'GPKG' or 'SHP'")

    print("Done.")


if __name__ == "__main__":
    main()
