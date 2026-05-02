import base64
from io import BytesIO
from pathlib import Path
from textwrap import wrap
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .config import settings
from .diffusers_controlled_edit import run_diffusers_controlled_edit
from .schemas import GenerationRequest

_TEXT_TO_IMAGE_PIPELINE = None


def text_to_image_placeholder(prompt: str) -> str:
    image = _draw_prompt_aware_textile(prompt)
    return _save_generated(image)


def text_to_image_diffusers(payload: GenerationRequest) -> str:
    """Generate a new textile design from text using SDXL.

    This requires the optional GPU dependencies listed in requirements.txt and
    model access for settings.base_model. The loaded pipeline is cached so
    repeated generations do not reload the model.
    """

    pipe = _get_text_to_image_pipeline()
    prompt = _build_textile_generation_prompt(payload.prompt)
    negative_prompt = payload.negative_prompt or (
        "blurry, distorted, broken repeat, watermark, text, logo, uneven layout, "
        "low quality, artifacts, messy background, cropped border, random objects"
    )
    image = pipe(
        prompt=prompt,
        negative_prompt=negative_prompt,
        width=1024,
        height=1024,
        num_inference_steps=32,
        guidance_scale=payload.guidance_scale,
    ).images[0]
    return _save_generated(image.convert("RGB"))


def _get_text_to_image_pipeline():
    global _TEXT_TO_IMAGE_PIPELINE
    if _TEXT_TO_IMAGE_PIPELINE is not None:
        return _TEXT_TO_IMAGE_PIPELINE

    import torch
    from diffusers import AutoPipelineForText2Image

    use_cuda = torch.cuda.is_available()
    dtype = torch.float16 if use_cuda else torch.float32
    pipe = AutoPipelineForText2Image.from_pretrained(
        settings.base_model,
        torch_dtype=dtype,
        variant="fp16" if use_cuda else None,
    )
    pipe = pipe.to("cuda" if use_cuda else "cpu")
    if use_cuda:
        pipe.enable_model_cpu_offload()
    _TEXT_TO_IMAGE_PIPELINE = pipe
    return pipe


def _build_textile_generation_prompt(prompt: str) -> str:
    prompt = prompt.strip()
    textile_context = (
        "professional Indian textile print design, seamless repeating pattern, crisp motif edges, "
        "balanced negative space, artisan print texture, fashion fabric artwork, no text"
    )
    border_context = (
        "If the request mentions saree, sari, border, pallu, dupatta, trim, or edging, compose it as "
        "an elegant long horizontal saree border with repeated motifs, ornamental guard lines, and "
        "a tileable side-to-side repeat."
    )
    if not prompt:
        return f"Generate an elegant Indian textile pattern. {textile_context}. {border_context}"
    return f"Create exactly what this user request describes: {prompt}. Do not add unrelated objects, text, logos, people, or scenes. {textile_context}. {border_context}"


def _draw_prompt_aware_textile(prompt: str) -> Image.Image:
    prompt_lower = prompt.lower()
    is_border = any(word in prompt_lower for word in ["saree", "sari", "border", "pallu", "dupatta", "trim", "edging"])
    is_bridal = "bridal" in prompt_lower
    is_minimal = "minimal" in prompt_lower
    is_floral = any(word in prompt_lower for word in ["floral", "flower", "vines", "paisley", "elegant"])

    background = "#f7f1e6"
    image = Image.new("RGB", (1024, 1024), background)
    draw = ImageDraw.Draw(image)

    palette = ["#8b1e3f", "#315f46", "#d8a31a", "#12394a"] if not is_bridal else ["#8b1e3f", "#b8860b", "#5b2333", "#315f46"]
    if is_minimal:
        palette = ["#222222", "#777064", "#c5b8a1", "#f7f1e6"]

    if is_border:
        draw.rectangle((0, 310, 1024, 714), fill="#fff8ea")
        for y, color, width in [(330, palette[0], 8), (365, palette[2], 4), (660, palette[2], 4), (694, palette[0], 8)]:
            draw.line((32, y, 992, y), fill=color, width=width)

        spacing = 128 if not is_minimal else 160
        for x in range(64, 1024, spacing):
            _draw_paisley(draw, x, 512, palette[(x // spacing) % 3], scale=1.0 if not is_minimal else 0.75)
            if is_floral:
                _draw_flower(draw, x + spacing // 2, 512, palette[1], palette[2], scale=0.75)

        for x in range(40, 1024, 80):
            draw.ellipse((x - 10, 382, x + 10, 402), outline=palette[2], width=3)
            draw.ellipse((x - 10, 622, x + 10, 642), outline=palette[2], width=3)
    else:
        tile = 170 if not is_minimal else 220
        for y in range(80, 1024, tile):
            for x in range(80, 1024, tile):
                color = palette[((x // tile) + (y // tile)) % len(palette)]
                if is_floral:
                    _draw_flower(draw, x, y, color, palette[2], scale=0.9)
                else:
                    _draw_paisley(draw, x, y, color, scale=0.75)
        for x in range(32, 1024, tile):
            draw.line((x, 32, x, 992), fill="#eadfc8", width=2)
            draw.line((32, x, 992, x), fill="#eadfc8", width=2)

    _draw_label(draw, "Textile fallback preview", prompt)
    return image


def image_to_image_placeholder(payload: GenerationRequest) -> str:
    prompt = payload.prompt
    design_id = payload.design_id
    source = _find_upload(design_id)
    if source and source.exists():
        image = Image.open(source).convert("RGB")
        image = ImageOps.contain(image, (1024, 1024), method=Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (1024, 1024), "#ffffff")
        canvas.paste(image, ((1024 - image.width) // 2, (1024 - image.height) // 2))
        image = ImageOps.autocontrast(canvas)
    else:
        image = Image.new("RGB", (1024, 1024), "#ffffff")

    target_color = _extract_requested_color(prompt) or payload.primary_color
    if target_color:
        image = _recolor_dark_motifs(image, target_color)
    else:
        overlay = Image.new("RGBA", image.size, _hex_to_rgba("#ffda45", 28))
        image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")

    mask = _decode_mask(payload.mask_data_url)
    if mask:
        mask = ImageOps.contain(mask.convert("L"), image.size, method=Image.Resampling.NEAREST)
        mask_canvas = Image.new("L", image.size, 0)
        mask_canvas.paste(mask, ((image.width - mask.width) // 2, (image.height - mask.height) // 2))
        highlight = Image.new("RGBA", image.size, _hex_to_rgba(payload.secondary_color or "#0f4c5c", 95))
        image = Image.composite(Image.alpha_composite(image.convert("RGBA"), highlight).convert("RGB"), image, mask_canvas)

    return _save_generated(image)


def image_to_image_diffusers(payload: GenerationRequest) -> str:
    source = _find_upload(payload.design_id)
    if not source or not source.exists():
        raise FileNotFoundError("Uploaded source image was not found.")

    mask_path = None
    mask = _decode_mask(payload.mask_data_url)
    if mask:
        mask_path = settings.storage_root / "generated" / f"{uuid4().hex}_mask.png"
        mask_path.parent.mkdir(parents=True, exist_ok=True)
        mask.save(mask_path)

    image = run_diffusers_controlled_edit(source, payload, mask_path=mask_path)
    return _save_generated(image)


def upscale_placeholder(prompt: str, design_id: str | None) -> str:
    source = _find_upload(design_id) or _find_generated(design_id)
    if source and source.exists():
        image = Image.open(source).convert("RGB")
    else:
        image = Image.new("RGB", (512, 512), "#f7f1e6")

    image = image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS)
    return _save_upscaled(image)


def _find_upload(design_id: str | None) -> Path | None:
    if not design_id:
        return None
    for path in (settings.storage_root / "uploads").glob(f"{design_id}.*"):
        return path
    return None


def _find_generated(design_id: str | None) -> Path | None:
    if not design_id:
        return None
    for path in (settings.storage_root / "generated").glob(f"{design_id}.*"):
        return path
    return None


def _save_generated(image: Image.Image) -> str:
    return _save_image(image, "generated")


def _save_upscaled(image: Image.Image) -> str:
    return _save_image(image, "upscaled")


def _save_image(image: Image.Image, kind: str) -> str:
    target_dir = settings.storage_root / kind
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}.png"
    image.save(target_dir / filename)
    return f"/storage/{kind}/{filename}"


def _decode_mask(mask_data_url: str | None) -> Image.Image | None:
    if not mask_data_url:
        return None
    try:
        encoded = mask_data_url.split(",", 1)[1] if "," in mask_data_url else mask_data_url
        return Image.open(BytesIO(base64.b64decode(encoded))).convert("L")
    except Exception:
        return None


def _hex_to_rgba(hex_color: str, alpha: int) -> tuple[int, int, int, int]:
    value = hex_color.lstrip("#")
    if len(value) != 6:
        return (255, 218, 69, alpha)
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), alpha)


def _extract_requested_color(prompt: str) -> str | None:
    prompt_lower = prompt.lower()
    color_map = {
        "red": "#c62828",
        "maroon": "#8b1e3f",
        "yellow": "#f3c623",
        "gold": "#d8a31a",
        "blue": "#1f4f99",
        "indigo": "#243b73",
        "green": "#1f7a5c",
        "black": "#111111",
        "white": "#ffffff",
        "orange": "#d96b2b",
        "pink": "#d85b8c",
        "purple": "#6f3fa0",
    }
    for name, hex_color in color_map.items():
        if name in prompt_lower:
            return hex_color
    return None


def _recolor_dark_motifs(image: Image.Image, hex_color: str) -> Image.Image:
    """Recolor dark motif pixels while preserving light backgrounds.

    This deterministic fallback is useful for textile recolor demos where motifs
    are black/dark on a pale background. It avoids the placeholder diffusion
    effect changing the background when the prompt asks for motif-only color.
    """

    target_r, target_g, target_b, _ = _hex_to_rgba(hex_color, 255)
    source = image.convert("RGB")
    pixels = source.load()
    width, height = source.size

    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            luminance = (0.299 * r) + (0.587 * g) + (0.114 * b)
            channel_spread = max(r, g, b) - min(r, g, b)

            # Motifs in the dataset are often near-black or dark neutral ink.
            # Keep pale/yellow/white backgrounds untouched.
            if luminance < 115 and channel_spread < 55:
                shade = max(0.35, min(1.0, luminance / 115))
                pixels[x, y] = (
                    int(target_r * shade),
                    int(target_g * shade),
                    int(target_b * shade),
                )

    return source


def _draw_paisley(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: str, scale: float = 1.0) -> None:
    w = int(72 * scale)
    h = int(112 * scale)
    draw.ellipse((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), outline=color, width=max(3, int(5 * scale)))
    draw.arc((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), 280, 80, fill=color, width=max(3, int(5 * scale)))
    draw.ellipse((cx - int(16 * scale), cy - int(8 * scale), cx + int(16 * scale), cy + int(24 * scale)), outline=color, width=max(2, int(3 * scale)))
    draw.line((cx, cy - h // 2, cx + int(28 * scale), cy - h // 2 - int(34 * scale)), fill=color, width=max(2, int(4 * scale)))
    draw.ellipse((cx + int(18 * scale), cy - h // 2 - int(48 * scale), cx + int(52 * scale), cy - h // 2 - int(14 * scale)), outline=color, width=max(2, int(4 * scale)))


def _draw_flower(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    petal_color: str,
    accent_color: str,
    scale: float = 1.0,
) -> None:
    petal = int(24 * scale)
    offset = int(30 * scale)
    for dx, dy in [(0, -offset), (offset, 0), (0, offset), (-offset, 0)]:
        draw.ellipse((cx + dx - petal, cy + dy - petal, cx + dx + petal, cy + dy + petal), outline=petal_color, width=max(2, int(4 * scale)))
    draw.ellipse((cx - int(14 * scale), cy - int(14 * scale), cx + int(14 * scale), cy + int(14 * scale)), fill=accent_color)
    draw.arc((cx - int(70 * scale), cy - int(24 * scale), cx + int(70 * scale), cy + int(54 * scale)), 200, 340, fill=petal_color, width=max(2, int(3 * scale)))


def _draw_label(draw: ImageDraw.ImageDraw, title: str, prompt: str) -> None:
    font = ImageFont.load_default()
    draw.rectangle((32, 32, 992, 168), fill=(255, 255, 255))
    draw.text((52, 52), title, fill="#111111", font=font)
    for index, line in enumerate(wrap(prompt, 92)[:4]):
        draw.text((52, 82 + index * 20), line, fill="#333333", font=font)
