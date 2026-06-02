# Agrilutions

Agrilutions is an intelligent farm-management web application for mapping a farm, viewing satellite-based field insights, running crop decision-support models, and chatting with an AI assistant that understands the saved farm context.

The app is built as a Flask project with a plain HTML/CSS/JavaScript frontend, Leaflet maps, Google Earth Engine satellite scripts, Gemini-powered AI responses, PDF-based RAG, and local machine-learning model inference.

## Website
<img width="1919" height="1088" alt="landing" src="https://github.com/user-attachments/assets/a94022c2-45d0-4d4c-8378-26fc70e734b1" />
<img width="1919" height="1090" alt="inp1" src="https://github.com/user-attachments/assets/83f27a8d-e03e-459b-af3d-880a944f8bc6" />
<img width="1919" height="1087" alt="inp2" src="https://github.com/user-attachments/assets/d06b3f8d-e248-481a-aa17-51d157900544" />
<img width="1919" height="1087" alt="inp22" src="https://github.com/user-attachments/assets/d396201e-9815-48b6-bcda-6a0a5c6076e2" />
<img width="1919" height="1087" alt="inp3" src="https://github.com/user-attachments/assets/96141d24-4256-4c10-aa2c-d4b0699ef40e" />
<img width="1917" height="1088" alt="dash1" src="https://github.com/user-attachments/assets/99d81f82-7443-4920-b2fc-32fc502be965" />
<img width="1919" height="1090" alt="dash2" src="https://github.com/user-attachments/assets/4ac10b16-96b1-427b-b2b0-891c3a53b69f" />
<img width="1919" height="1089" alt="dash3" src="https://github.com/user-attachments/assets/2aea304a-91de-4940-94e8-c986b743f394" />
<img width="1919" height="1087" alt="dash4" src="https://github.com/user-attachments/assets/2e15d0fb-13a7-4d5e-a089-8299e327b882" />
<img width="1919" height="1086" alt="dash5" src="https://github.com/user-attachments/assets/1145e9a6-4ff1-4dd2-b54e-5dd6abaac81d" />
<img width="1919" height="1087" alt="dash6" src="https://github.com/user-attachments/assets/53a701d4-91af-499d-9347-52c0f2eb404e" />
<img width="1919" height="1090" alt="chat1" src="https://github.com/user-attachments/assets/c7f4de47-147a-4578-b1e7-b09bca5b6971" />
<img width="1919" height="1088" alt="mic1" src="https://github.com/user-attachments/assets/94d53c03-5e62-441c-ba2e-bb1d214abc81" />
<img width="1919" height="1088" alt="mic2" src="https://github.com/user-attachments/assets/a7ef62f2-c269-48ba-90a0-652cbd4cae85" />
<img width="1919" height="1086" alt="mic3" src="https://github.com/user-attachments/assets/87b375ee-aa7c-4d1f-b636-c7bd427e5373" />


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
