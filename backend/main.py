import base64
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageOps

app = FastAPI()

# Allow the React app to access this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://frontend-alpha-seven-90.vercel.app"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the ONNX model once at startup
MODEL_PATH = Path(__file__).resolve().parent / "runs" / "pothole" / "weights" / "best.onnx"
session = ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])
INPUT_NAME = session.get_inputs()[0].name
SIZE = 640

# Box colors in BGR format
COLORS = {"Low": (0, 200, 0), "Medium": (0, 200, 255), "High": (0, 0, 255)}

def get_severity(area_percent):
    # Estimated from box size; these limits are chosen for this project
    if area_percent < 2:
        return "Low"
    if area_percent <= 10:
        return "Medium"
    return "High"

def find_potholes(image, conf=0.25, iou=0.7):
    # Resize while keeping the aspect ratio, then pad to a square
    height, width = image.shape[:2]
    scale = min(SIZE / width, SIZE / height)
    new_w, new_h = round(width * scale), round(height * scale)
    left, top = (SIZE - new_w) // 2, (SIZE - new_h) // 2
    canvas = np.full((SIZE, SIZE, 3), 114, dtype=np.uint8)
    canvas[top:top + new_h, left:left + new_w] = cv2.resize(image, (new_w, new_h))

    blob = canvas[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255.0
    predictions = session.run(None, {INPUT_NAME: blob})[0][0].T

    # Keep confident predictions and map them back to the original image
    predictions = predictions[predictions[:, 4] >= conf]
    boxes, scores = [], []
    for cx, cy, w, h, score in predictions:
        x1 = max((cx - w / 2 - left) / scale, 0)
        y1 = max((cy - h / 2 - top) / scale, 0)
        x2 = min((cx + w / 2 - left) / scale, width)
        y2 = min((cy + h / 2 - top) / scale, height)
        boxes.append([float(x1), float(y1), float(x2 - x1), float(y2 - y1)])
        scores.append(float(score))

    # Remove overlapping duplicate boxes
    keep = cv2.dnn.NMSBoxes(boxes, scores, conf, iou)
    return [(boxes[i], scores[i]) for i in np.array(keep).flatten()]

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

    original = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    output = original.copy()
    img_h, img_w = original.shape[:2]
    potholes = []

    for number, ((x, y, w, h), score) in enumerate(find_potholes(original), start=1):
        area_percent = (w * h) / (img_w * img_h) * 100
        severity = get_severity(area_percent)
        color = COLORS[severity]
        x1, y1, x2, y2 = int(x), int(y), int(x + w), int(y + h)

        cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
        cv2.putText(output, f"{number}. {severity}", (x1, max(y1 - 8, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        potholes.append({
            "id": number,
            "severity": severity,
            "confidence": round(score, 2),
            "area_percent": round(area_percent, 1),
        })

    _, buffer = cv2.imencode(".jpg", output)
    encoded = base64.b64encode(buffer).decode("utf-8")

    return {
        "count": len(potholes),
        "potholes": potholes,
        "image": f"data:image/jpeg;base64,{encoded}",
    }