from pathlib import Path
from ultralytics import YOLO

# Paste your photo path between the quotes
IMAGE_PATH = r"C:\Users\HP\Downloads\road image.jpeg"

BASE_DIR = Path(__file__).resolve().parent
model = YOLO(str(BASE_DIR / "runs" / "pothole" / "weights" / "best.pt"))

for size in [640, 960]:
    for conf in [0.05, 0.25]:
        name = f"size{size}_conf{int(conf * 100)}"
        result = model.predict(IMAGE_PATH, imgsz=size, conf=conf, verbose=False)[0]

        output = BASE_DIR / f"{name}.jpg"
        result.save(filename=str(output))
        print(f"{name}: {len(result.boxes)} boxes")