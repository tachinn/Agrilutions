from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_from_directory, abort
from datetime import datetime, timezone
from dotenv import load_dotenv
import json
import os
import subprocess
import sys
import uuid

try:
    from chatbot.rag.pdf_rag import PdfRagService
except ImportError:
    from backend.chatbot.rag.pdf_rag import PdfRagService

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / 'frontend'
load_dotenv(PROJECT_ROOT / '.env', override=True)

app = Flask(
    __name__,
    template_folder=str(FRONTEND_DIR / 'templates'),
    static_folder=str(FRONTEND_DIR / 'static'),
    static_url_path='/static'
)

DATA_FILE = BACKEND_DIR / 'farm_data.json'
CHATBOT_DIR = BACKEND_DIR / 'chatbot'
USAGE_FILE = CHATBOT_DIR / 'model_usage.json'
HISTORY_FILE = CHATBOT_DIR / 'chat_history.json'
USER_FILE = CHATBOT_DIR / 'user_context.json'
CHATBOT_UPLOADS_DIR = CHATBOT_DIR / 'uploads'
IMAGE_DETECTION_IMAGE_DIR = CHATBOT_UPLOADS_DIR / 'disease_images'
CHATBOT_UPLOAD_DIR = CHATBOT_UPLOADS_DIR / 'chat_images'
CHATBOT_RAG_DIR = CHATBOT_DIR / 'rag'
CHATBOT_RAG_FILES_DIR = CHATBOT_RAG_DIR / 'files'
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "gemini-3.1-flash-lite").strip().strip('"').strip("'")
try:
    PDF_RAG_TOP_K = int(os.getenv("PDF_RAG_TOP_K", "4"))
except ValueError:
    PDF_RAG_TOP_K = 4
IMAGE_SEARCH_DIRS = [
    BACKEND_DIR,
    BACKEND_DIR / 'satellite',
    BACKEND_DIR / 'satellite' / 'images',
    FRONTEND_DIR / 'static',
    PROJECT_ROOT
]

MAP_CONFIG = {
    "ndmi": {
        "script": "generate_ndmi_map.py",
        "image": "ndmi_map.jpg",
        "analysis_key": "satellite_analysis",
        "thought_key": "ndmi"
    },
    "ndvi": {
        "script": "generate_ndvi_map.py",
        "image": "ndvi_map.jpg",
        "analysis_key": "satellite_analysis_ndvi",
        "thought_key": "ndvi"
    },
    "ndre": {
        "script": "generate_ndre_map.py",
        "image": "ndre_map.jpg",
        "analysis_key": "satellite_analysis_ndre",
        "thought_key": "ndre"
    },
    "msavi2": {
        "script": "generate_msavi2_map.py",
        "image": "msavi2_map.jpg",
        "analysis_key": "satellite_analysis_msavi2",
        "thought_key": "msavi2"
    },
    "ndti": {
        "script": "generate_ndti_map.py",
        "image": "ndti_map.jpg",
        "analysis_key": "satellite_analysis_ndti",
        "thought_key": "ndti"
    }
}

DEFAULT_FARM_DATA = {
    "location": {
        "country": "India",
        "state": "",
        "district": "",
        "taluka": "",
        "city": "",
        "address": "",
        "center": {}
    },
    "area": {},
    "geojson": {},
    "crops": [],
    "crop_details": [],
    "resources": {
        "machines": [],
        "fertilizers": []
    },
    "others": {
        "problems": [],
        "notes": ""
    }
}

MODELS_DIR = BACKEND_DIR / 'models'
FERTILIZER_MODEL_DIR = MODELS_DIR / 'fertilizer_quantity'
FERTILIZER_INPUTS = [
    "N",
    "P",
    "K",
    "OC",
    "Zinc",
    "Magnesium",
    "Ferrous",
    "Manganese",
    "Boron",
    "Calcium",
    "Sulphur",
    "Copper",
    "pH",
    "EC",
    "Sodium",
    "Free Lime"
]
FERTILIZER_OUTPUTS = [
    "Urea",
    "DAP",
    "MOP",
    "SSP",
    "Zinc Sulphate"
]
_fertilizer_model = None
_fertilizer_scaler = None
YIELD_MODEL_DIR = MODELS_DIR / 'crop_yield'
YIELD_DATA_FILE = YIELD_MODEL_DIR / 'yield_df.csv'
YIELD_DATA_FALLBACK_FILE = PROJECT_ROOT / 'training' / 'crop_yield' / 'yield_df.csv'
YIELD_NUMERIC_INPUTS = [
    "Year",
    "average_rain_fall_mm_per_year",
    "pesticides_tonnes",
    "avg_temp"
]
_yield_model = None
_yield_scaler = None
_yield_columns = None
DISEASE_MODEL_DIR = MODELS_DIR / 'disease_detection'
_disease_model = None
_disease_class_names = None
_disease_transforms = None
pdf_rag_service = PdfRagService(CHATBOT_RAG_FILES_DIR)

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

def get_farm_data():
    """Helper to read the farm database file."""
    if not DATA_FILE.exists():
        return get_default_farm_data()
    try:
        with DATA_FILE.open('r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError:
        return get_default_farm_data()

    if not isinstance(data, dict):
        return get_default_farm_data()

    default_data = get_default_farm_data()
    for key, value in default_data.items():
        data.setdefault(key, value)
    return data

def get_default_farm_data():
    """Returns a fresh default farm-data object."""
    return json.loads(json.dumps(DEFAULT_FARM_DATA))

def get_farm_boundary_geometry(farm_data):
    """Returns the saved GeoJSON geometry only when a farm boundary exists."""
    geojson = (farm_data or {}).get("geojson") or {}
    if not isinstance(geojson, dict):
        return None

    geometry = geojson.get("geometry")
    if not isinstance(geometry, dict) or not geometry.get("coordinates"):
        return None

    return geometry

def read_json_file(path, default):
    """Reads JSON files that may be empty while preserving a known shape."""
    if not path.exists() or not path.stat().st_size:
        return default
    try:
        with path.open('r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return default

def write_json_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)

def as_list(value):
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    return [value]

def compact_list(value):
    return [item for item in as_list(value) if item not in (None, "")]

def build_full_address(location):
    return ", ".join(
        str(location.get(key, "")).strip()
        for key in ("address", "city", "taluka", "district", "state", "country")
        if str(location.get(key, "")).strip()
    )

def build_user_profile(farm_data):
    """Builds the fixed chatbot user context from farm_data.json."""
    location = farm_data.get("location") or {}
    area = farm_data.get("area") or {}
    resources = farm_data.get("resources") or {}
    others = farm_data.get("others") or {}
    ai_thoughts = farm_data.get("ai_thoughts") or {}

    maps = []
    for map_type, config in MAP_CONFIG.items():
        analysis = farm_data.get(config["analysis_key"]) or {}
        image_file = analysis.get("image_file") or f"satellite/images/{config['image']}"
        thought = (
            ai_thoughts.get(config["thought_key"], {}).get("text")
            or analysis.get("ai_thought")
            or ""
        )
        maps.append({
            "type": map_type,
            "index": analysis.get("index") or config["thought_key"].upper(),
            "image_file": image_file,
            "date_window": analysis.get("date_window") or {},
            "ai_thought": thought,
            "updated_at": ai_thoughts.get(config["thought_key"], {}).get("updated_at", "")
        })

    return {
        "schema": "agrilutions_user_farm_context_v1",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "farm": {
            "location": {
                "country": location.get("country", "India"),
                "state": location.get("state", ""),
                "district": location.get("district", ""),
                "taluka": location.get("taluka", ""),
                "city": location.get("city", ""),
                "address": location.get("address", ""),
                "center": location.get("center") or {},
                "full_address": build_full_address(location)
            },
            "area": {
                "square_meters": area.get("square_meters", ""),
                "hectares": area.get("hectares", ""),
                "acres": area.get("acres", "")
            },
            "crops": compact_list(farm_data.get("crops")),
            "crop_details": as_list(farm_data.get("crop_details")),
            "resources": {
                "machines": compact_list(resources.get("machines")),
                "fertilizers": compact_list(resources.get("fertilizers"))
            },
            "others": {
                "problems": compact_list(others.get("problems")),
                "notes": others.get("notes", "")
            },
            "boundary_geojson": farm_data.get("geojson") or {}
        },
        "satellite": {
            "maps": maps,
            "ai_thoughts": ai_thoughts
        }
    }

def sync_user_context(farm_data=None):
    """Keeps chatbot/user_context.json synced with the current farm data."""
    user_profile = build_user_profile(farm_data or get_farm_data())
    write_json_file(USER_FILE, user_profile)
    return user_profile

def get_chat_history(limit=20):
    history_data = read_json_file(HISTORY_FILE, {"messages": []})
    if isinstance(history_data, list):
        messages = history_data
    elif isinstance(history_data, dict):
        messages = history_data.get("messages", [])
    else:
        messages = []
    return messages[-limit:]

def get_all_chat_history():
    history_data = read_json_file(HISTORY_FILE, {"messages": []})
    if isinstance(history_data, list):
        return history_data
    if isinstance(history_data, dict):
        return history_data.get("messages", [])
    return []

def chat_image_url(image_path):
    relative_path = Path(str(image_path).replace('\\', '/'))
    if relative_path.is_absolute() or '..' in relative_path.parts:
        return ""

    parts = relative_path.parts
    if len(parts) >= 4 and parts[-3:] and parts[-3] == 'chatbot' and parts[-2] == 'chat_images':
        return f"/api/chat-image/{parts[-1]}"
    if len(parts) >= 2 and parts[-2] == 'chat_images':
        return f"/api/chat-image/{parts[-1]}"
    return ""

def format_chat_messages_for_client(messages):
    formatted_messages = []
    for message in messages:
        if not isinstance(message, dict):
            continue
        formatted = {
            "role": message.get("role", ""),
            "content": message.get("content", ""),
            "timestamp": message.get("timestamp", "")
        }
        image_urls = [
            url for url in (
                chat_image_url(path)
                for path in as_list(message.get("image_paths"))
            )
            if url
        ]
        if image_urls:
            formatted["image_urls"] = image_urls
        formatted_messages.append(formatted)
    return formatted_messages

def append_chat_history(user_message, assistant_message, image_paths=None):
    history_data = read_json_file(HISTORY_FILE, {"messages": []})
    if isinstance(history_data, list):
        history_data = {"messages": history_data}
    elif not isinstance(history_data, dict):
        history_data = {"messages": []}

    messages = history_data.setdefault("messages", [])
    timestamp = datetime.now(timezone.utc).isoformat()
    messages.append({
        "timestamp": timestamp,
        "role": "user",
        "content": user_message,
        "image_paths": image_paths or []
    })
    messages.append({
        "timestamp": timestamp,
        "role": "assistant",
        "content": assistant_message
    })
    write_json_file(HISTORY_FILE, history_data)

def get_recent_model_usage(limit=3):
    usage_data = read_json_file(USAGE_FILE, {"model_usage": []})
    if isinstance(usage_data, list):
        history = usage_data
    elif isinstance(usage_data, dict):
        history = usage_data.get("model_usage", [])
    else:
        history = []
    return history[-limit:]

def save_chat_uploads(uploaded_files):
    CHATBOT_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_paths = []
    for uploaded_file in uploaded_files:
        if not uploaded_file or not (uploaded_file.mimetype or "").startswith("image/"):
            continue
        original_name = Path(uploaded_file.filename or "chat_image").name
        suffix = Path(original_name).suffix.lower()
        if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
            suffix = ".jpg"
        image_path = CHATBOT_UPLOAD_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{suffix}"
        uploaded_file.save(image_path)
        saved_paths.append(str(image_path.resolve().relative_to(PROJECT_ROOT)))
    return saved_paths

def build_assistant_prompt(message, user_profile, chat_history, recent_usage, pdf_context):
    pdf_context_text = pdf_context.get("context") if isinstance(pdf_context, dict) else ""
    pdf_sources = pdf_context.get("sources") if isinstance(pdf_context, dict) else []
    return "\n\n".join([
        "You are Agrilutions Ask AI, a practical farming assistant for the logged-in user's farm.",
        "Answer only what the user asked. Do not volunteer satellite analysis, model history, or farm recommendations unless the user's message asks for that kind of help.",
        "For greetings, small talk, or short acknowledgements, reply naturally in one short sentence.",
        "Use the user's farm profile, satellite map context, chat history, recent model outputs, and PDF knowledge base only when they are relevant to the current message.",
        "When PDF context is relevant, base your answer on the provided excerpts and mention the PDF source name/page briefly when useful.",
        "If the PDFs do not contain enough information for the user's question, say that the PDF knowledge base does not have enough detail instead of inventing an answer.",
        "If images are attached, inspect them and include observations related to the user's question. Keep advice clear, actionable, and concise.",
        f"USER FARM CONTEXT FROM user.json:\n{json.dumps(user_profile, indent=2)}",
        f"RECENT CHAT HISTORY FROM history.json:\n{json.dumps(chat_history, indent=2)}",
        f"PREVIOUS 3 MODEL USAGE ENTRIES FROM usage.json:\n{json.dumps(recent_usage, indent=2)}",
        f"RELEVANT PDF KNOWLEDGE BASE EXCERPTS FROM backend/chatbot/rag/files:\n{pdf_context_text or '[No relevant PDF excerpts found.]'}",
        f"PDF SOURCES FOR THE EXCERPTS:\n{json.dumps(pdf_sources, indent=2)}",
        f"CURRENT USER MESSAGE:\n{message or '[User attached image(s) without text.]'}"
    ])

def is_simple_greeting(message):
    cleaned = " ".join((message or "").lower().replace("!", " ").replace(".", " ").replace(",", " ").split())
    greetings = {
        "hi",
        "hii",
        "hiii",
        "hello",
        "helo",
        "hey",
        "hey there",
        "good morning",
        "good afternoon",
        "good evening"
    }
    return cleaned in greetings

def open_context_images(user_profile, uploaded_image_paths):
    """Adds satellite maps and uploaded images as Gemini visual context."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("pillow is required for image context.") from exc

    images = []
    for map_info in user_profile.get("satellite", {}).get("maps", []):
        image_path = resolve_project_image(map_info.get("image_file"))
        if image_path:
            images.append(Image.open(image_path).convert("RGB"))

    for image_path in uploaded_image_paths:
        resolved = (PROJECT_ROOT / image_path).resolve()
        try:
            resolved.relative_to(PROJECT_ROOT)
        except ValueError:
            continue
        if resolved.exists() and resolved.is_file():
            images.append(Image.open(resolved).convert("RGB"))

    return images[:8]

def generate_assistant_reply(message, uploaded_image_paths):
    try:
        import google.generativeai as genai
    except ImportError as exc:
        raise RuntimeError("google-generativeai is required for Ask AI. Install it in the Flask environment.") from exc

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing from the .env file.")

    if not uploaded_image_paths and is_simple_greeting(message):
        reply = "Hello! How can I help you today?"
        append_chat_history(message, reply, uploaded_image_paths)
        return reply

    user_profile = sync_user_context()
    chat_history = get_chat_history()
    recent_usage = get_recent_model_usage(3)
    pdf_context = pdf_rag_service.retrieve(message, k=PDF_RAG_TOP_K)
    prompt = build_assistant_prompt(message, user_profile, chat_history, recent_usage, pdf_context)
    images = open_context_images(user_profile, uploaded_image_paths)

    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(GEMINI_MODEL_NAME)
    response = model.generate_content([prompt, *images])
    reply = (getattr(response, "text", "") or "").strip()
    if not reply:
        reply = "I could not generate a response from the available context. Please try again with a little more detail."
    append_chat_history(message, reply, uploaded_image_paths)
    return reply

def resolve_project_image(image_name):
    """Finds generated project images after backend files were moved."""
    if not image_name:
        return None

    relative_image = Path(str(image_name).replace('\\', '/'))
    if relative_image.is_absolute() or '..' in relative_image.parts:
        return None

    for base_dir in IMAGE_SEARCH_DIRS:
        candidate = (base_dir / relative_image).resolve()
        try:
            candidate.relative_to(base_dir.resolve())
        except ValueError:
            continue
        if candidate.exists() and candidate.is_file():
            return candidate

    return None

def compact_subprocess_error(result, fallback):
    """Keeps browser-facing errors short while avoiding raw tracebacks."""
    output = (result.stderr or result.stdout or "").strip()
    if not output:
        return fallback

    lines = [line.strip() for line in output.splitlines() if line.strip()]
    for line in reversed(lines):
        if not line.startswith("File ") and not line.startswith("Traceback"):
            return line[:240]

    return fallback

def append_model_usage(model_name, inputs, outputs, image_path=None):
    """Appends model input/output history for chatbot context."""
    CHATBOT_DIR.mkdir(parents=True, exist_ok=True)

    usage_data = {}
    if USAGE_FILE.exists() and USAGE_FILE.stat().st_size:
        try:
            with USAGE_FILE.open('r', encoding='utf-8') as f:
                usage_data = json.load(f)
        except json.JSONDecodeError:
            usage_data = {}

    if isinstance(usage_data, list):
        history = usage_data
        usage_data = {"model_usage": history}
    elif isinstance(usage_data, dict):
        history = usage_data.setdefault("model_usage", [])
    else:
        history = []
        usage_data = {"model_usage": history}

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": model_name,
        "inputs": inputs,
        "outputs": outputs
    }
    if image_path:
        entry["image_path"] = str(Path(image_path).resolve().relative_to(PROJECT_ROOT))

    history.append(entry)
    with USAGE_FILE.open('w', encoding='utf-8') as f:
        json.dump(usage_data, f, indent=4)

def save_disease_upload(uploaded_file):
    """Saves an uploaded disease image for later chatbot context."""
    IMAGE_DETECTION_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    original_name = Path(uploaded_file.filename or "leaf_image").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
        suffix = ".jpg"
    image_path = IMAGE_DETECTION_IMAGE_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{suffix}"
    uploaded_file.save(image_path)
    return image_path

def get_fertilizer_model():
    """Loads the fertilizer quantity model lazily so normal pages stay fast."""
    global _fertilizer_model, _fertilizer_scaler
    if _fertilizer_model is not None and _fertilizer_scaler is not None:
        return _fertilizer_model, _fertilizer_scaler

    try:
        import joblib
    except ImportError as exc:
        raise RuntimeError("joblib is required to run this model. Install joblib in the Flask environment.") from exc

    model_path = FERTILIZER_MODEL_DIR / 'xgboost.pkl'
    scaler_path = FERTILIZER_MODEL_DIR / 'scaler.pkl'
    if not model_path.exists() or not scaler_path.exists():
        raise RuntimeError("Fertilizer model files were not found.")

    try:
        _fertilizer_model = joblib.load(model_path)
        _fertilizer_scaler = joblib.load(scaler_path)
    except ModuleNotFoundError as exc:
        raise RuntimeError(f"{exc.name} is required to load the saved fertilizer model.") from exc
    return _fertilizer_model, _fertilizer_scaler

def get_yield_model():
    """Loads the crop yield model and its encoded training columns lazily."""
    global _yield_model, _yield_scaler, _yield_columns
    if _yield_model is not None and _yield_scaler is not None and _yield_columns is not None:
        return _yield_model, _yield_scaler, _yield_columns

    try:
        import joblib
    except ImportError as exc:
        raise RuntimeError("joblib is required to run this model. Install joblib in the Flask environment.") from exc

    model_path = YIELD_MODEL_DIR / 'bagging_regressor.pkl'
    scaler_path = YIELD_MODEL_DIR / 'scaler.pkl'
    columns_path = YIELD_MODEL_DIR / 'model_columns.pkl'
    if not model_path.exists() or not scaler_path.exists() or not columns_path.exists():
        raise RuntimeError("Yield model files were not found.")

    try:
        _yield_model = joblib.load(model_path)
        _yield_scaler = joblib.load(scaler_path)
        _yield_columns = joblib.load(columns_path)
    except ModuleNotFoundError as exc:
        raise RuntimeError(f"{exc.name} is required to load the saved yield model.") from exc
    return _yield_model, _yield_scaler, _yield_columns

def normalize_yield_item(item):
    """Matches the item cleanup used during yield model training."""
    replacements = {
        "Rice, paddy": "Rice",
        "Sweet potatoes": "Sweet Potatoes",
        "Plantains and others": "Plantains"
    }
    return replacements.get(item, item)

def get_yield_options():
    """Reads small option lists for the yield predictor form."""
    data_file = YIELD_DATA_FILE if YIELD_DATA_FILE.exists() else YIELD_DATA_FALLBACK_FILE
    if not data_file.exists():
        return {"areas": [], "items": []}

    import csv
    areas = set()
    items = set()
    with data_file.open('r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("Area"):
                areas.add(row["Area"])
            if row.get("Item"):
                items.add(normalize_yield_item(row["Item"]))

    return {
        "areas": sorted(areas),
        "items": sorted(items)
    }

@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({"success": False, "error": "Image is too large. Please upload an image under 16 MB."}), 413

@app.errorhandler(404)
def not_found(error):
    if request.path.startswith('/api/'):
        return jsonify({"success": False, "error": f"API route not found: {request.path}"}), 404
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_server_error(error):
    if request.path.startswith('/api/'):
        return jsonify({"success": False, "error": "Internal server error. Check the Flask terminal for details."}), 500
    return jsonify({"success": False, "error": "Internal server error."}), 500

def get_disease_model():
    """Loads the plant disease image classifier lazily."""
    global _disease_model, _disease_class_names, _disease_transforms
    if _disease_model is not None and _disease_class_names is not None and _disease_transforms is not None:
        return _disease_model, _disease_class_names, _disease_transforms

    try:
        import torch
        import torch.nn as nn
        from torchvision import models, transforms
    except ImportError as exc:
        raise RuntimeError(f"{exc.name} is required to run the disease model.") from exc

    model_path = DISEASE_MODEL_DIR / 'plant_disease_model.pth'
    class_names_path = DISEASE_MODEL_DIR / 'class_names.pth'
    if not model_path.exists() or not class_names_path.exists():
        raise RuntimeError("Disease model files were not found.")

    def load_torch_file(path):
        try:
            return torch.load(path, map_location=torch.device('cpu'), weights_only=False)
        except TypeError:
            return torch.load(path, map_location=torch.device('cpu'))

    num_classes = 23
    model = models.mobilenet_v2(weights=None)
    model.classifier[1] = nn.Linear(model.last_channel, num_classes)
    model.load_state_dict(load_torch_file(model_path))
    model.eval()

    _disease_model = model
    _disease_class_names = load_torch_file(class_names_path)
    _disease_transforms = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    return _disease_model, _disease_class_names, _disease_transforms

# --- PAGE ROUTES ---

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/farm')
def my_farm():
    return render_template('farm.html')

@app.route('/onboard')
def onboard():
    return render_template('onboarding.html')

@app.route('/assistant')
def assistant():
    sync_user_context()
    return render_template('assistant.html')

@app.route('/solutions')
def solutions():
    return render_template('solutions.html')

@app.route('/satellite-analysis-image')
def satellite_analysis_image():
    """Serves the latest generated satellite analysis image."""
    return map_image("ndmi")

@app.route('/moisture-scale-key')
def moisture_scale_key():
    """Serves the moisture scale key image."""
    image_path = resolve_project_image('moisture_legend.png') or resolve_project_image('moisture_scale_key.png')

    if not image_path:
        abort(404)

    return send_from_directory(image_path.parent, image_path.name)

@app.route('/health-analysis-image')
def health_analysis_image():
    """Serves the latest generated crop health image."""
    return map_image("ndvi")

@app.route('/analysis-image/<map_type>')
def map_image(map_type):
    """Serves generated satellite analysis images by map type."""
    config = MAP_CONFIG.get(map_type)
    if not config:
        abort(404)

    data = get_farm_data()
    analysis = data.get(config["analysis_key"]) or {}
    image_path = (
        resolve_project_image(config["image"])
        or resolve_project_image(analysis.get('image_file'))
    )

    if not image_path:
        abort(404)

    return send_from_directory(image_path.parent, image_path.name)

# --- API ENDPOINTS ---

@app.route('/api/status')
def get_status():
    """Returns the current farm data for the dashboard."""
    data = get_farm_data()
    sync_user_context(data)
    return jsonify(data)

@app.route('/api/assistant-chat', methods=['POST'])
def assistant_chat():
    """Returns Gemini chat responses using farm, maps, model usage, and history context."""
    try:
        if request.is_json:
            message = str((request.json or {}).get("message", "")).strip()
            uploaded_image_paths = []
        else:
            message = (request.form.get("message") or "").strip()
            uploaded_image_paths = save_chat_uploads(request.files.getlist("images"))

        if not message and not uploaded_image_paths:
            return jsonify({"success": False, "error": "Message or image is required."}), 400

        reply = generate_assistant_reply(message, uploaded_image_paths)
        return jsonify({"success": True, "reply": reply})
    except RuntimeError as e:
        return jsonify({"success": False, "error": str(e)}), 500
    except Exception as e:
        return jsonify({"success": False, "error": f"Ask AI failed: {e}"}), 500

@app.route('/api/assistant-history')
def assistant_history():
    """Returns saved Ask AI messages for continuous chat display."""
    return jsonify({
        "success": True,
        "messages": format_chat_messages_for_client(get_all_chat_history())
    })

@app.route('/api/assistant-history', methods=['DELETE'])
def clear_assistant_history():
    """Clears Ask AI chat history from the screen source and JSON file."""
    write_json_file(HISTORY_FILE, {"messages": []})
    return jsonify({"success": True})

@app.route('/api/chat-image/<path:filename>')
def chat_image(filename):
    """Serves saved Ask AI uploaded images for chat history only."""
    safe_name = Path(filename).name
    image_path = CHATBOT_UPLOAD_DIR / safe_name
    if not image_path.exists() or not image_path.is_file():
        abort(404)
    return send_from_directory(CHATBOT_UPLOAD_DIR, safe_name)

@app.route('/api/refresh-moisture-map', methods=['POST'])
def refresh_moisture_map():
    """Regenerates the moisture map image from the current farm boundary."""
    return refresh_map("ndmi")

@app.route('/api/refresh-map/<map_type>', methods=['POST'])
def refresh_map(map_type):
    """Regenerates a satellite map image from the current farm boundary."""
    config = MAP_CONFIG.get(map_type)
    if not config:
        return jsonify({"success": False, "error": "Unknown map type."}), 404

    farm_data = get_farm_data()
    if not get_farm_boundary_geometry(farm_data):
        return jsonify({
            "success": False,
            "error": "Farm boundary is missing. Complete onboarding or refill backend/farm_data.json before refreshing satellite maps."
        }), 400

    script_path = BACKEND_DIR / 'satellite' / config["script"]
    thought_script_path = BACKEND_DIR / 'satellite' / 'generate_ai_thoughts.py'

    if not script_path.exists():
        return jsonify({"success": False, "error": f"{config['script']} was not found."}), 404
    if not thought_script_path.exists():
        return jsonify({"success": False, "error": "generate_ai_thoughts.py was not found."}), 404

    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(script_path.parent),
            capture_output=True,
            text=True,
            timeout=240
        )

        if result.returncode != 0:
            return jsonify({
                "success": False,
                "error": compact_subprocess_error(result, "Map refresh failed.")
            }), 500

        thought_warning = ""
        thought_result = subprocess.run(
            [sys.executable, str(thought_script_path), map_type],
            cwd=str(thought_script_path.parent),
            capture_output=True,
            text=True,
            timeout=180
        )

        if thought_result.returncode != 0:
            thought_warning = compact_subprocess_error(thought_result, "AI thought refresh failed.")

        refreshed_data = get_farm_data()
        thought = (
            refreshed_data
            .get("ai_thoughts", {})
            .get(config["thought_key"], {})
            .get("text", "")
        )

        return jsonify({
            "success": True,
            "image_url": f"/analysis-image/{map_type}",
            "ai_thought": thought,
            "warning": thought_warning,
            "output": "\n".join(part for part in [result.stdout.strip(), thought_result.stdout.strip()] if part)
        })
    except subprocess.TimeoutExpired:
        return jsonify({"success": False, "error": "Moisture map refresh timed out."}), 504
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/predict-fertilizer-quantity', methods=['POST'])
def predict_fertilizer_quantity():
    """Predicts five fertilizer quantities from soil test inputs."""
    try:
        payload = request.json or {}
        values = []
        missing = []

        for field in FERTILIZER_INPUTS:
            raw_value = payload.get(field)
            if raw_value in (None, ""):
                missing.append(field)
                continue
            try:
                values.append(float(raw_value))
            except (TypeError, ValueError):
                return jsonify({"success": False, "error": f"{field} must be a number."}), 400

        if missing:
            return jsonify({
                "success": False,
                "error": f"Missing input values: {', '.join(missing)}."
            }), 400

        model, scaler = get_fertilizer_model()
        scaled_values = scaler.transform([values])
        prediction = model.predict(scaled_values)
        first_prediction = prediction[0] if hasattr(prediction, '__len__') else prediction

        outputs = []
        for name, value in zip(FERTILIZER_OUTPUTS, first_prediction):
            outputs.append({
                "name": name,
                "value": round(max(float(value), 0), 2),
                "unit": "kg/ha"
            })

        append_model_usage(
            "fertilizer_quantity",
            {field: value for field, value in zip(FERTILIZER_INPUTS, values)},
            outputs
        )
        return jsonify({"success": True, "outputs": outputs})
    except RuntimeError as e:
        return jsonify({"success": False, "error": str(e)}), 500
    except Exception as e:
        return jsonify({"success": False, "error": f"Prediction failed: {e}"}), 500

@app.route('/api/yield-options')
def yield_options():
    """Returns select options for the crop yield predictor."""
    return jsonify({"success": True, **get_yield_options()})

@app.route('/api/predict-yield', methods=['POST'])
def predict_yield():
    """Predicts crop yield from seasonal and crop inputs."""
    try:
        payload = request.json or {}
        item = normalize_yield_item(str(payload.get("Item", "")).strip())
        if not item:
            return jsonify({"success": False, "error": "Crop is required."}), 400

        numeric_values = {}
        for field in YIELD_NUMERIC_INPUTS:
            raw_value = payload.get(field)
            if raw_value in (None, ""):
                return jsonify({"success": False, "error": f"{field} is required."}), 400
            try:
                numeric_values[field] = float(raw_value)
            except (TypeError, ValueError):
                return jsonify({"success": False, "error": f"{field} must be a number."}), 400

        model, scaler, model_columns = get_yield_model()
        row = {column: 0 for column in model_columns}
        for field, value in numeric_values.items():
            if field in row:
                row[field] = value

        item_column = f"Item_{item}"
        if item_column in row:
            row[item_column] = 1

        values = [row[column] for column in model_columns]
        scaled_values = scaler.transform([values])
        prediction = model.predict(scaled_values)
        yield_value = float(prediction[0] if hasattr(prediction, '__len__') else prediction)

        outputs = [
            {
                "name": "Predicted Yield",
                "value": round(max(yield_value, 0), 2),
                "unit": "hg/ha"
            }
        ]
        append_model_usage(
            "crop_yield",
            {
                "Item": item,
                **numeric_values
            },
            outputs
        )
        return jsonify({"success": True, "outputs": outputs})
    except RuntimeError as e:
        return jsonify({"success": False, "error": str(e)}), 500
    except Exception as e:
        return jsonify({"success": False, "error": f"Prediction failed: {e}"}), 500

@app.route('/api/predict-disease', methods=['POST'])
def predict_disease():
    """Predicts crop disease from an uploaded leaf image."""
    try:
        uploaded_file = request.files.get('image')
        if not uploaded_file:
            return jsonify({"success": False, "error": "Image is required."}), 400
        if not (uploaded_file.mimetype or "").startswith("image/"):
            return jsonify({"success": False, "error": "Uploaded file must be an image."}), 400

        try:
            import torch
            from PIL import Image
        except ImportError as exc:
            return jsonify({"success": False, "error": f"{exc.name} is required to run the disease model."}), 500

        saved_image_path = save_disease_upload(uploaded_file)
        model, class_names, image_transforms = get_disease_model()
        image = Image.open(saved_image_path).convert('RGB')
        tensor = image_transforms(image).unsqueeze(0)

        with torch.no_grad():
            outputs = model(tensor)
            probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            confidence, predicted_idx = torch.max(probabilities, 0)

        prediction = str(class_names[predicted_idx.item()]).replace('___', ' - ').replace('_', ' ')
        outputs = [
            {
                "name": "Prediction",
                "value": prediction,
                "unit": ""
            },
            {
                "name": "Confidence",
                "value": round(confidence.item() * 100, 2),
                "unit": "%"
            }
        ]
        append_model_usage(
            "disease_detection",
            {
                "image_filename": uploaded_file.filename or "leaf_image",
                "image_mimetype": uploaded_file.mimetype
            },
            outputs,
            image_path=saved_image_path
        )
        return jsonify({"success": True, "outputs": outputs})
    except RuntimeError as e:
        return jsonify({"success": False, "error": str(e)}), 500
    except Exception as e:
        return jsonify({"success": False, "error": f"Prediction failed: {e}"}), 500

@app.route('/api/complete-onboarding', methods=['POST'])
def complete_onboarding():
    """Saves the full farm object."""
    try:
        final_data = request.json
        
        with DATA_FILE.open('w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=4)
        sync_user_context(final_data)
            
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/farm-profile', methods=['POST'])
def update_farm_profile():
    """Updates editable farm profile fields while preserving mapped geometry."""
    try:
        updates = request.json or {}
        data = get_farm_data()

        location = updates.get('location', {})
        data.setdefault('location', {})
        for key in ('state', 'district', 'taluka', 'city', 'address'):
            if key in location:
                data['location'][key] = location[key]

        crop_details = updates.get('crop_details', [])
        data['crop_details'] = crop_details
        data['crops'] = [crop.get('name', '') for crop in crop_details if crop.get('name')]

        data['resources'] = {
            'machines': updates.get('resources', {}).get('machines', []),
            'fertilizers': updates.get('resources', {}).get('fertilizers', [])
        }
        data['others'] = {
            'problems': updates.get('others', {}).get('problems', []),
            'notes': updates.get('others', {}).get('notes', '')
        }

        with DATA_FILE.open('w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        sync_user_context(data)

        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    """Client-side logout hook; farm data remains unchanged."""
    return jsonify({"success": True})

if __name__ == '__main__':
    sync_user_context()
    app.run(debug=True, use_reloader=False)
