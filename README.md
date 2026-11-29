# Road Damage Detection

**Live Demo:** https://frontend-alpha-seven-90.vercel.app
(The first request may take a minute because the free server sleeps when idle.)

A web app that detects potholes in road images and estimates their severity.

## Features
- Pothole detection using a custom-trained YOLOv8n model
- Estimated severity (High, Medium, Low) based on bounding box size
- Automatic detection on image upload
- Sound and voice alerts

## Tech Stack
React, FastAPI, Python, Ultralytics YOLOv8, PyTorch (training), ONNX Runtime (deployment), OpenCV, Vercel, Render

## Results (PyTorch model, test set: 92 images, 251 potholes)
| Precision | Recall | mAP@50 | mAP@50-95 |
|-----------|--------|--------|-----------|
| 93.7% | 80.1% | 87.3% | 47.8% |

## Run Locally
Backend:
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Frontend (new terminal):
```bash
cd frontend
npm install
npm run dev
```

## Limitations
- Large water-filled potholes may be split into multiple detections
- Severity is an estimate and does not measure depth or real size

## Future Scope
- Detect road cracks
- GPS-enabled cameras on public buses

## Dataset
[Pothole Detection](https://universe.roboflow.com/yogitas-workspace-p3oyi/pothole-detection-ehtnh/dataset/1)
by Yogitas Workspace, Roboflow Universe, CC BY 4.0.
The class name was changed to "pothole".