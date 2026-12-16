# NOVOCAINE: Intelligent UAV Surveillance, Object Detection, Tracking and Predictive Analytics System

NOVOCAINE is an academic UAV surveillance platform that combines AI vision, spatial awareness, embedded hardware concepts and data analytics. Its original project vision joins a camera and YOLO detector with LiDAR distance sensing, an ESP32 controller and servo positioning for responsive aerial target observation. **Version 3.3 expands the local software platform** with persistent detections and analytical tools. The current application does not claim that the proposed hardware path is connected or that it performs autonomous flight.

![NOVOCAINE dashboard](assets/images/demo.png)

## Vision and objectives

The [original v3.2 project report](#references-and-acknowledgements) motivates low-latency UAV surveillance, object detection, target observation, depth estimation and edge processing. The broader goals are to:

- capture and analyze live camera frames for UAV detection;
- expose image-space target coordinates and support future target tracking;
- combine vision with calibrated distance sensing for spatial awareness;
- support embedded communication and servo-based sensor positioning;
- evaluate detection performance and explore predictive and statistical analytics; and
- provide a foundation for autonomous aerial monitoring and research.

These are **system objectives**, not a claim that every hardware or autonomy feature is active in the v3.3 software.

## Overall NOVOCAINE concept

| Component | Role in the original system concept | Current v3.3 application |
| --- | --- | --- |
| Camera | Observe the environment and supply video frames | OpenCV camera capture is implemented; availability depends on local hardware. |
| YOLO vision | Detect targets and extract image-space bounding boxes | The local trained drone detector runs on captured frames. |
| LiDAR | Measure physical range for calibrated depth and spatial awareness | Part of the project architecture; no active LiDAR data path is connected to v3.3. |
| Servo mechanism | Point a camera or ranging sensor toward a target | Not connected to the current command path. |
| ESP32 / embedded controller | Coordinate sensors, communication and actuation | No verified active ESP32 interface in the current app. |
| Edge processing | Reduce reliance on remote processing | Camera inference and storage run locally on the development computer; embedded deployment remains future work. |

The original report describes integrated LiDAR, ESP32 and servo operation. The repository's **current software implementation** must be evaluated separately: it uses MiDaS Small for unitless relative inverse depth and has no calibrated physical Z measurement or verified flight-control interface.

![NOVOCAINE system concept](assets/images/architecture.png)

## Current v3.3 software architecture

```mermaid
flowchart LR
    Camera["Local camera"] --> OpenCV["OpenCV frame capture"]
    OpenCV --> YOLO["Trained YOLO drone detector"]
    YOLO --> Boxes["Source-frame pixel boxes and annotated MJPEG"]
    OpenCV --> MiDaS["MiDaS Small relative inverse depth"]
    Boxes --> Flask["Flask REST, Socket.IO and MJPEG"]
    MiDaS --> Flask
    Flask --> CSV["Background CSV detection store"]
    CSV --> Analytics["pandas / NumPy / SciPy / scikit-learn"]
    Flask --> React["React + TypeScript dashboard"]
    Analytics --> Flask
```

The backend captures camera frames, performs YOLO inference, annotates the video, calculates pixel geometry and samples MiDaS relative inverse depth for detections. Accepted events are written to a local CSV. History and analytics read that same persistent dataset. The frontend consumes Flask APIs, Socket.IO events and MJPEG streams; no database, login or user-account service is required.

The intended hardware path is separate: **LiDAR + ESP32 + servo actuation** could add calibrated range and dynamic positioning after integration and validation. It does not currently supply data to the dashboard.

### Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8, React Router, Socket.IO Client |
| Backend | Python, Flask, Flask-SocketIO, Flask-CORS |
| Vision and depth | OpenCV, Ultralytics YOLO, PyTorch, MiDaS Small |
| Analytics | pandas, NumPy, SciPy, scikit-learn, joblib |
| Persistence | Local append-only detection CSV and saved ML experiment artifacts |

The exact frontend dependency versions are in [Frontend/nova-ui/package.json](Frontend/nova-ui/package.json); Python dependency constraints are in [Backend/requirements.txt](Backend/requirements.txt).

## Current features

| Area | Implemented behavior |
| --- | --- |
| Mission Overview | Live annotated observation, current detections, coordinates, depth metadata and node indicators. |
| Live Feed | NOVOCAINE annotated, raw camera, MiDaS relative-depth and efficiency views. |
| Detection | YOLO drone-class boxes with confidence and source-frame pixel coordinates. |
| Tracked Data | View persisted detection records and export the currently loaded, filtered rows as CSV. A tracking ID appears only if the inference result supplies one. |
| History | Timeline of persisted events, including canonical coordinates when present; legacy missing coordinates display “Unavailable.” |
| AI Analytics | Statistical Analysis, Machine Learning, Clustering and Advanced Analysis tabs backed by the detection CSV. |
| Optional assistant | Backend-configured question answering over the current analytics summary; unavailable when no provider is configured. |
| System Health | Runtime telemetry and actual service status. |
| Technical Console | Versions, dependencies, model, camera, MiDaS, storage, training assets and hardware integration status. |
| Flight Controls | Visible but disabled because no verified vehicle-control integration exists. |
| Configuration | Local appearance and preview preferences; controls that lack a backend configuration endpoint do not change inference. |

The purple N-and-orbit identity appears on Mission Overview and Live Feed. Other pages retain their original v3.3 styling.

### Detection coordinates and depth

For a detected bounding box `(x1, y1, x2, y2)`, the backend reports:

```text
center_x_px = (x1 + x2) / 2
center_y_px = (y1 + y2) / 2
```

`bbox_x1_px`, `bbox_y1_px`, `bbox_x2_px`, `bbox_y2_px`, the centre and source-frame dimensions refer to **pixels in the original camera frame**, with a top-left origin. They are neither GPS coordinates nor physical distances. The annotated MJPEG boxes are drawn into that same frame; `object-fit: contain` scales and letterboxes the full image together.

MiDaS Small returns **relative inverse depth (unitless)** and a reliability estimate for the detection region. It does not return metres or calibrated physical Z. The compatibility `z` field remains unavailable until a validated metric-depth source is integrated.

The present inference loop does not invoke a temporal tracker. A detection record is an observed event; a tracking-ID field alone does not prove a stable identity across frames.

## Data science modules

All calculations use persisted detection records; the UI does not require manual CSV uploads or fabricate records.

| Module | Methods and outputs |
| --- | --- |
| Statistical Analysis | Counts, class distribution, detection frequency, confidence and FPS trends, histograms, mean/median/extrema, sample variance and standard deviation, missing values, correlation and covariance where valid. |
| Machine Learning | Decision tree, random forest, KNN, Gaussian Naive Bayes, SVM, logistic regression, AdaBoost, bagging and gradient boosting classification; linear/multiple linear and corresponding tree, forest, KNN, SVR, AdaBoost, bagging and gradient boosting regression. |
| Evaluation | Train/test split with training-only preprocessing; accuracy, weighted precision/recall/F1, confusion matrix and valid binary ROC/ROC-AUC; MAE, MSE, RMSE and defined R² for regression. |
| Clustering and PCA | K-Means or hierarchical grouping of selected numeric measurements, cluster sizes and means, PC1/PC2 projection, explained variance, dendrogram and valid silhouette score. Clusters are not target identities or threat classes. |
| Advanced Analysis | Missing values, IQR and Z-score outliers, PCA, Shapiro-Wilk, Welch t-test, ANOVA and chi-square when their data requirements are met. Test results show sample sizes and assumptions. |

The local dataset and observed detection history contain **one genuine object class, drone**. Classification experiments therefore return a clear validation error until at least two real classes are available. Regression also requires sufficient observations and target variation. Successful experiments save artifacts and metadata under the ignored local `Backend/models/analytics/` directory.

An optional analytics assistant can use a backend-only provider. Set `NOVOCAINE_LLM_API_URL` and `NOVOCAINE_LLM_API_KEY` in the backend process environment; neither value belongs in `VITE_*` variables or Git. Without configuration, the assistant reports unavailable and the rest of the application continues to work. See [V3_3_TECHNICAL.md](V3_3_TECHNICAL.md) for the provider response contract and analytical caveats.

## Dataset and model

The preserved local YOLO dataset contains **3,239 images, 3,239 label files and 3,572 annotated objects** across train (2,837), validation (268) and test (134) image splits. Its single class is `drone`. These values come from the local files and [dataset YAML](Backend/experimental_training/dataset/data.yaml), rather than the older report's approximate image count.

Git tracks the [training script](Backend/experimental_training/train_3x.py), dataset configuration and Roboflow provenance/licensing documents. Bulk images, labels, caches and generated training runs remain **locally intact** and are excluded from ordinary commits.

The application expects its trained production weight at exactly:

```text
Backend/experimental_training/runs/detect/runs/drone_nano-2/weights/best.pt
```

The `.pt` file is intentionally ignored by Git. A fresh checkout does **not** have a verified automatic download for it; restore a trusted local copy at that path or retrain and validate a replacement. See [MODEL_SETUP.md](MODEL_SETUP.md).

## Installation and startup

Prerequisites: Windows PowerShell, Node.js/npm, a Python 3.11-compatible environment, local camera access for live inference, and the production weight above. GPU acceleration is optional. A fresh checkout also needs network access for any uncached MiDaS model load.

From the repository root:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r Backend\requirements.txt
npm install
npm --prefix Frontend\nova-ui install
npm run dev
```

The root [package.json](package.json) uses `concurrently` to start Vite at `http://localhost:5173` and Flask at `http://127.0.0.1:5000`, with labelled logs. Press `Ctrl+C` to stop both. The backend launcher uses the root `venv\Scripts\python.exe`.

The frontend defaults to `http://localhost:5000` for its API. To point it elsewhere, copy [Frontend/nova-ui/.env.example](Frontend/nova-ui/.env.example) to a local `.env` and set `VITE_API_URL`. Do not commit environment files or credentials.

## Repository guide

```text
Novocaine/
  Backend/
    app.py                     Camera, YOLO, MiDaS and Flask endpoints
    depth_estimation.py        Frame-aligned MiDaS inference and region sampling
    detection_store.py         Background CSV event writer and history reader
    analytics_service.py       Statistics, ML, clustering and advanced tests
    dev_server.py              Root npm launcher entry point
    requirements.txt
    tests/
    experimental_training/
      train_3x.py
      dataset/data.yaml        Tracked configuration; bulk samples local
      runs/.../best.pt         Local production model; ignored by Git
  Frontend/nova-ui/            React, TypeScript and Vite application
  assets/images/               Documentation images
  MODEL_SETUP.md
  STAGE2_VERIFICATION.md
  V3_3_TECHNICAL.md
  package.json                 Combined development launcher
```

## API and streams

| Endpoint | Role |
| --- | --- |
| `/video_feed`, `/raw_video_feed`, `/depth_feed` | Annotated, raw and relative-depth MJPEG streams |
| `GET /api/detection`, `GET /api/telemetry` | Current detections, coordinates and runtime telemetry |
| `GET /api/history?limit=&offset=`, `GET /api/tracked-data` | Paginated persisted history and recent accepted events |
| `GET /api/analytics/summary` | CSV-backed descriptive statistics and trends |
| `POST /api/analytics/train`, `GET /api/analytics/experiments` | Validated supervised experiments and saved metadata |
| `POST /api/analytics/clustering`, `GET /api/analytics/advanced` | Unsupervised and advanced analysis |
| `GET /api/analytics/assistant/status`, `POST /api/analytics/assistant` | Optional provider status and question endpoint |
| `GET /api/system-info`, `POST /api/mode` | Runtime information and display mode selection |

## Validation and current limits

Maintained backend suite:

```powershell
cd Backend
..\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -q
```

Frontend checks from the repository root:

```powershell
npm --prefix Frontend\nova-ui run lint
npm --prefix Frontend\nova-ui run build
```

The v3.3 release check ran **29 backend tests**, ESLint, TypeScript and the Vite production build successfully. The root launcher served both applications and exposed a 640 × 480 camera frame with YOLO and MiDaS loaded. During that observation window, the live detection response contained no detections. Browser automation was unavailable, so the Stage 2 status remains **Implemented — partially verified; browser verification pending**. A genuine historical API record with numerical pixel geometry is documented in [STAGE2_VERIFICATION.md](STAGE2_VERIFICATION.md); it is not presented as a live detection.

Other limits:

- The trained model file and bulk training dataset are not included in a fresh Git checkout.
- MiDaS gives relative inverse depth, not physical range or calibrated Z.
- Temporal multi-frame identity tracking is not active.
- LiDAR, ESP32, servo actuation and autonomous flight control are not verified in the current software pipeline.
- Configuration fields without a backend endpoint are local UI preferences.
- The optional analytics assistant requires a separately configured provider and is not needed for normal operation.
- Legacy detection rows without pixel geometry retain missing values rather than fabricated coordinates.

## Future scope

The original project concept supports LiDAR calibration for metric range, servo-based dynamic sensor alignment, ESP32 communication, GPS/IMU fusion, temporal and multi-object tracking, optimized edge-AI hardware, autonomous UAV integration, remote monitoring and deeper predictive analytics. Each requires its own integration and validation before the application can claim operational capability.

## References and acknowledgements

- *NOVOCAINE v3.2 Project Report*, Department of Electronics and Communication Engineering, CMR Institute of Technology, Bengaluru (2025–26), supplied with the project. It is the source for the original identity, motivation, hardware concept, applications and future scope; its historical implementation claims are not treated as proof of current v3.3 operation.
- [Roboflow dataset metadata](Backend/experimental_training/dataset/data.yaml) records the drone dataset provenance and CC BY 4.0 license.
- Open-source components and their licenses remain governed by their respective packages; versions are recorded in the project dependency manifests.
