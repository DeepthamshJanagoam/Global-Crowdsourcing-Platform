# Development Roadmap

## Phase 1: MVP

- Replace old static pages with React frontend.
- Run FastAPI backend.
- Upload textile image.
- Generate text-to-image placeholder, then real Diffusers output.
- Generate image-to-image placeholder, then real Diffusers output.
- Save generated files.
- Add download and tile preview.

## Phase 2: AI Improvements

- Clean dataset.
- Add captions.
- Train first LoRA.
- Add ControlNet Canny/Lineart.
- Add inpainting for background changes.
- Add Real-ESRGAN upscaling.

## Phase 3: Crowdsourcing

- User authentication.
- Public gallery.
- Likes, comments, remix.
- Version history.
- Dataset contribution form.
- Moderation dashboard.

## Phase 4: Deployment

- Dockerize backend and AI service.
- Host frontend on Vercel/Netlify.
- Host backend on Render/Railway/Fly.io.
- Host AI service on GPU infra such as RunPod, Replicate, or Hugging Face Spaces.
- Use PostgreSQL and object storage.
