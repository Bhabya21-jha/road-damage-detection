from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent

if __name__ == "__main__":
    model = YOLO(str(BASE_DIR / "runs" / "pothole" / "weights" / "best.pt"))

    # Evaluate the trained model on the test set
    model.val(
        data=str(BASE_DIR.parent / "dataset" / "data.yaml"),
        split="test",
        device=0,
        workers=2,
        project=str(BASE_DIR / "runs"),
        name="test",
        exist_ok=True,
    )