# Rb-Sr Thin Section Spatial Reprocessing

This repository contains code for reprocessing Rb–Sr microprobe/LA-ICP-MS spot
coordinates and mapping them onto georeferenced photomicrograph mosaics for
thin-section analysis. It supports:

- Extracting per-sample subsets from Excel lab output
- Applying coordinate mirroring for microscope orientation
- Exporting GeoPackage or Shapefile point layers for QGIS/Georeferencer
- EPSG:2220 CRS for compatibility with thesis mapping environment

Directory layout:
- `data/raw/` — Original Excel files (unmodified)
- `data/processed/` — Output vector datasets for GIS
- `scripts/` — Python utilities for processing data

Environment:
- Python 3.10+
- See `requirements.txt` for dependencies