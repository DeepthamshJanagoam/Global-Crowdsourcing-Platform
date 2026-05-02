# Global Textile Crowdsourcing

AI-assisted platform for Indian textile pattern generation, editing, upscaling, and future community remixing.

## Current Structure

```text
frontend/       React app for upload, prompt, generation, output, tile preview
backend/        FastAPI gateway for auth, uploads, database models, and generation requests
ai-service/     FastAPI model service, placeholder outputs, and model vendor code
data/           Clean dataset workspace and existing raw datasets
docs/           Project, dataset, API, and ML documentation
storage/        Runtime uploads, generated images, and upscaled outputs
scripts/        Utility scripts for dataset preparation
```

Existing assets were sorted into:

```text
frontend/legacy-prototype/              Original HTML/CSS/JS prototype
frontend/legacy-prototype/assets/       Original background images
data/raw/textiles/                      Categorized textile image collection
data/raw/mixed_datasets/                Mixed image + spreadsheet dataset files
data/raw/ajrakh_original/               Original Ajrakh images
data/raw/ajrakh_resized/                Resized Ajrakh images
ai-service/vendor/stable-diffusion/     Existing CompVis Stable Diffusion clone
```

## Run Locally

Open three terminals.

```bash
cd ai-service
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm start
```

Then open `http://localhost:3000`.

## MVP Flow

1. Upload a textile pattern.
2. Enter an edit prompt.
3. Run image-to-image edit.
4. Preview generated result.
5. Upscale result.
6. View a 3x3 tile preview.

The AI service currently returns placeholder images so the product flow can be reviewed without GPU setup. Replace `ai-service/app/pipelines.py` with Diffusers and Real-ESRGAN code when your Colab pipeline is ready.

## Final Stack

- Frontend: React + TypeScript + Tailwind CSS
- Backend: FastAPI + PostgreSQL + SQLAlchemy + JWT
- AI service: FastAPI + Diffusers + PyTorch + SDXL + ControlNet + LoRA
- Upscaling: Real-ESRGAN
- Storage: local for development, Supabase Storage or Cloudinary for deployment

For PostgreSQL, copy `backend/.env.example` to `backend/.env` and update `DATABASE_URL`.

## Best Next Step

Implement real `img2img` in `ai-service/app/pipelines.py` using Diffusers, then add ControlNet Canny/Lineart to preserve textile motif structure.
