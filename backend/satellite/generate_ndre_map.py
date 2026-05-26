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

# Updated file name for Nitrogen/NDRE
OUTPUT_IMAGE = IMAGE_DIR / "ndre_map.jpg"

# --- UI DIMENSIONS ---
UI_WIDTH = 651
UI_HEIGHT = 526
PADDING_METERS = 20

def calculate_perfect_aspect_ratio_bbox(farm_poly):
    print("Calculating perfect geographical aspect ratio for NDRE...")
    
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

    perfect_bbox = ee.Geometry.Rectangle([min_x, min_y, max_x, max_y], 'EPSG:3857', False)
    return perfect_bbox


def main():
    service_account_email, gee_project, key_data = get_earth_engine_credentials()
    credentials = ee.ServiceAccountCredentials(service_account_email, key_data=key_data)
    ee.Initialize(credentials, project=gee_project)

    # Load farm data
    with DATA_FILE.open("r", encoding="utf-8") as file:
        farm_data = json.load(file)
    farm_poly = ee.Geometry(farm_data["geojson"]["geometry"])

    # Calculate the perfect UI bounding box
    ui_perfect_bbox = calculate_perfect_aspect_ratio_bbox(farm_poly)

    # Fetch Satellite Image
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
    # GENERATE NDRE (Nutrient/Nitrogen Map)
    # Uses Near-Infrared (B8) and Red Edge (B5)
    # ---------------------------------------------------------
    ndre = image.normalizedDifference(["B8", "B5"]).rename("NDRE")
    
    # NDRE values are typically slightly lower than NDVI. 
    # This palette ranges from orange (nutrient deficient) to deep green (nitrogen rich)
    vis_params = {
        "min": 0.1, "max": 0.6,
        "palette": [
            "d73027", "f46d43", "fdae61", "fee08b", "ffffbf", 
            "d9ef8b", "a6d96a", "66bd63", "1a9850", "006837"
        ]
    }

    # Visualize and draw the boundary
    visualized_image = ndre.visualize(**vis_params).clip(ui_perfect_bbox)
    boundary_outline = (
        ee.Image().byte().paint(featureCollection=farm_poly, color=1, width=3)
        .visualize(min=0, max=1, palette=["000000"])
    )
    final_map = visualized_image.blend(boundary_outline)

    # Export using exact UI dimensions
    url = final_map.getThumbURL({
        "region": ui_perfect_bbox, 
        "dimensions": f"{UI_WIDTH}x{UI_HEIGHT}", 
        "format": "jpg"
    })

    print(f"Downloading {UI_WIDTH}x{UI_HEIGHT} NDRE map...")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    OUTPUT_IMAGE.write_bytes(response.content)
    
    # Save to a distinct NDRE key in farm_data.json
    farm_data["satellite_analysis_ndre"] = {
        "index": "NDRE",
        "image_file": str(OUTPUT_IMAGE.relative_to(BACKEND_DIR)).replace("\\", "/"),
        "date_window": {
            "start": image_start.isoformat(),
            "end": image_end.isoformat()
        }
    }
    
    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(farm_data, file, indent=4)

    print(f"Saved perfect UI NDRE map to {OUTPUT_IMAGE}.")

if __name__ == "__main__":
    main()
