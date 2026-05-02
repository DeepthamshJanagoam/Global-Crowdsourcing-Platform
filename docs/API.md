# API Design

## Backend

Base URL: `http://127.0.0.1:8000`

```text
GET  /api/health
POST /api/auth/signup
POST /api/auth/login
POST /api/designs/upload
POST /api/generate/text-to-image
POST /api/generate/image-to-image
POST /api/generate/upscale
```

## Upload

`POST /api/designs/upload`

Multipart field:

```text
file: image/png or image/jpeg
```

Response:

```json
{
  "design_id": "abc123",
  "filename": "abc123.png",
  "image_url": "/storage/uploads/abc123.png"
}
```

## Generation Request

```json
{
  "prompt": "Change flower motifs to yellow and background to white.",
  "design_id": "abc123",
  "strength": 0.65,
  "guidance_scale": 7.5
}
```

## Future API Additions

```text
POST /api/auth/signup
POST /api/auth/login
GET  /api/designs
GET  /api/designs/{id}
POST /api/designs/{id}/publish
POST /api/designs/{id}/remix
POST /api/designs/{id}/like
POST /api/designs/{id}/comments
```
