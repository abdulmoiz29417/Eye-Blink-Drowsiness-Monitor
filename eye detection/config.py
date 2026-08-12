"""
config.py
---------
Central place for every tunable constant used across the app.
Adjust these values to fit different cameras, lighting conditions,
or sensitivity preferences without touching the detection logic.
"""

# ---------------------------------------------------------------------------
# Eye Aspect Ratio (EAR) settings
# ---------------------------------------------------------------------------
# EAR drops sharply when the eyes close. This threshold decides the
# open/closed cutoff. Typical webcams work well between 0.18 and 0.25.
EAR_THRESHOLD = 0.21

# Number of consecutive frames the EAR must stay below the threshold
# before a closure is considered real (filters out single-frame noise
# from landmark jitter).
EAR_CONSEC_FRAMES = 2

# MediaPipe Face Mesh landmark indices used to compute EAR.
# Order for each eye: [left_corner, top_1, top_2, right_corner, bottom_1, bottom_2]
LEFT_EYE_LANDMARKS = [362, 385, 387, 263, 373, 380]
RIGHT_EYE_LANDMARKS = [33, 160, 158, 133, 153, 144]

# ---------------------------------------------------------------------------
# Drowsiness detection thresholds (seconds of CONTINUOUS eye closure)
# ---------------------------------------------------------------------------
WARNING_TIME_SEC = 4.0   # -> show warning + warning sound
DANGER_TIME_SEC = 6.0    # -> continuous emergency alarm until eyes open

# ---------------------------------------------------------------------------
# Audio settings
# ---------------------------------------------------------------------------
SAMPLE_RATE = 44100
WARNING_BEEP_FREQ = 850      # Hz
WARNING_BEEP_DURATION = 0.35 # seconds
WARNING_BEEP_INTERVAL = 1.0  # seconds between repeated warning beeps

EMERGENCY_ALARM_FREQ = 1200  # Hz
EMERGENCY_ALARM_DURATION = 0.5  # seconds (looped continuously)

# ---------------------------------------------------------------------------
# Camera / display settings
# ---------------------------------------------------------------------------
CAMERA_INDEX = 0
FRAME_WIDTH = 960
FRAME_HEIGHT = 540
MIRROR_FEED = True  # flip horizontally so it feels like a mirror

# ---------------------------------------------------------------------------
# MediaPipe Face Landmarker settings (Tasks API)
# ---------------------------------------------------------------------------
MAX_NUM_FACES = 1
MIN_DETECTION_CONFIDENCE = 0.5
MIN_TRACKING_CONFIDENCE = 0.5
MIN_PRESENCE_CONFIDENCE = 0.5

# The Tasks API needs a downloadable .task model file (it is not bundled
# inside the mediapipe pip package). BlinkDetector downloads it once and
# caches it locally the first time the app runs.
FACE_LANDMARKER_MODEL_PATH = "face_landmarker.task"
FACE_LANDMARKER_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)

# ---------------------------------------------------------------------------
# Report output
# ---------------------------------------------------------------------------
REPORT_DIR = "session_reports"