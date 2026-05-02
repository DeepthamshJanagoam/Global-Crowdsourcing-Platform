# Backend API

FastAPI gateway for uploads, generation requests, storage URLs, and future database/auth logic.

## Run

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Start `ai-service` separately on port `8001`.

## Database

Development defaults to a local SQLite file so the API can start quickly. For the final stack, use PostgreSQL:

```bash
copy .env.example .env
```

Then set:

```text
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/global_textiles
JWT_SECRET_KEY=replace-with-a-long-random-secret
```
