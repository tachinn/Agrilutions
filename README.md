# Agrilutions

Agrilutions is an intelligent farm management web application built with Flask, HTML/CSS/JavaScript, Leaflet maps, Google Earth Engine satellite processing, Gemini-powered AI assistance, PDF RAG, and machine-learning models for farm decision support.

## Features

- Single-page farm onboarding with location, mapped boundary, crops, resources, fertilizers, problems, and notes.
- My Farm dashboard with saved farm boundary, satellite analysis maps, legends, and AI thoughts.
- Satellite layers for NDMI, NDVI, NDRE, MSAVI2, and NDTI.
- Ask AI chatbot with farm context, chat history, recent model usage, uploaded images, and PDF RAG context.
- Solutions page with Fertilizer Quantity Predictor, Yield Predictor, and Disease Detector workflows.
- Local JSON-based prototype persistence.

## Project Structure

```text
backend/
  app.py
  farm_data.json                  # starter farm data JSON, commit empty and refill locally
  chatbot/
    rag/
      pdf_rag.py
      files/                      # local RAG PDFs, ignored by Git
    uploads/                      # local uploaded images, ignored by Git
    chat_history.json             # starter chat history JSON, commit empty and refill locally
    model_usage.json              # starter model usage JSON, commit empty and refill locally
    user_context.json             # starter user context JSON, commit empty and refill locally
  models/
    fertilizer_quantity/          # model files ignored by Git
    crop_yield/                   # model files ignored by Git
    disease_detection/            # model files ignored by Git
  satellite/
    generate_ndmi_map.py
    generate_ndvi_map.py
    generate_ndre_map.py
    generate_msavi2_map.py
    generate_ndti_map.py
    generate_ai_thoughts.py
    env_config.py
    images/                       # generated maps, ignored by Git
frontend/
  templates/
  static/
training/
  fertilizer_quantity/            # notebooks can be committed, datasets are ignored
  crop_yield/                     # notebooks can be committed, datasets are ignored
  disease_detection/              # notebooks can be committed, datasets are ignored
```

## Large Files Not Included

Trained model files are intentionally ignored because GitHub rejects very large files and large binaries make the repository difficult to clone.

Download the trained model artifacts separately and place them here:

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

Recommended hosting options for model files:

- Google Drive
- Hugging Face Hub
- Kaggle Dataset
- OneDrive
- GitHub Releases, only for files that fit GitHub limits

## Local Runtime Files

The following JSON files are committed as empty starter files so the app has valid JSON on a fresh clone:

```text
backend/farm_data.json
backend/chatbot/chat_history.json
backend/chatbot/model_usage.json
backend/chatbot/user_context.json
```

The following folders are generated locally and are ignored by Git:

```text
backend/chatbot/uploads/
backend/chatbot/rag/files/
backend/satellite/images/
```

Add PDFs for RAG into:

```text
backend/chatbot/rag/files/
```

## Environment Variables

Create a `.env` file in the project root. Do not commit it.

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

`backend/satellite/env_config.py` reads these values for Google Earth Engine and Gemini integrations.

## Setup

1. Create and activate a Python environment.

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Add your `.env` file.

4. Add model files into `backend/models/...`.

5. Run the Flask app.

```bash
python backend/app.py
```

6. Open the app.

```text
http://127.0.0.1:5000
```

## Main Routes

```text
/                  Landing page
/onboard           Farm onboarding
/farm              My Farm dashboard
/assistant         Ask AI chatbot
/solutions         ML model workflows
```

## Key API Routes

```text
GET    /api/status
POST   /api/complete-onboarding
POST   /api/farm-profile
POST   /api/assistant-chat
GET    /api/assistant-history
DELETE /api/assistant-history
POST   /api/refresh-map/<map_type>
GET    /analysis-image/<map_type>
POST   /api/predict-fertilizer-quantity
GET    /api/yield-options
POST   /api/predict-yield
POST   /api/predict-disease
```

## PDF RAG

PDF RAG is implemented in:

```text
backend/chatbot/rag/pdf_rag.py
```

Place knowledge-base PDFs in:

```text
backend/chatbot/rag/files/
```

The index rebuilds automatically when PDFs are added, removed, or modified. Ask AI retrieves relevant PDF chunks and adds them to the Gemini prompt.

## Notes for GitHub Upload

Before pushing:

- Make sure `.env` is not tracked.
- Make sure model binaries are not tracked.
- Make sure training datasets, local uploaded files, RAG PDFs, and generated satellite images are not tracked.
- Keep the JSON files committed only as empty starter data, then refill them locally after cloning or running the app.
- Add download links for model files in this README before sharing the repository.

Useful check:

```bash
git status --short
```
