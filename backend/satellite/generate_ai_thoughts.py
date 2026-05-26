from datetime import datetime
from pathlib import Path
import json
import sys

import google.generativeai as genai
import PIL.Image

from env_config import GEMINI_API_KEY, GEMINI_MODEL_NAME

BASE_DIR = Path(__file__).resolve().parent
SATELLITE_DIR = BASE_DIR
BACKEND_DIR = SATELLITE_DIR.parent
DATA_FILE = BACKEND_DIR / "data" / "farm_data.json"
IMAGE_DIR = SATELLITE_DIR / "images"

MAP_THOUGHT_CONFIG = {
    "ndmi": {
        "index": "NDMI",
        "image": "ndmi_map.jpg",
        "analysis_key": "satellite_analysis",
        "prompt": """
You are an expert agronomist. I am showing you an NDMI moisture map of a farm.

Legend:
- Red / Orange: bare soil or immediate watering needed
- Yellow: needs watering soon
- Light Green: adequate moisture
- Dark Green: well watered or healthy canopy

Write a very short, direct summary of the field's current moisture status.
Rules: maximum 6 sentences, under 50 words total, no bold text, no bullets, no greetings. Give one observation and one quick recommendation.
"""
    },
    "ndvi": {
        "index": "NDVI",
        "image": "ndvi_map.jpg",
        "analysis_key": "satellite_analysis_ndvi",
        "prompt": """
You are an expert agronomist. I am showing you an NDVI crop health map of a farm.

Legend:
- Brown / Yellow: bare soil, dead crop, or severe stress
- Light Green: moderate or growing canopy
- Dark Green: healthy dense canopy
- Very Dark Green: peak vigor

Write a very short, direct summary of the field's crop health.
Rules: maximum 6 sentences, under 50 words total, no bold text, no bullets, no greetings. Give one observation and one quick scouting recommendation.
"""
    },
    "ndre": {
        "index": "NDRE",
        "image": "ndre_map.jpg",
        "analysis_key": "satellite_analysis_ndre",
        "prompt": """
You are an expert agronomist. I am showing you an NDRE nutrient and nitrogen map of a farm.

Legend:
- Red / Orange: severe nutrient deficiency or low nitrogen
- Yellow: average baseline nutrients
- Light Green: good chlorophyll levels
- Dark Green: optimal nitrogen and high vigor

Write a very short, direct summary of the field's nutrient status.
Rules: maximum 6 sentences, under 50 words total, no bold text, no bullets, no greetings. Give one observation and one actionable fertilizer recommendation.
"""
    },
    "msavi2": {
        "index": "MSAVI2",
        "image": "msavi2_map.jpg",
        "analysis_key": "satellite_analysis_msavi2",
        "prompt": """
You are an expert agronomist. I am showing you an MSAVI2 early growth map of a farm.

Legend:
- Brown: bare soil or no emergence
- Tan / Yellow: very sparse emergence
- Light Blue / Cyan: early seedling growth
- Teal / Dark Green: good establishment and healthy young crop

Write a very short, direct summary of germination and early establishment.
Rules: maximum 6 sentences, under 50 words total, no bold text, no bullets, no greetings. Give one observation and one recommendation about replanting or monitoring bare patches.
"""
    },
    "ndti": {
        "index": "NDTI",
        "image": "ndti_map.jpg",
        "analysis_key": "satellite_analysis_ndti",
        "prompt": """
You are an expert agronomist. I am showing you an NDTI tillage and residue map of a field.

Legend:
- Dark Brown: bare soil, intensive tillage, high erosion risk
- Tan: moderate tillage with some residue
- Pale Blue: no-till or heavy crop residue
- Teal: very dense stubble or cover crop

Write a very short, direct summary of soil surface cover and residue.
Rules: maximum 6 sentences, under 50 words total, no bold text, no bullets, no greetings. Give one observation and one recommendation about erosion risk or moisture retention.
"""
    }
}


def generate_and_save_thought(map_type):
    config = MAP_THOUGHT_CONFIG.get(map_type)
    if not config:
        supported = ", ".join(MAP_THOUGHT_CONFIG)
        raise ValueError(f"Unknown map type '{map_type}'. Use one of: {supported}.")

    image_path = IMAGE_DIR / config["image"]
    if not image_path.exists():
        raise FileNotFoundError(f"Missing {config['index']} image: {image_path}")

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing from the .env file.")

    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(GEMINI_MODEL_NAME)
    with PIL.Image.open(image_path) as map_image:
        response = model.generate_content([config["prompt"], map_image])
    thought = response.text.strip()

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Missing farm data file: {DATA_FILE}")

    with DATA_FILE.open("r", encoding="utf-8") as file:
        farm_data = json.load(file)

    farm_data.setdefault("ai_thoughts", {})
    farm_data["ai_thoughts"][map_type] = {
        "index": config["index"],
        "text": thought,
        "updated_at": datetime.now().isoformat(timespec="seconds")
    }
    farm_data.setdefault(config["analysis_key"], {})
    farm_data[config["analysis_key"]]["ai_thought"] = thought

    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(farm_data, file, indent=4)

    print(thought)
    return thought


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python generate_ai_thoughts.py <ndmi|ndvi|ndre|msavi2|ndti>")
    generate_and_save_thought(sys.argv[1].lower())
