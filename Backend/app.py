from flask import Flask, jsonify, Response, request
from flask_cors import CORS
from flask_socketio import SocketIO
import threading
import time
import logging
import json
import os
import platform
import urllib.request
import urllib.error
import uuid
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import cv2
import numpy as np
import psutil
from datetime import datetime

from depth_estimation import DepthEstimationError, MidasDepthEstimator, estimate_object_depth
from detection_store import DetectionStore
from analytics_service import AnalyticsError, AnalyticsService

logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

BACKEND_DIR = Path(__file__).resolve().parent
detection_store = DetectionStore(BACKEND_DIR / "data" / "detections.csv")
analytics_service = AnalyticsService(
    BACKEND_DIR / "data" / "detections.csv",
    BACKEND_DIR / "models" / "analytics",
    session_id=detection_store.session_id,
)

state = {
    "fps": 0,
    "confidence": 0,
    "detections": [],
    "status": "SCANNING",
    "mode": "feed_only",
    "frame_width_px": None,
    "frame_height_px": None,
}
detection_log = []
frame_lock = threading.Lock()
latest_frame = None
latest_raw_frame = None
latest_depth_frame = None
backend_started_at = time.time()
camera_status = "INITIALIZING"
yolo_status = "NOT_LOADED"
midas_status = "NOT_LOADED"

def yolo_pixel_geometry(xyxy, frame_width, frame_height):
    """Clamp a YOLO xyxy box and return source-frame pixel geometry."""
    raw_x1, raw_y1, raw_x2, raw_y2 = map(float, xyxy)
    x1 = max(0.0, min(float(frame_width - 1), raw_x1))
    y1 = max(0.0, min(float(frame_height - 1), raw_y1))
    x2 = max(x1, min(float(frame_width), raw_x2))
    y2 = max(y1, min(float(frame_height), raw_y2))
    return {
        "center_x_px": (x1 + x2) / 2.0,
        "center_y_px": (y1 + y2) / 2.0,
        "bbox_x1_px": x1,
        "bbox_y1_px": y1,
        "bbox_x2_px": x2,
        "bbox_y2_px": y2,
    }

def detection_loop():
    global latest_frame, latest_raw_frame, latest_depth_frame, state, detection_log
    global camera_status, yolo_status, midas_status

    from ultralytics import YOLO
    model_path = BACKEND_DIR / "experimental_training" / "runs" / "detect" / "runs" / "drone_nano-2" / "weights" / "best.pt"
    try:
        yolo_model = YOLO(str(model_path))
    except Exception:
        yolo_status = "UNAVAILABLE"
        state["status"] = "MODEL_UNAVAILABLE"
        logger.exception("YOLO model failed to load from %s", model_path)
        return
    yolo_status = "OPERATIONAL"

    try:
        depth_estimator = MidasDepthEstimator.load("MiDaS_small")
        midas_status = "OPERATIONAL"
        logger.info("MiDaS_small initialized on %s", depth_estimator.device)
    except DepthEstimationError:
        logger.exception("Depth estimation is unavailable; detections will report z=null")
        depth_estimator = None
        midas_status = "UNAVAILABLE"

    cap = cv2.VideoCapture(0)
    camera_status = "CONNECTED" if cap.isOpened() else "UNAVAILABLE"
    prev_time = time.time()
    last_depth_error_log = 0.0

    while True:
        ret, frame = cap.read()
        if not ret:
            camera_status = "DISCONNECTED"
            state["status"] = "CAMERA_UNAVAILABLE"
            state["detections"] = []
            with frame_lock:
                latest_frame = None
                latest_raw_frame = None
                latest_depth_frame = None
            cap.release()
            time.sleep(1)
            cap = cv2.VideoCapture(0)
            continue
        camera_status = "CONNECTED"

        frame_h, frame_w = frame.shape[:2]
        current_time = time.time()
        fps = 1 / (current_time - prev_time)
        prev_time = current_time

        results = yolo_model(frame)
        annotated_frame = frame.copy()

        depth_map = None
        has_depth_target = any(
            yolo_model.names[int(box.cls[0])].lower() == "drone"
            and float(box.conf[0]) >= 0.4
            for result in results
            for box in result.boxes
        )
        if depth_estimator is not None and (has_depth_target or state["mode"] == "midas_depth"):
            try:
                depth_map = depth_estimator.infer(frame)
            except DepthEstimationError as exc:
                if current_time - last_depth_error_log >= 10:
                    logger.warning("MiDaS frame inference failed: %s", exc)
                    last_depth_error_log = current_time

        detections = []
        for result in results:
            for box in result.boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                label = yolo_model.names[cls]

                if label.lower() != "drone" or conf < 0.4:
                    continue

                geometry = yolo_pixel_geometry(box.xyxy[0], frame_w, frame_h)
                center_x = geometry["center_x_px"]
                center_y = geometry["center_y_px"]
                x1_px, y1_px = geometry["bbox_x1_px"], geometry["bbox_y1_px"]
                x2_px, y2_px = geometry["bbox_x2_px"], geometry["bbox_y2_px"]
                # OpenCV drawing and MiDaS region indexing require integers;
                # the API retains YOLO's source-frame floating-point values.
                x1, y1 = int(round(x1_px)), int(round(y1_px))
                x2, y2 = int(round(x2_px)), int(round(y2_px))
                object_depth = (
                    estimate_object_depth(depth_map, (x1, y1, x2, y2))
                    if depth_map is not None
                    else None
                )

                det = {
                     "detection_id": uuid.uuid4().hex,
                     "label": label,
                     "class_name": label,
                     "confidence": round(conf * 100, 1),
                     "x": center_x,
                     "y": center_y,
                     "center_x_px": center_x,
                     "center_y_px": center_y,
                     "bbox_x1_px": x1_px,
                     "bbox_y1_px": y1_px,
                     "bbox_x2_px": x2_px,
                     "bbox_y2_px": y2_px,
                     "x1_px": x1_px,
                     "y1_px": y1_px,
                     "x2_px": x2_px,
                     "y2_px": y2_px,
                     "frame_width_px": frame_w,
                     "frame_height_px": frame_h,
                     "coordinate_units": "pixels",
                     "coordinate_origin": "top-left",
                     # MiDaS is not metrically calibrated. Keep z for API
                     # compatibility, but never fabricate a distance in metres.
                     "z": None,
                     "z_units": None,
                     "relative_inverse_depth": (
                         object_depth.relative_inverse_depth if object_depth else None
                     ),
                     "depth_type": "relative_inverse_depth",
                     "depth_units": "unitless",
                     "depth_reliability": (
                         object_depth.reliability if object_depth else 0.0
                     ),
                     "depth_valid_pixel_ratio": (
                         object_depth.valid_pixel_ratio if object_depth else 0.0
                     ),
                     "session_id": detection_store.session_id,
                     "tracking_id": (
                         int(box.id[0]) if getattr(box, "id", None) is not None else None
                     ),
                     "bbox": [x1_px / frame_w, y1_px / frame_h, x2_px / frame_w, y2_px / frame_h],
                     "bbox_pixels": [x1_px, y1_px, x2_px, y2_px],
                     "timestamp": datetime.utcnow().isoformat()
                 }
                detections.append(det)

                persisted_record = detection_store.enqueue(det, fps)
                if persisted_record:
                    det["detection_id"] = persisted_record["detection_id"]
                    detection_log.append(det)
                    if len(detection_log) > 500:
                        detection_log.pop(0)
                    socketio.emit("event", {
                        "message": (
                            f"Drone detected - Conf: {conf:.1%} | Relative inverse depth: "
                            f"{det['relative_inverse_depth'] if det['relative_inverse_depth'] is not None else 'unavailable'}"
                        ),
                        "timestamp": time.strftime("%H:%M:%S"),
                        "type": "detection"
                    })

                # /video_feed always receives this annotated frame. Raw and
                # depth-only modes use their own dedicated stream endpoints.
                color = (86, 214, 214)
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
                track_label = f" ID {det['tracking_id']}" if det["tracking_id"] is not None else ""
                annotation = f"{label}{track_label} {conf:.0%}"
                (text_width, text_height), baseline = cv2.getTextSize(
                    annotation, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2
                )
                label_top = max(0, y1 - text_height - baseline - 8)
                label_right = min(frame_w, x1 + text_width + 10)
                cv2.rectangle(
                    annotated_frame,
                    (x1, label_top),
                    (label_right, y1),
                    color,
                    -1,
                )
                cv2.putText(
                    annotated_frame,
                    annotation,
                    (x1 + 5, max(text_height + 2, y1 - baseline - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (8, 17, 19),
                    2,
                )

        cv2.putText(annotated_frame, f"FPS: {fps:.1f}",
                    (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        state.update({
            "fps": round(fps, 1),
            "confidence": detections[0]["confidence"] if detections else 0,
            "detections": detections,
            "status": "ACTIVE" if detections else "SCANNING",
            "frame_width_px": frame_w,
            "frame_height_px": frame_h,
        })

        with frame_lock:
            _, annotated_buffer = cv2.imencode(".jpg", annotated_frame)
            _, raw_buffer = cv2.imencode(".jpg", frame)
            latest_frame = annotated_buffer.tobytes()
            latest_raw_frame = raw_buffer.tobytes()
            if depth_map is not None:
                valid = np.isfinite(depth_map)
                visual = np.zeros_like(depth_map, dtype=np.uint8)
                if valid.any():
                    low, high = np.nanpercentile(depth_map, [2, 98])
                    if high > low:
                        visual[valid] = np.clip((depth_map[valid] - low) / (high - low) * 255, 0, 255).astype(np.uint8)
                colored = cv2.applyColorMap(visual, cv2.COLORMAP_MAGMA)
                _, depth_buffer = cv2.imencode(".jpg", colored)
                latest_depth_frame = depth_buffer.tobytes()
            else:
                latest_depth_frame = None


def generate_frames():
    while True:
        with frame_lock:
            frame = latest_frame
        if frame is None:
            time.sleep(0.033)
            continue
        yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n")
        time.sleep(0.033)


def generate_selected_frames(source):
    while True:
        with frame_lock:
            frame = source()
        if frame is None:
            time.sleep(0.05)
            continue
        yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n")
        time.sleep(0.033)

@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@app.route("/raw_video_feed")
def raw_video_feed():
    return Response(generate_selected_frames(lambda: latest_raw_frame),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@app.route("/depth_feed")
def depth_feed():
    if midas_status == "UNAVAILABLE":
        return jsonify({"error": "MiDaS relative-depth stream unavailable"}), 503
    return Response(generate_selected_frames(lambda: latest_depth_frame),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@app.route("/api/telemetry")
def telemetry():
    try:
        import GPUtil
        gpus = GPUtil.getGPUs()
        gpu = gpus[0] if gpus else None
        gpu_usage = round(gpu.load * 100) if gpu else None
    except Exception:
        gpu_usage = None

    return jsonify({
        "fps": state["fps"],
        "gpu_usage": gpu_usage,
        "cpu_load": round(psutil.cpu_percent()),
        "ram_usage": round(psutil.virtual_memory().percent),
        "status": state["status"],
    })

@app.route("/api/system-info")
def system_info():
    records, total = detection_store.read(limit=1)
    dependencies = {}
    for name in ("Flask", "Flask-SocketIO", "numpy", "pandas", "scikit-learn", "torch", "ultralytics"):
        try:
            dependencies[name] = version(name)
        except PackageNotFoundError:
            dependencies[name] = "Unavailable"
    model_path = BACKEND_DIR / "experimental_training" / "runs" / "detect" / "runs" / "drone_nano-2" / "weights" / "best.pt"
    training_config = BACKEND_DIR / "experimental_training" / "dataset" / "data.yaml"
    training_script = BACKEND_DIR / "experimental_training" / "train_3x.py"
    latest = records[0].get("timestamp") if records else None
    return jsonify({
        "application_version": "3.3", "backend_version": "3.3", "frontend_version": "3.3",
        "python_version": platform.python_version(), "operating_system": platform.platform(),
        "uptime_seconds": round(time.time() - backend_started_at), "cpu_usage": psutil.cpu_percent(),
        "ram_usage": round(psutil.virtual_memory().percent), "camera_status": camera_status,
        "api_status": "OPERATIONAL", "yolo_status": yolo_status,
        "yolo_model": str(model_path.relative_to(BACKEND_DIR.parent)),
        "yolo_model_present": model_path.is_file(), "midas_status": midas_status,
        "detection_status": state["status"], "fps": state["fps"],
        "storage_path": str(detection_store.path), "storage_status": "OPERATIONAL" if detection_store.path.exists() else "UNAVAILABLE",
        "historical_detection_count": total, "current_session_detection_count": analytics_service.summary().get("current_session", 0),
        "latest_detection_timestamp": latest,
        "training_dataset_config": "Backend/experimental_training/dataset/data.yaml",
        "training_dataset_config_present": training_config.is_file(),
        "training_script": "Backend/experimental_training/train_3x.py",
        "training_script_present": training_script.is_file(),
        "hardware": {"ESP32": "INACTIVE - no connected device interface", "LiDAR": "INACTIVE - not connected to current inference pipeline", "Servo": "EXPERIMENTAL - no active control interface"},
        "dependencies": dependencies,
    })

@app.route("/api/detection")
def detection():
    return jsonify({
        "confidence": state["confidence"],
        "detections": state["detections"],
        "model": "YOLOv8 drone detector",
        "status": state["status"],
        "frame_width_px": state["frame_width_px"],
        "frame_height_px": state["frame_height_px"],
        "coordinate_system": {
            "units": "pixels",
            "origin": "top-left",
            "bbox_order": ["x1", "y1", "x2", "y2"],
            "resizing": "source-frame coordinates; annotated video scales uniformly with object-fit contain",
        },
    })

@app.route("/api/tracked-data")
def tracked_data():
    return jsonify(detection_log)

@app.route("/api/history")
def detection_history():
    limit = min(max(request.args.get("limit", 200, type=int), 1), 1000)
    offset = max(request.args.get("offset", 0, type=int), 0)
    records, total = detection_store.read(limit=limit, offset=offset)
    return jsonify({"records": records, "total": total, "limit": limit, "offset": offset})

@app.route("/api/analytics/summary")
def analytics_summary():
    detection_store.flush()
    return jsonify(analytics_service.summary())

@app.route("/api/analytics/train", methods=["POST"])
def analytics_train():
    detection_store.flush()
    try:
        return jsonify(analytics_service.train(request.get_json(silent=True) or {}))
    except AnalyticsError as exc:
        return jsonify({"error": str(exc)}), 400

@app.route("/api/analytics/experiments")
def analytics_experiments():
    return jsonify(analytics_service.experiments())

@app.route("/api/analytics/clustering", methods=["POST"])
def analytics_clustering():
    detection_store.flush()
    try:
        return jsonify(analytics_service.cluster(request.get_json(silent=True) or {}))
    except AnalyticsError as exc:
        return jsonify({"error": str(exc)}), 400

@app.route("/api/analytics/advanced")
def analytics_advanced():
    detection_store.flush()
    return jsonify(analytics_service.advanced())

@app.route("/api/analytics/assistant", methods=["POST"])
def analytics_assistant():
    endpoint = os.environ.get("NOVOCAINE_LLM_API_URL")
    api_key = os.environ.get("NOVOCAINE_LLM_API_KEY")
    if not endpoint or not api_key:
        return jsonify({"error": "Optional analytics assistant is not configured"}), 501
    question = str((request.get_json(silent=True) or {}).get("question", "")).strip()
    if not question or len(question) > 2000:
        return jsonify({"error": "Provide a question of 1 to 2000 characters"}), 400
    detection_store.flush()
    summary = analytics_service.summary()
    body = json.dumps({"question": question, "statistics": summary}).encode()
    outbound = urllib.request.Request(endpoint, data=body, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(outbound, timeout=20) as response:
            provider_result = json.loads(response.read().decode("utf-8"))
        if not isinstance(provider_result, dict):
            raise ValueError("Provider response must be a JSON object")
        answer = provider_result.get("answer") or provider_result.get("response") or provider_result.get("text")
        if answer is None and isinstance(provider_result.get("choices"), list) and provider_result["choices"]:
            answer = provider_result["choices"][0].get("message", {}).get("content")
        if not isinstance(answer, str) or not answer.strip():
            return jsonify({"error": "Analytics assistant provider returned no answer"}), 502
        return jsonify({"answer": answer.strip()})
    except (urllib.error.URLError, TimeoutError, ValueError, UnicodeDecodeError, KeyError, TypeError):
        return jsonify({"error": "Analytics assistant provider is unavailable"}), 502

@app.route("/api/analytics/assistant/status")
def analytics_assistant_status():
    return jsonify({"configured": bool(os.environ.get("NOVOCAINE_LLM_API_URL") and os.environ.get("NOVOCAINE_LLM_API_KEY"))})

@app.route("/api/mode", methods=["POST"])
def set_mode():
    state["mode"] = (request.get_json(silent=True) or {}).get("mode", "novocaine")
    return jsonify({"success": True, "mode": state["mode"]})

if __name__ == "__main__":
    threading.Thread(target=detection_loop, daemon=True).start()
    socketio.run(app, port=5000)
