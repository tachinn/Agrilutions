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

OUTPUT_IMAGE = IMAGE_DIR / "ndvi_map.jpg"

# --- UI DIMENSIONS ---
UI_WIDTH = 651
UI_HEIGHT = 526
PADDING_METERS = 20

def calculate_perfect_aspect_ratio_bbox(farm_poly):
    """
    Implements your mathematical logic to find the perfect geographical 
    bounding box that matches the UI aspect ratio.
    """
    print("Calculating perfect geographical aspect ratio...")
    
    # 1 & 2. Buffer the farm by 20 meters first, then get the bounds in METERS (EPSG:3857)
    # This automatically handles the 20m padding on all sides safely.
    metric_bounds = farm_poly.buffer(PADDING_METERS).bounds(0.01, 'EPSG:3857').getInfo()
    
    # Extract the min and max coordinates in meters
    coords = metric_bounds['coordinates'][0]
    min_x = coords[0][0]
    min_y = coords[0][1]
    max_x = coords[2][0]
    max_y = coords[2][1]

    # 3. Compare differences
    diff_x = max_x - min_x
    diff_y = max_y - min_y

    # Calculate ratios
    ui_ratio = UI_WIDTH / UI_HEIGHT
    farm_ratio = diff_x / diff_y

    # 4, 5, 6, 7 & 8. Find the limiting axis and calculate needed padding
    if farm_ratio > ui_ratio:
        # Farm is "wider" than the UI box. X axis dictates the scale.
        needed_y = diff_x / ui_ratio
        padding_to_add = (needed_y - diff_y) / 2
        
        min_y -= padding_to_add
        max_y += padding_to_add
        print(f"Limiting axis is X. Added {padding_to_add:.2f} meters to Y axis.")
    else:
        # Farm is "taller" than the UI box. Y axis dictates the scale.
        needed_x = diff_y * ui_ratio
        padding_to_add = (needed_x - diff_x) / 2
        
        min_x -= padding_to_add
        max_x += padding_to_add
        print(f"Limiting axis is Y. Added {padding_to_add:.2f} meters to X axis.")

    # 9. Create the final perfect rectangle back in Earth Engine using the metric coordinates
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

    # Calculate the perfect UI bounding box using your logic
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

    # Generate NDVI (Plant Health Map) using bands B8 and B4
    ndvi = image.normalizedDifference(["B8", "B4"]).rename("NDVI")
    
    # 17-color Agronomic Palette for detailed Plant Health
    vis_params = {
        "min": 0.0, "max": 0.8,
        "palette": [
            "FFFFFF", "CE7E45", "DF923D", "F1B555", "FCD163", 
            "99B718", "74A901", "66A000", "529400", "3E8601", 
            "207401", "056201", "004C00", "023B01", "012E01", "011D01", "011301"
        ]
    }

    # Visualize over the new perfect rectangle
    visualized_image = ndvi.visualize(**vis_params).clip(ui_perfect_bbox)

    # Draw the exact farm boundary outline (kept black as per your template)
    boundary_outline = (
        ee.Image().byte().paint(featureCollection=farm_poly, color=1, width=3)
        .visualize(min=0, max=1, palette=["000000"])
    )
    
    final_map = visualized_image.blend(boundary_outline)

    # Export using the exact UI dimensions
    url = final_map.getThumbURL({
        "region": ui_perfect_bbox, 
        "dimensions": f"{UI_WIDTH}x{UI_HEIGHT}", # Force GEE to output your exact UI pixel size
        "format": "jpg"
    })

    print(f"Downloading {UI_WIDTH}x{UI_HEIGHT} map...")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    OUTPUT_IMAGE.write_bytes(response.content)
    
    # Write analysis data using a distinct key so it doesn't overwrite your moisture data
    farm_data["satellite_analysis_ndvi"] = {
        "index": "NDVI",
        "image_file": str(OUTPUT_IMAGE.relative_to(BACKEND_DIR)).replace("\\", "/"),
        "date_window": {
            "start": image_start.isoformat(),
            "end": image_end.isoformat()
        }
    }
    
    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(farm_data, file, indent=4)

    print(f"Saved perfect UI map to {OUTPUT_IMAGE}.")

if __name__ == "__main__":
    main()
