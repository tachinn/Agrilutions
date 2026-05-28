from pathlib import Path
import json
import os

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "gemini-3.1-flash-lite").strip().strip('"').strip("'")

SERVICE_ACCOUNT_FIELDS = {
    "type": "GEE_TYPE",
    "project_id": "GEE_PROJECT_ID",
    "private_key_id": "GEE_PRIVATE_KEY_ID",
    "private_key": "GEE_PRIVATE_KEY",
    "client_email": "GEE_CLIENT_EMAIL",
    "client_id": "GEE_CLIENT_ID",
    "auth_uri": "GEE_AUTH_URI",
    "token_uri": "GEE_TOKEN_URI",
    "auth_provider_x509_cert_url": "GEE_AUTH_PROVIDER_X509_CERT_URL",
    "client_x509_cert_url": "GEE_CLIENT_X509_CERT_URL",
    "universe_domain": "GEE_UNIVERSE_DOMAIN"
}


def get_earth_engine_credentials():
    service_account = {
        field: os.getenv(variable, "")
        for field, variable in SERVICE_ACCOUNT_FIELDS.items()
    }
    missing = [
        variable
        for field, variable in SERVICE_ACCOUNT_FIELDS.items()
        if not service_account[field]
    ]
    if missing:
        raise RuntimeError(f"Missing Earth Engine environment values: {', '.join(missing)}.")

    return (
        service_account["client_email"],
        service_account["project_id"],
        json.dumps(service_account)
    )


def load_farm_data(data_file):
    """Loads farm data and its saved boundary geometry for satellite scripts."""
    try:
        with Path(data_file).open("r", encoding="utf-8") as file:
            farm_data = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        raise RuntimeError("Farm data is missing or invalid. Complete onboarding before refreshing satellite maps.") from exc

    geojson = (farm_data or {}).get("geojson") or {}
    geometry = geojson.get("geometry") if isinstance(geojson, dict) else None
    if not isinstance(geometry, dict) or not geometry.get("coordinates"):
        raise RuntimeError("Farm boundary is missing. Complete onboarding or refill backend/farm_data.json before refreshing satellite maps.")

    return farm_data, geometry
