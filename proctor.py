import os
import cv2
import threading
from pymongo import MongoClient
from datetime import datetime
import time
import numpy as np
import gridfs

# MongoDB setup
client = MongoClient("mongodb://localhost:27017/")
db = client["online_exam"]
fs = gridfs.GridFS(db)

# Cascade paths
CASCADE_PATH = os.path.join(os.path.dirname(__file__), "haarcascade_frontalface_default.xml")
EYE_CASCADE_PATH = os.path.join(os.path.dirname(__file__), 'haarcascade_eye.xml')

face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
eyes_cascade = None
if os.path.exists(EYE_CASCADE_PATH):
    try:
        _tmp = cv2.CascadeClassifier(EYE_CASCADE_PATH)
        if not _tmp.empty():
            eyes_cascade = _tmp
    except Exception:
        eyes_cascade = None


class CameraService:
    def __init__(self):
        self._cap = None
        self._thread = None
        self._running = False
        self._frame = None
        self._last_frame_ts = None
        self._lock = threading.Lock()
        self.current_user = None

    def start(self):
        if self._running:
            return True
        # try common backends
        backends = [
            lambda: cv2.VideoCapture(0, cv2.CAP_DSHOW),
            lambda: cv2.VideoCapture(0, cv2.CAP_MSMF) if hasattr(cv2, 'CAP_MSMF') else None,
            lambda: cv2.VideoCapture(0)
        ]
        for fn in backends:
            if fn is None:
                continue
            try:
                cap = fn()
            except Exception:
                cap = None
            if cap is None:
                continue
            time.sleep(0.2)
            if cap.isOpened():
                self._cap = cap
                break
            else:
                try:
                    cap.release()
                except Exception:
                    pass

        if self._cap is None:
            print("❌ Camera not available")
            return False

        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=1)
        if self._cap:
            try:
                self._cap.release()
            except Exception:
                pass
        self._cap = None
        self._thread = None

    def _run(self):
        if face_cascade.empty():
            print(f"❌ Face cascade not loaded from {CASCADE_PATH}")
        while self._running and self._cap:
            try:
                ret, frame = self._cap.read()
            except Exception:
                ret = False
                frame = None
            if not ret or frame is None:
                time.sleep(0.05)
                continue

            ok, buf = cv2.imencode('.jpg', frame)
            if ok:
                with self._lock:
                    self._frame = buf.tobytes()
                    self._last_frame_ts = time.time()

            # minimal sleep
            time.sleep(0.02)

    def get_frame(self):
        with self._lock:
            return self._frame

    def get_status(self):
        return {
            'running': self._running,
            'has_camera': self._cap is not None and getattr(self._cap, 'isOpened', lambda: False)(),
            'current_user': self.current_user,
            'last_frame_age': (time.time() - self._last_frame_ts) if self._last_frame_ts else None,
            'cascade_loaded': not face_cascade.empty()
        }

    def set_current_user(self, username):
        self.current_user = username

    def clear_current_user(self):
        self.current_user = None


# global camera service instance
camera_service = CameraService()


        }
    return camera_service.start()



    return camera_service.stop()


    def set_current_user(self, username):
    camera_service.set_current_user(username)


        self.current_user = username
    camera_service.clear_current_user()



    return camera_service.get_frame()


    def clear_current_user(self):
    """Run face detection on JPEG bytes received (from browser) and record cheating if needed.

    Returns: dict {faces: int, cheating: bool, reason?: str, terminate?: bool}
    """
    if face_cascade.empty():
        return {"faces": 0, "cheating": False, "error": "cascade not loaded"}

    # Heuristics and thresholds
    THRESH = {
        'multiple_faces': {'threshold': 2, 'window': 10},
        'turned_head': {'threshold': 3, 'window': 8},    # yaw
        'looking_away': {'threshold': 3, 'window': 8},   # pitch (up/down)
        'occluded': {'threshold': 3, 'window': 8},       # phone/cover
        'off_center': {'threshold': 6, 'window': 30},
        'eyes_missing': {'threshold': 8, 'window': 30},
        'small_face': {'threshold': 6, 'window': 30},
    }

    MIN_FACE_AREA_RATIO = 0.02
    OFF_CENTER_RATIO = 0.35
    TURN_EYE_OFFSET_RATIO = 0.12
    TURN_EYE_VERTICAL_RATIO = 0.18

    if not hasattr(detect_faces_in_image_bytes, '_counters'):
        detect_faces_in_image_bytes._counters = {}

    try:
        arr = np.frombuffer(img_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return {'faces': 0, 'cheating': False, 'error': 'decode_failed'}

        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
        face_count = len(faces)

        reasons = []
        eyes_found = None

        if face_count > 1:
            reasons.append('multiple_faces')

        if face_count == 0:
            reasons.append('eyes_missing')

        if face_count == 1:
            x, y, fw, fh = faces[0]
            face_area = fw * fh
            frame_area = w * h
            if frame_area > 0 and (face_area / frame_area) < MIN_FACE_AREA_RATIO:
                reasons.append('small_face')

            cx = x + fw / 2.0
            cy = y + fh / 2.0
            dx = abs(cx - w / 2.0) / w
            dy = abs(cy - h / 2.0) / h
            if dx > OFF_CENTER_RATIO or dy > OFF_CENTER_RATIO:
                reasons.append('off_center')

            if eyes_cascade is not None:
                face_gray = gray[y:y+fh, x:x+fw]
                eyes = eyes_cascade.detectMultiScale(face_gray, scaleFactor=1.1, minNeighbors=3)
                eyes_found = len(eyes)
                if eyes_found == 0:
                    reasons.append('eyes_missing')
                elif eyes_found >= 2:
                    # take two largest eyes
                    eyes_sorted = sorted(eyes, key=lambda e: e[2] * e[3], reverse=True)[:2]
                    ex1, ey1, ew1, eh1 = eyes_sorted[0]
                    ex2, ey2, ew2, eh2 = eyes_sorted[1]
                    eye_mid_x = (ex1 + ew1 / 2.0 + ex2 + ew2 / 2.0) / 2.0
                    eye_mid_y = (ey1 + eh1 / 2.0 + ey2 + eh2 / 2.0) / 2.0
                    face_cx = fw / 2.0
                    face_cy = fh / 2.0
                    offset_ratio_x = abs(eye_mid_x - face_cx) / fw
                    offset_ratio_y = abs(eye_mid_y - face_cy) / fh
                    if offset_ratio_x > TURN_EYE_OFFSET_RATIO:
                        reasons.append('turned_head')
                    if offset_ratio_y > TURN_EYE_VERTICAL_RATIO:
                        reasons.append('looking_away')
                    # occlusion heuristic: eyes clustered strongly to one side
                    leftmost = min(ex1, ex2)
                    rightmost = max(ex1 + ew1, ex2 + ew2)
                    if leftmost < fw * 0.08 or rightmost > fw * (1 - 0.08):
                        reasons.append('occluded')
                else:
                    # single eye visible -> likely turned or occluded
                    reasons.append('turned_head')
                    reasons.append('occluded')

        # update per-user counters and check thresholds
        now = time.time()
        user_cnt = detect_faces_in_image_bytes._counters.get(username, {})
        for r in THRESH.keys():
            if r not in user_cnt:
                user_cnt[r] = {'count': 0, 'last': 0}

        flagged = None
        for r in THRESH.keys():
            if r in reasons:
                if now - user_cnt[r]['last'] > THRESH[r]['window']:
                    user_cnt[r]['count'] = 0
                user_cnt[r]['count'] += 1
                user_cnt[r]['last'] = now
                if user_cnt[r]['count'] >= THRESH[r]['threshold']:
                    flagged = r
                    break
            else:
                if now - user_cnt[r]['last'] > THRESH[r]['window']:
                    user_cnt[r]['count'] = 0
                    user_cnt[r]['last'] = 0

        detect_faces_in_image_bytes._counters[username] = user_cnt

        if flagged:
            try:
                fname = f"{username}_{int(now)}_{flagged}.jpg"
                gridfs_id = fs.put(img_bytes, filename=fname, contentType='image/jpeg')
            except Exception as e:
                print(f"❌ GridFS store failed: {e}")
                gridfs_id = None

            doc = {
                'username': username,
                'cheating_status': 'Cheating',
                'result': 'Fail',
                'cheating_image_gridfs': gridfs_id,
                'cheating_image_name': fname,
                'timestamp': datetime.utcnow(),
                'reason': flagged,
                'faces': face_count,
                'eyes': eyes_found
            }
            try:
                db.exam_results.insert_one(doc)
                print(f"[proctor] cheating recorded for {username} reason={flagged} (gridfs id: {gridfs_id})")
            except Exception as e:
                print(f"❌ Failed to write cheating record: {e}")

            # reset counters for this user to avoid repeated inserts
            detect_faces_in_image_bytes._counters[username] = {k: {'count': 0, 'last': 0} for k in user_cnt}
            # signal client to terminate exam immediately
            return {'faces': face_count, 'cheating': True, 'reason': flagged, 'terminate': True}

        return {'faces': face_count, 'cheating': False, 'eyes': eyes_found}
    except Exception as e:
        return {'faces': 0, 'cheating': False, 'error': str(e)}
        self.current_user = None


# single global camera service used by the app
camera_service = CameraService()


def start_camera_service():
    return camera_service.start()


def stop_camera_service():
    return camera_service.stop()


def set_current_user(username):
    camera_service.set_current_user(username)


def clear_current_user():
    camera_service.clear_current_user()


def get_frame_bytes():
    return camera_service.get_frame()


