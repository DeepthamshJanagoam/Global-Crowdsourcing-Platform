from uuid import uuid4

import httpx
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .auth import router as auth_router
from .color_editor import batch_edit_dataset, edit_motif_color
from .database import create_dev_tables
from .models import BatchColorEditRequest, ColorEditRequest, GenerationRequest, GenerationResponse, UploadResponse
from .storage import ensure_storage_dirs, find_stored_image, public_storage_url, save_upload

app = FastAPI(title=settings.project_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ensure_storage_dirs()
create_dev_tables()
app.mount("/storage", StaticFiles(directory=settings.storage_root), name="storage")
app.include_router(auth_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "backend"}


@app.post("/api/designs/upload", response_model=UploadResponse)
async def upload_design(file: UploadFile = File(...)) -> UploadResponse:
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image uploads are supported.")
    if Path(file.filename or "").suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise HTTPException(status_code=400, detail="Supported image formats are JPG, JPEG, PNG, and WEBP.")

    design_id, filename = await save_upload(file)
    return UploadResponse(
        design_id=design_id,
        filename=filename,
        image_url=public_storage_url("uploads", filename),
    )


@app.post("/api/edit-color", response_model=GenerationResponse)
def edit_color(payload: ColorEditRequest) -> GenerationResponse:
    image_path = find_stored_image("uploads", payload.design_id)
    if not image_path:
        raise HTTPException(status_code=404, detail="Uploaded image was not found.")

    try:
        output_path = edit_motif_color(image_path, payload.targetColor, settings.storage_root / "generated")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return GenerationResponse(
        job_id=uuid4().hex,
        status="completed",
        image_url=public_storage_url("generated", output_path.name),
        message="Motif color updated while preserving background, layout, and texture.",
    )


@app.post("/api/batch-edit-color")
def batch_edit_color(payload: BatchColorEditRequest) -> dict[str, object]:
    workspace_root = Path(__file__).resolve().parents[2]
    dataset_path = _resolve_workspace_path(payload.datasetPath, workspace_root)
    if not dataset_path.exists() or not dataset_path.is_dir():
        raise HTTPException(status_code=404, detail="Dataset folder was not found.")

    output_path = (
        _resolve_workspace_path(payload.outputPath, workspace_root)
        if payload.outputPath
        else settings.storage_root / "batch_recolored"
    )
    results = batch_edit_dataset(dataset_path, payload.targetColor, output_path)
    return {
        "status": "completed",
        "count": len(results),
        "outputPath": str(output_path),
        "files": [str(path) for path in results[:50]],
    }


@app.post("/api/generate/text-to-image", response_model=GenerationResponse)
async def text_to_image(payload: GenerationRequest) -> GenerationResponse:
    payload.mode = payload.mode or "create"
    payload.design_id = None
    return await _forward_generation("/generate/text-to-image", payload)


@app.post("/api/generate/image-to-image", response_model=GenerationResponse)
async def image_to_image(payload: GenerationRequest) -> GenerationResponse:
    if not payload.design_id:
        raise HTTPException(status_code=400, detail="design_id is required for image-to-image editing.")
    return await _forward_generation("/generate/image-to-image", payload)


@app.post("/api/generate/upscale", response_model=GenerationResponse)
async def upscale(payload: GenerationRequest) -> GenerationResponse:
    if not payload.design_id:
        raise HTTPException(status_code=400, detail="design_id is required for upscaling.")
    return await _forward_generation("/generate/upscale", payload)


async def _forward_generation(path: str, payload: GenerationRequest) -> GenerationResponse:
    job_id = uuid4().hex
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(f"{settings.ai_service_url}{path}", json=payload.model_dump())
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"AI service unavailable: {exc}") from exc

    data = response.json()
    return GenerationResponse(job_id=job_id, status=data.get("status", "completed"), image_url=data.get("image_url"), message=data.get("message", "Done."))


def _resolve_workspace_path(path_value: str | None, workspace_root: Path) -> Path:
    if not path_value:
        raise HTTPException(status_code=400, detail="Path is required.")
    candidate = Path(path_value)
    if not candidate.is_absolute():
        candidate = workspace_root / candidate
    resolved = candidate.resolve()
    if not str(resolved).lower().startswith(str(workspace_root.resolve()).lower()):
        raise HTTPException(status_code=400, detail="Path must stay inside the project workspace.")
    return resolved
