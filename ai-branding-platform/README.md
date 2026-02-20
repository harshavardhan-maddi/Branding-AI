# AI Branding Platform

Production-ready FastAPI + PostgreSQL SaaS for AI-driven branding. Includes JWT auth, Gemini generation, and Hugging Face inference for sentiment + logo creation.

## Backend Setup

1. Create a virtual environment and install dependencies:

```bash
cd ai-branding-platform/backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

2. Configure environment variables:

Copy `backend/.env` and update the values for `DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`, and `HF_API_KEY`.

3. Initialize the database:

- For quick local start, keep `AUTO_CREATE_TABLES=true` to auto-create tables on startup.
- For production, run Alembic migrations instead:

```bash
alembic revision --autogenerate -m "init"
alembic upgrade head
```

4. Run the API:

```bash
uvicorn main:app --reload
```

Swagger UI is available at `http://127.0.0.1:8000/docs`.

## Frontend Setup

Open the HTML files in `ai-branding-platform/frontend`. The UI stores JWTs in localStorage and sends `Authorization: Bearer <token>` on every request.

## Notes

- Set `ALLOWED_ORIGINS` to your frontend origin(s) before deploying.
- Generated outputs are saved in PostgreSQL under `generated_results`.
