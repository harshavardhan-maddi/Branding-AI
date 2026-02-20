# AI Branding Platform

Full‑stack AI branding SaaS built with FastAPI, PostgreSQL, JWT auth, Gemini for text, and Hugging Face for sentiment + logo generation.

## Requirements
- Python 3.10+
- PostgreSQL 13+
- Gemini API key
- Hugging Face access token (Inference permission)

## 1) Clone
```bash
git clone https://github.com/harshavardhan-maddi/Branding-AI.git
cd Branding-AI
```
Windows(Powershell)
```
cd ai-branding-platform/backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```
macOS/Linux
```
cd ai-branding-platform/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
Create DB 
```
CREATE DATABASE ai_branding;
```
Create env
```
Create ai-branding-platform/backend/.env:
```
```
DATABASE_URL=postgresql://postgres:${POSTGRES_PASSWORD}@localhost:5432/ai_branding
POSTGRES_PASSWORD=your_postgres_password

JWT_SECRET_KEY=change_this_to_a_long_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=gemini-2.5-flash

HF_API_KEY=your_huggingface_token
HF_PROVIDER=hf-inference
HF_SENTIMENT_MODEL=distilbert/distilbert-base-uncased-finetuned-sst-2-english
HF_IMAGE_MODEL=black-forest-labs/FLUX.1-schnell
HF_IMAGE_MODEL_FALLBACKS=black-forest-labs/FLUX.1-dev,stabilityai/stable-diffusion-xl-base-1.0

ALLOWED_ORIGINS=*
AUTO_CREATE_TABLES=true
```
Run API 
```
uvicorn main:app --port 8001 --reload
```
 Frontend
Option A (open directly):
Open index.html in browser

Option B (static server):
```
cd ai-branding-platform/frontend
python -m http.server 5500
```
 Usage
Register → Login
Use Brand / Logo / Content / Sentiment tools
Results are stored in PostgreSQL (generated_results)


Common Issues
Failed to fetch → backend not running on http://127.0.0.1:8001 or CORS blocked.
Gemini quota error → quota is tied to the Google project, not the key.
HF 404 → model not supported by hf-inference.


