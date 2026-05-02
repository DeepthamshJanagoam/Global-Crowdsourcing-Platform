# AI Service

FastAPI service that owns model inference.

The text-to-image create endpoint can run SDXL through Diffusers when optional GPU dependencies are installed. If Diffusers is not enabled or fails to load, the service returns a deterministic textile fallback preview so the product flow still works.

## Run

```bash
cd ai-service
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

## Enable real Create images

Install the optional GPU dependencies listed in `requirements.txt`, then start the service with:

```bash
MODEL_MODE=diffusers uvicorn app.main:app --reload --port 8001
```

The default model is `stabilityai/stable-diffusion-xl-base-1.0`. Override it with `BASE_MODEL` if you have a textile LoRA/SDXL checkpoint available.

## Planned model flow

1. Text-to-image: SDXL, with optional Indian textile LoRA/checkpoint through `BASE_MODEL`.
2. Image-to-image: SDXL img2img with low/medium strength.
3. Structure preservation: ControlNet Canny or Lineart.
4. Background/local edits: inpainting with mask.
5. Upscaling: Real-ESRGAN x2/x4 first, SD x4 Upscaler later for comparison.
