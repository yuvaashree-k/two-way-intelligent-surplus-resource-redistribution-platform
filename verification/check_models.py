from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"

models = {
    "Food": MODEL_DIR / "food_freshness_corrected.pt",
    "Clothing": MODEL_DIR / "clothing_defect_best.pt"
}

for name, path in models.items():
    print(f"\nChecking {name} model...")

    if not path.exists():
        print("ERROR: Model file not found:", path)
        continue

    try:
        model = YOLO(str(path))
        print("Loaded successfully!")
        print("Classes:", model.names)
    except Exception as e:
        print("ERROR:", e)