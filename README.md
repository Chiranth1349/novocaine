# Novocaine v3.2

Novocaine is a UAV detection, tracking and depth-estimation platform combining computer vision with an intended LiDAR-assisted hardware architecture. The current v3.2 software runs a trained YOLO detector on the local camera, annotates the live stream, tracks detection metadata, and estimates relative inverse depth with MiDaS Small.

![Novocaine dashboard](assets/images/demo.png)

## Current capabilities

- Live camera inference with the trained YOLO UAV model
- Annotated MJPEG video with genuine bounding boxes, class labels and confidence
- Source-frame pixel coordinates for bounding-box centres and corners
- Tracking IDs when supplied by the detection pipeline
- MiDaS relative inverse depth with reliability measurements
- Persistent detection history and CSV export
- System telemetry, analytics, clustering and saved experiment results
- Mission Overview, Live Feed, Tracked Data and History views
- One-command frontend and backend development startup

LiDAR remains part of the Novocaine system design, alongside the camera, ESP32 and servo-tracking hardware. It is **not connected to the current v3.2 application data path**, so the dashboard must not present MiDaS output as LiDAR distance. MiDaS Small does **not** provide calibrated physical distance; Novocaine reports its current output as **relative inverse depth (unitless)**. Physical Z/metres remain unavailable until the LiDAR or another calibrated metric-depth source is integrated into the active pipeline.

## Architecture

```text
Camera
  -> OpenCV frame capture
  -> YOLO UAV detection and annotation
  -> MiDaS relative inverse-depth estimation
  -> Flask REST, Socket.IO and MJPEG endpoints
  -> React/Vite operations dashboard

Planned hardware path:
LiDAR + ESP32 + servo tracker
  -> calibrated range and physical tracking integration
  -> not active in the v3.2 software pipeline
```

![System architecture](assets/images/architecture.png)

## Project structure

```text
Novocaine/
├── Backend/
│   ├── app.py                       # Camera, YOLO, MiDaS and Flask APIs
│   ├── depth_estimation.py          # MiDaS integration
│   ├── detection_store.py           # Persistent detection records
│   ├── analytics_service.py         # Statistical and ML analytics
│   ├── dev_server.py                # Development backend entry point
│   ├── requirements.txt
│   ├── tests/
│   └── experimental_training/
│       ├── train_3x.py
│       └── dataset/                 # Config/docs tracked; bulk data local
├── Frontend/nova-ui/                # React 19 and Vite dashboard
├── assets/images/                   # Documentation images
├── MODEL_SETUP.md                   # Production-weight requirements
├── package.json                     # Combined development launcher
└── README.md
```

## Prerequisites

- Windows development environment
- Python 3.11-compatible environment
- Node.js and npm
- A camera available to OpenCV as device `0`
- The trained production model described below

GPU acceleration is optional. Installed PyTorch and device support determine whether inference uses the GPU or CPU.

## Production model requirement

The backend expects the trained UAV detector at exactly:

```text
Backend/experimental_training/runs/detect/runs/drone_nano-2/weights/best.pt
```

Model weights are deliberately excluded from ordinary Git commits. This repository currently has no verified external download location for that file. A fresh checkout must receive a trusted local copy at the path above or use a newly trained and validated replacement.

See [MODEL_SETUP.md](MODEL_SETUP.md) before attempting to run inference on a fresh checkout.

## Installation

From the project root in PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r Backend\requirements.txt
npm install
npm --prefix Frontend\nova-ui install
```

Copy the production model into its required location if it is not already present.

The frontend defaults to `http://localhost:5000`. To use another backend URL, create `Frontend/nova-ui/.env` based on `.env.example`:

```env
VITE_API_URL=http://localhost:5000
```

Do not commit real secrets or local `.env` files.

## Development startup

Run this single command from the repository root:

```powershell
npm run dev
```

This starts:

- React/Vite frontend at `http://localhost:5173`
- Flask backend at `http://127.0.0.1:5000`

Frontend and backend logs are labelled in the same terminal. If either process exits, the other is stopped. Press `Ctrl+C` to stop both.

## Detection coordinate contract

`GET /api/detection` returns live detections with:

- `center_x_px`, `center_y_px`
- `bbox_x1_px`, `bbox_y1_px`, `bbox_x2_px`, `bbox_y2_px`
- `frame_width_px`, `frame_height_px`
- `coordinate_units: "pixels"`
- `coordinate_origin: "top-left"`
- confidence, tracking ID and relative inverse depth

Coordinates refer to the original camera frame. The dashboard uses `object-fit: contain`; the annotated frame and its baked-in YOLO boxes therefore scale and letterbox together without changing the source-coordinate values.

## API and stream endpoints

| Endpoint | Purpose |
|---|---|
| `/video_feed` | YOLO-annotated MJPEG stream |
| `/raw_video_feed` | Raw camera MJPEG stream |
| `/depth_feed` | MiDaS relative-depth visualization |
| `/api/detection` | Current detection state and coordinates |
| `/api/telemetry` | FPS and system telemetry |
| `/api/history` | Persisted detection history |
| `/api/tracked-data` | In-memory tracked detection records |
| `/api/analytics/summary` | Dataset statistics and trends |

## Validation

Frontend checks:

```powershell
npm --prefix Frontend\nova-ui run lint
npm --prefix Frontend\nova-ui run build
```

Focused backend tests:

```powershell
cd Backend
..\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Some legacy experimental scripts under `Backend/tests` execute model downloads at import time and are not part of the maintained focused test suite.

## Training data and generated artifacts

The local Roboflow dataset contains one class, `drone`, in YOLOv8 format. Git tracks:

- `Backend/experimental_training/train_3x.py`
- `Backend/experimental_training/dataset/data.yaml`
- Dataset provenance and licensing documentation

Bulk images, labels, caches, generated runs and `.pt` weights remain local and are ignored by ordinary Git commits. They must not be deleted merely because they are ignored.

## Technology stack

- React 19, TypeScript, Vite and Socket.IO Client
- Flask, Flask-SocketIO and Flask-CORS
- OpenCV and Ultralytics YOLO
- PyTorch and MiDaS Small
- NumPy, pandas, SciPy and scikit-learn
- Novocaine hardware architecture: LiDAR sensor, ESP32, camera and servo tracker
