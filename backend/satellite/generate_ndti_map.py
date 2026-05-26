from datetime import date, timedelta
from pathlib import Path
import json

import ee
import requests

from env_config import get_earth_engine_credentials

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

IMAGE_DIR = BASE_DIR / "images"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

DATA_FILE = BACKEND_DIR / "data" / "farm_data.json"

OUTPUT_IMAGE = IMAGE_DIR / "ndti_map.jpg"

UI_WIDTH = 651
UI_HEIGHT = 526
PADDING_METERS = 20

def calculate_perfect_aspect_ratio_bbox(farm_poly):
    print("Calculating perfect geographical aspect ratio for NDTI...")
    metric_bounds = farm_poly.buffer(PADDING_METERS).bounds(0.01, 'EPSG:3857').getInfo()
    
    coords = metric_bounds['coordinates'][0]
    min_x = coords[0][0]
    min_y = coords[0][1]
    max_x = coords[2][0]
    max_y = coords[2][1]

    diff_x = max_x - min_x
    diff_y = max_y - min_y

    ui_ratio = UI_WIDTH / UI_HEIGHT
    farm_ratio = diff_x / diff_y

    if farm_ratio > ui_ratio:
        needed_y = diff_x / ui_ratio
        padding_to_add = (needed_y - diff_y) / 2
        min_y -= padding_to_add
        max_y += padding_to_add
    else:
        needed_x = diff_y * ui_ratio
        padding_to_add = (needed_x - diff_x) / 2
        min_x -= padding_to_add
        max_x += padding_to_add

    return ee.Geometry.Rectangle([min_x, min_y, max_x, max_y], 'EPSG:3857', False)

def main():
    service_account_email, gee_project, key_data = get_earth_engine_credentials()
    credentials = ee.ServiceAccountCredentials(service_account_email, key_data=key_data)
    ee.Initialize(credentials, project=gee_project)

    with DATA_FILE.open("r", encoding="utf-8") as file:
        farm_data = json.load(file)
    farm_poly = ee.Geometry(farm_data["geojson"]["geometry"])

    ui_perfect_bbox = calculate_perfect_aspect_ratio_bbox(farm_poly)

    # For NDTI, we often look at the off-season or post-harvest window
    image_end = date.today()
    image_start = image_end - timedelta(days=120)

    image = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(ui_perfect_bbox)
        .filterDate(image_start.isoformat(), image_end.isoformat())
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .sort("system:time_start", False)
        .first()
    )

    if image is None:
        raise RuntimeError("No Sentinel-2 image found.")

    # ---------------------------------------------------------
    # GENERATE NDTI (Tillage & Crop Residue)
    # Uses SWIR1 (B11) and SWIR2 (B12) to detect dead biomass vs bare soil
    # ---------------------------------------------------------
    ndti = image.normalizedDifference(["B11", "B12"]).rename("NDTI")
    
    # Palette: Dark brown (Intensive Tillage/Bare Dirt) -> Tan (Minimum Till) -> Pale Blue/White (No-Till/Heavy Stubble)
    vis_params = {
        "min": -0.1, "max": 0.2,
        "palette": [
            "543005", "8c510a", "bf812d", "dfc27d", "f6e8c3", 
            "f5f5f5", "c7eae5", "80cdc1"
        ]
    }

    visualized_image = ndti.visualize(**vis_params).clip(ui_perfect_bbox)
    
    boundary_outline = (
        ee.Image().byte().paint(featureCollection=farm_poly, color=1, width=3)
        .visualize(min=0, max=1, palette=["000000"])
    )
    final_map = visualized_image.blend(boundary_outline)

    url = final_map.getThumbURL({
        "region": ui_perfect_bbox, 
        "dimensions": f"{UI_WIDTH}x{UI_HEIGHT}", 
        "format": "jpg"
    })

    print(f"Downloading {UI_WIDTH}x{UI_HEIGHT} NDTI map...")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    OUTPUT_IMAGE.write_bytes(response.content)
    
    farm_data["satellite_analysis_ndti"] = {
        "index": "NDTI",
        "image_file": str(OUTPUT_IMAGE.relative_to(BACKEND_DIR)).replace("\\", "/"),
        "date_window": {
            "start": image_start.isoformat(),
            "end": image_end.isoformat()
        }
    }
    
    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(farm_data, file, indent=4)

    print(f"Saved perfect UI NDTI map to {OUTPUT_IMAGE}.")

if __name__ == "__main__":
    main()
