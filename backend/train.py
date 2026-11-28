from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR.parent / "dataset" / "data.yaml"

# This guard is required for training on Windows
if __name__ == "__main__":
    model = YOLO("yolov8n.pt")  # pretrained nano model

    model.train(
        data=str(DATA_FILE),
        epochs=25,
        imgsz=640,
        batch=8,
        device=0,  # use the GPU
        workers=2,
        project=str(BASE_DIR / "runs"),
        name="pothole",
        exist_ok=True,
    )