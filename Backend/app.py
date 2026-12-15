from flask import Flask, jsonify, Response, request
from flask_cors import CORS
from flask_socketio import SocketIO
import threading
import time
import logging
import json
import os
import urllib.request
import urllib.error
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

    from ultralytics import YOLO
    model_path = BACKEND_DIR / "experimental_training" / "runs" / "detect" / "runs" / "drone_nano-2" / "weights" / "best.pt"
    yolo_model = YOLO(str(model_path))

    try:
        depth_estimator = MidasDepthEstimator.load("MiDaS_small")
        logger.info("MiDaS_small initialized on %s", depth_estimator.device)
    except DepthEstimationError:
        logger.exception("Depth estimation is unavailable; detections will report z=null")
        depth_estimator = None

    cap = cv2.VideoCapture(0)
    prev_time = time.time()
    last_depth_error_log = 0.0

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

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
                     "label": label,
                     "confidence": round(conf * 100, 1),
                     "x": center_x,
                     "y": center_y,
                     "center_x_px": center_x,
                     "center_y_px": center_y,
                     "bbox_x1_px": x1_px,
                     "bbox_y1_px": y1_px,
                     "bbox_x2_px": x2_px,
                     "bbox_y2_px": y2_px,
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
                     "tracking_id": (
                         int(box.id[0]) if getattr(box, "id", None) is not None else None
                     ),
                     "bbox": [x1_px / frame_w, y1_px / frame_h, x2_px / frame_w, y2_px / frame_h],
                     "bbox_pixels": [x1_px, y1_px, x2_px, y2_px],
                     "timestamp": datetime.utcnow().isoformat()
                 }
                detections.append(det)

                detection_log.append(det)
                if len(detection_log) > 500:
                    detection_log.pop(0)

                detection_store.enqueue(det, fps)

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

                socketio.emit("event", {
                    "message": (
                        f"Drone detected - Conf: {conf:.1%} | Relative inverse depth: "
                        f"{det['relative_inverse_depth'] if det['relative_inverse_depth'] is not None else 'unavailable'}"
                    ),
                    "timestamp": time.strftime("%H:%M:%S"),
                    "type": "detection"
                })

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


def generate_frames():
    while True:
        with frame_lock:
            if latest_frame is None:
                time.sleep(0.033)
                continue
            frame = latest_frame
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
    return Response(generate_selected_frames(lambda: latest_depth_frame),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@app.route("/api/telemetry")
def telemetry():
    try:
        import GPUtil
        gpus = GPUtil.getGPUs()
        gpu = gpus[0] if gpus else None
        gpu_usage = round(gpu.load * 100) if gpu else 0
    except:
        gpu_usage = 0

    return jsonify({
        "fps": state["fps"],
        "gpu_usage": gpu_usage,
        "cpu_load": round(psutil.cpu_percent()),
        "ram_usage": round(psutil.virtual_memory().percent),
        "status": state["status"],
    })

@app.route("/api/detection")
def detection():
    return jsonify({
        "confidence": state["confidence"],
        "detections": state["detections"],
        "model": "YOLOv8-TRK",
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
    summary = analytics_service.summary()
    body = json.dumps({"question": (request.get_json(silent=True) or {}).get("question", "Summarize this dataset"), "statistics": summary}).encode()
    outbound = urllib.request.Request(endpoint, data=body, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(outbound, timeout=20) as response:
            return Response(response.read(), status=response.status, content_type="application/json")
    except (urllib.error.URLError, TimeoutError) as exc:
        return jsonify({"error": f"Analytics assistant request failed: {exc}"}), 502

@app.route("/api/mode", methods=["POST"])
def set_mode():
    state["mode"] = (request.get_json(silent=True) or {}).get("mode", "novocaine")
    return jsonify({"success": True, "mode": state["mode"]})

if __name__ == "__main__":
    threading.Thread(target=detection_loop, daemon=True).start()
    socketio.run(app, port=5000)
