import base64
from io import BytesIO
from pathlib import Path

import cv2
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageOps
from ultralytics import YOLO

app = FastAPI()

# Allow the React app to access this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the trained model once at startup
MODEL_PATH = Path(__file__).resolve().parent / "runs" / "pothole" / "weights" / "best.pt"
model = YOLO(str(MODEL_PATH))

# Box colors in BGR format
COLORS = {"Low": (0, 200, 0), "Medium": (0, 200, 255), "High": (0, 0, 255)}

def get_severity(area_percent):
    # Estimated from box size; these limits are chosen for this project
    if area_percent < 2:
        return "Low"
    if area_percent <= 10:
        return "Medium"
    return "High"

@app.get("/")
def home():
    return {"message": "Road Damage Detection API is running"}

@app.post("/detect")
def detect(file: UploadFile = File(...)):
    try:
        image = Image.open(BytesIO(file.file.read()))
        image = ImageOps.exif_transpose(image).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    result = model.predict(image, conf=0.25)[0]
    output = result.orig_img.copy()
    potholes = []

    for number, box in enumerate(result.boxes, start=1):
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        _, _, width, height = box.xywhn[0].tolist()
        area_percent = width * height * 100
        severity = get_severity(area_percent)
        color = COLORS[severity]

        cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
        cv2.putText(output, f"{number}. {severity}", (x1, max(y1 - 8, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        potholes.append({
            "id": number,
            "severity": severity,
            "confidence": round(float(box.conf[0]), 2),
            "area_percent": round(area_percent, 1),
        })

    _, buffer = cv2.imencode(".jpg", output)
    encoded = base64.b64encode(buffer).decode("utf-8")

    return {
        "count": len(potholes),
        "potholes": potholes,
        "image": f"data:image/jpeg;base64,{encoded}",
    }