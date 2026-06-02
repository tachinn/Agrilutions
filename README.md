# Agrilutions

Agrilutions is an intelligent farm-management web application for mapping a farm, viewing satellite-based field insights, running crop decision-support models, and chatting with an AI assistant that understands the saved farm context.

The app is built as a Flask project with a plain HTML/CSS/JavaScript frontend, Leaflet maps, Google Earth Engine satellite scripts, Gemini-powered AI responses, PDF-based RAG, and local machine-learning model inference.

## Features

- Farm onboarding with address details, mapped boundary, crop details, machines, fertilizers, problems, and notes.
- My Farm dashboard with saved farm summary, Leaflet boundary preview, satellite analysis layers, legends, and AI thoughts.
- Satellite map refresh for NDMI, NDVI, NDRE, MSAVI2, and NDTI.
- Ask AI chat using farm profile, satellite context, chat history, recent model usage, uploaded images, and PDF knowledge-base excerpts.
- Solutions page with fertilizer quantity prediction, crop yield prediction, and plant disease detection.
- Local JSON persistence for prototype/demo use.

## Tech Stack

- Backend: Flask
- Frontend: HTML, CSS, JavaScript, Tailwind CDN, Font Awesome, Leaflet
- Satellite processing: Google Earth Engine
- AI assistant: Google Gemini
- PDF RAG: LangChain loaders/splitters, PyPDF, TF-IDF retrieval
- ML inference: joblib, scikit-learn, XGBoost, PyTorch, torchvision

## Project Structure

```text
backend/
  app.py
  farm_data.json
  chatbot/
    chat_history.json
    model_usage.json
    user_context.json
    rag/
      pdf_rag.py
      files/
    uploads/
      chat_images/
      disease_images/
  models/
    fertilizer_quantity/
    crop_yield/
    disease_detection/
  satellite/
    env_config.py
    generate_ai_thoughts.py
    generate_ndmi_map.py
    generate_ndvi_map.py
    generate_ndre_map.py
    generate_msavi2_map.py
    generate_ndti_map.py
    images/

frontend/
  templates/
    index.html
    onboarding.html
    farm.html
    assistant.html
    solutions.html
  static/
    css/main.css
    js/main.js

training/
  fertilizer_quantity/
  crop_yield/
  disease_detection/
```

## Setup

Create and activate a Python environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=
GEMINI_MODEL_NAME=gemini-3.1-flash-lite

GEE_TYPE=
GEE_PROJECT_ID=
GEE_PRIVATE_KEY_ID=
GEE_PRIVATE_KEY=
GEE_CLIENT_EMAIL=
GEE_CLIENT_ID=
GEE_AUTH_URI=
GEE_TOKEN_URI=
GEE_AUTH_PROVIDER_X509_CERT_URL=
GEE_CLIENT_X509_CERT_URL=
GEE_UNIVERSE_DOMAIN=
```

Run the app:

```bash
python backend/app.py
```

Open:

```text
http://127.0.0.1:5000
```

## Model Artifacts

Large model files are intentionally ignored by Git. Place the trained artifacts in these folders before using the Solutions page models:

```text
backend/models/fertilizer_quantity/
  xgboost.pkl
  scaler.pkl

backend/models/crop_yield/
  bagging_regressor.pkl
  model_columns.pkl
  scaler.pkl

backend/models/disease_detection/
  plant_disease_model.pth
  class_names.pth
```

Suggested hosting options for sharing model files:

- Google Drive
- Hugging Face Hub
- Kaggle Dataset
- OneDrive
- GitHub Releases, if the files fit GitHub limits

## Runtime Data

These JSON files store local prototype state:

```text
backend/farm_data.json
backend/chatbot/chat_history.json
backend/chatbot/model_usage.json
backend/chatbot/user_context.json
```

These directories are runtime/generated areas and should stay out of Git:

```text
backend/chatbot/uploads/
backend/chatbot/rag/files/
backend/satellite/images/
```

Add PDF knowledge-base files for Ask AI RAG here:

```text
backend/chatbot/rag/files/
```

The PDF index is rebuilt automatically when PDFs are added, removed, or changed.

## Main Pages

```text
/                  Landing page
/onboard           Farm onboarding
/farm              My Farm dashboard
/assistant         Ask AI chatbot
/solutions         ML model workflows
```

## API Routes

```text
GET    /api/status
POST   /api/complete-onboarding
POST   /api/farm-profile
POST   /api/assistant-chat
GET    /api/assistant-history
DELETE /api/assistant-history
GET    /api/chat-image/<filename>
POST   /api/refresh-map/<map_type>
GET    /analysis-image/<map_type>
POST   /api/predict-fertilizer-quantity
GET    /api/yield-options
POST   /api/predict-yield
POST   /api/predict-disease
POST   /api/logout
```

Supported satellite map types:

```text
ndmi
ndvi
ndre
msavi2
ndti
```

## Development Notes

- Do not commit `.env` or any service-account JSON.
- Do not commit trained model binaries, generated satellite images, uploaded images, RAG PDFs, or training datasets.
- Keep runtime JSON files small and safe before publishing the repository.
- The frontend is served by Flask from `frontend/templates` and `frontend/static`.
- The satellite scripts read farm geometry from `backend/farm_data.json` and write generated map metadata back into the same file.

Useful checks:

```bash
git status --short
python -m py_compile backend/app.py
node --check frontend/static/js/main.js
```

## Troubleshooting

- If a model endpoint reports missing files, confirm the required `.pkl` or `.pth` artifacts are present in `backend/models/...`.
- If Ask AI fails, confirm `GEMINI_API_KEY` is set and `google-generativeai` is installed in the active environment.
- If satellite refresh fails, confirm the farm boundary exists in `backend/farm_data.json` and all Google Earth Engine environment variables are set.
- If the app starts but static files do not load, run it from the project root with `python backend/app.py`.
