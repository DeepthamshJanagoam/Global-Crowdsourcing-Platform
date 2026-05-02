# Model Pipeline

## MVP Pipeline

```text
Upload image
  -> backend stores file
  -> AI service loads file
  -> image-to-image generation
  -> optional ControlNet structure guidance
  -> optional upscaling
  -> backend serves final image
```

## Recommended Models

- Text-to-image: SDXL base with Indian textile LoRA.
- Image-to-image: SDXL img2img or Stable Diffusion 1.5 img2img for lower VRAM.
- Structure preservation: ControlNet Canny or Lineart.
- Local background edits: inpainting.
- Upscaling: Real-ESRGAN x4 first; compare with Stable Diffusion x4 Upscaler later.

## Training Plan

1. Start with one textile family, such as Ajrakh or Kalamkari.
2. Create 30-100 clean square image crops.
3. Caption every image consistently.
4. Train LoRA instead of full fine-tuning.
5. Validate with fixed prompts after every checkpoint.
6. Repeat for each textile family.
7. Build a combined Indian textile LoRA after category-specific LoRAs work.

## Prompt Template

```text
{category} Indian textile pattern, {motifs}, {colors}, flat fabric print, seamless repeat, clean outlines, high detail
```

Negative prompt:

```text
blurry, distorted motifs, broken pattern, text, watermark, shadows, perspective, low quality
```

## Seamless Output Improvements

- Train on square repeating tiles.
- Generate square images.
- Use prompts containing `seamless`, `tileable`, and `repeating pattern`.
- Show generated images as a 3x3 repeat preview.
- Use offset-based seam checking and inpaint visible seams.
