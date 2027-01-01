
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"

# Load trained models
food_model = YOLO(str(MODEL_DIR / "food_freshness_corrected.pt"))
clothing_model = YOLO(str(MODEL_DIR / "clothing_defect_best.pt"))

ROTTEN_CLASSES = {
    "rotten apple", "rotten banana", "rotten bellpepper",
    "rotten carrot", "rotten cucumber", "rotten mango",
    "rotten orange", "rotten potato"
}

CLOTHING_DEFECTS = {
    "Broken_button", "Button_hike", "Color_defect",
    "Foreign_yarn", "Hole", "Sewing_error"
}


def verify_resource(image_path: str, category: str):
    """
    AI screening for food or clothing donations.
    Returns preliminary findings for admin review.
    """

    category = category.lower().strip()

    if not Path(image_path).is_file():
        raise FileNotFoundError(f"Image not found: {image_path}")

    if category in {"food", "fruits", "vegetables"}:
        model = food_model
        target_classes = ROTTEN_CLASSES
        resource_type = "food"

    elif category in {"clothing", "clothes"}:
        model = clothing_model
        target_classes = CLOTHING_DEFECTS
        resource_type = "clothing"

    else:
        raise ValueError("Category must be food or clothing.")

    results = model.predict(
        source=image_path,
        imgsz=640,
        conf=0.25,
        verbose=False
    )

    detections = []

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            class_name = model.names[class_id]
            confidence = float(box.conf[0])

            if class_name in target_classes:
                detections.append({
                    "defect": class_name,
                    "confidence": round(confidence, 4),
                    "box": [
                        round(float(x), 2)
                        for x in box.xyxy[0].tolist()
                    ]
                })

    if detections:
        status = "Needs manual review"
    else:
        status = "Approved for review"

    return {
        "resource_type": resource_type,
        "ai_status": status,
        "detections": detections,
        "admin_decision_required": True
    }
