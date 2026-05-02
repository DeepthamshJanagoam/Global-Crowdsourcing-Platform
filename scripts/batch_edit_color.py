from __future__ import annotations

import argparse
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE_ROOT / "backend"))

from app.color_editor import batch_edit_dataset  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch recolor textile motif foregrounds while preserving backgrounds.")
    parser.add_argument("dataset_path", help="Dataset folder path, relative to workspace or absolute.")
    parser.add_argument("target_color", help="Target color as hex, for example #FF0000.")
    parser.add_argument("--output", default="storage/batch_recolored", help="Output folder path.")
    args = parser.parse_args()

    dataset_path = resolve_path(args.dataset_path)
    output_path = resolve_path(args.output)
    results = batch_edit_dataset(dataset_path, args.target_color, output_path)
    print(f"Recolored {len(results)} images")
    print(f"Output: {output_path}")


def resolve_path(path_value: str) -> Path:
    path = Path(path_value)
    if not path.is_absolute():
        path = WORKSPACE_ROOT / path
    return path.resolve()


if __name__ == "__main__":
    main()
