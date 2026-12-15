"""Development-only launcher used by the root npm script."""

import threading

from app import app, detection_loop, socketio


if __name__ == "__main__":
    threading.Thread(target=detection_loop, daemon=True).start()
    socketio.run(app, port=5000, allow_unsafe_werkzeug=True)
