from pydantic import BaseModel, Field


class GenerationRequest(BaseModel):
    mode: str | None = None
    prompt: str = ""
    negative_prompt: str = ""
    design_id: str | None = None
    mask_data_url: str | None = None
    selected_region: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    style_mode: str | None = None
    density_level: int | None = Field(None, ge=0, le=100)
    strength: float = Field(0.65, ge=0.0, le=1.0)
    guidance_scale: float = Field(7.5, ge=1.0, le=20.0)
    image_guidance_scale: float = Field(2.0, ge=1.0, le=5.0)


class GenerationResponse(BaseModel):
    job_id: str
    status: str
    image_url: str | None = None
    message: str


class UploadResponse(BaseModel):
    design_id: str
    filename: str
    image_url: str


class ColorEditRequest(BaseModel):
    design_id: str
    targetColor: str
    preserveBackground: bool = True


class BatchColorEditRequest(BaseModel):
    datasetPath: str
    targetColor: str
    outputPath: str | None = None
    preserveBackground: bool = True
