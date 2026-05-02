# Non-Generative Color Editing

The Edit action now uses a deterministic color segmentation pipeline before any AI fallback.

## Frontend Flow

1. User uploads `png`, `jpg`, `jpeg`, or `webp`.
2. User types a prompt such as `change motif color to red without changing background`.
3. Frontend extracts `red` as `#FF0000`.
4. Frontend calls `POST /api/edit-color`.
5. Backend recolors foreground motif pixels only and returns one final image.

## API

```http
POST /api/edit-color
```

```json
{
  "design_id": "uploaded_image_id",
  "targetColor": "#FF0000",
  "preserveBackground": true
}
```

Batch endpoint:

```http
POST /api/batch-edit-color
```

```json
{
  "datasetPath": "data/raw/textiles",
  "targetColor": "#FF0000",
  "outputPath": "storage/batch_recolored"
}
```

## Batch Script

```bash
python scripts/batch_edit_color.py data/raw/textiles "#FF0000" --output storage/batch_recolored
```

## File Structure

```text
backend/app/color_editor.py      Segmentation and recoloring functions
backend/app/main.py              /api/edit-color and /api/batch-edit-color
scripts/batch_edit_color.py      CLI batch recoloring helper
storage/generated/               Single-image outputs
storage/batch_recolored/         Batch outputs
```
