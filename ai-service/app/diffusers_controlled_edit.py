from __future__ import annotations

from pathlib import Path

from PIL import Image

from .schemas import GenerationRequest


STRUCTURE_PROMPT = (
    "Edit only the textile motifs requested by the user. Change only the specified motif color. "
    "Preserve the background color exactly. Preserve original layout, motif shape, repeat structure, "
    "spacing, and textile print texture. Do not change anything else."
)

DEFAULT_NEGATIVE_PROMPT = (
    "background color change, layout change, new pattern, distorted motifs, blur, artifacts, "
    "extra panels, text, watermark, before-after comparison"
)


def build_controlled_edit_prompt(payload: GenerationRequest) -> tuple[str, str]:
    color_part = ""
    if payload.primary_color:
        color_part = f"Change selected motifs to {payload.primary_color}, preserve shading and texture."
    if payload.secondary_color:
        color_part += f" Use {payload.secondary_color} as a secondary accent color."

    density_part = ""
    if payload.density_level is not None:
        if payload.density_level < 40:
            density_part = "reduce motif frequency, increase spacing"
        elif payload.density_level > 60:
            density_part = "increase motif repetition, tighter spacing"
        else:
            density_part = "preserve current motif spacing and density"

    style_part = ""
    if payload.style_mode:
        style_part = f"Convert the selected region into {payload.style_mode} while preserving pattern layout."

    prompt = " ".join(
        part
        for part in [payload.prompt, color_part, density_part, style_part, STRUCTURE_PROMPT]
        if part
    )
    negative_prompt = payload.negative_prompt or DEFAULT_NEGATIVE_PROMPT
    return prompt, negative_prompt


def run_diffusers_controlled_edit(
    image_path: Path,
    payload: GenerationRequest,
    mask_path: Path | None = None,
) -> Image.Image:
    """GPU implementation scaffold.

    Install torch, diffusers, transformers, accelerate, safetensors, and controlnet
    dependencies before calling this function. If `mask_path` exists, use SDXL
    inpainting. Without a mask, use SDXL img2img or InstructPix2Pix.
    """

    import torch
    from diffusers import AutoPipelineForImage2Image, AutoPipelineForInpainting

    prompt, negative_prompt = build_controlled_edit_prompt(payload)
    init_image = Image.open(image_path).convert("RGB")

    if mask_path:
        mask_image = Image.open(mask_path).convert("L")
        pipe = AutoPipelineForInpainting.from_pretrained(
            "diffusers/stable-diffusion-xl-1.0-inpainting-0.1",
            torch_dtype=torch.float16,
            variant="fp16",
        ).to("cuda")
        result = pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=init_image,
            mask_image=mask_image,
            guidance_scale=payload.guidance_scale,
            strength=payload.strength,
        ).images[0]
        return result

    pipe = AutoPipelineForImage2Image.from_pretrained(
        "stabilityai/stable-diffusion-xl-base-1.0",
        torch_dtype=torch.float16,
        variant="fp16",
    ).to("cuda")
    return pipe(
        prompt=prompt,
        negative_prompt=negative_prompt,
        image=init_image,
        guidance_scale=payload.guidance_scale,
        strength=payload.strength,
    ).images[0]
