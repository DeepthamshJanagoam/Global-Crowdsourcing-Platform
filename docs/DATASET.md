# Dataset Plan

## Existing Dataset

- `data/raw/textiles/` contains categorized textile images such as Bagh, Bandhani, Batik, Dabu, Ikat, Kalamkari, Kanchipuram motifs, Saanganeri, and shibori.
- `data/raw/mixed_datasets/` contains a mixed flat dataset of image files and `.xlsx` files.
- `data/raw/ajrakh_original/` and `data/raw/ajrakh_resized/` contain smaller Ajrakh-specific samples.

## Recommended Clean Structure

```text
data/
  raw/
    ajrakh/
    bandhani/
    batik/
    dabu/
    ikat/
    kalamkari/
    kanchipuram_annapakshi/
    kanchipuram_chakram/
    kanchipuram_iruthalaipakshi/
    kanchipuram_paisley/
    kanchipuram_peacock/
    kanchipuram_yanai/
    saanganeri/
    shibori/
  processed/
    512/
    1024/
  metadata/
    dataset.csv
    captions.jsonl
  train/
  validation/
  test/
```

## Metadata Schema

Use one row per image:

```csv
image_path,category,region,motif,dominant_colors,is_seamless,caption,source,license_notes
```

Example caption:

```text
ajrakh block print textile pattern, indigo and madder red geometric floral motifs, flat fabric print, seamless repeat
```

## Preprocessing Checklist

- Remove duplicates and very blurry images.
- Normalize category names.
- Resize/crop square copies to 512 and 1024.
- Keep originals unchanged in `data/raw`.
- Create captions for every training image.
- Split into train/validation/test.
- Add a 3x3 tile preview check for images marked `is_seamless=true`.
