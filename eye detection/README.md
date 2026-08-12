# AI-Based Eye Blink Detection & Driver Drowsiness Monitoring System

A Python + OpenCV + MediaPipe application that watches your eyes through a
webcam, counts blinks in real time, and raises escalating alerts if your
eyes stay closed too long (drowsiness / microsleep detection).

## Features

**Module 1 — Eye Blink Counter**
- Real-time face/eye detection (MediaPipe Face Mesh, 468 landmarks)
- Accurate blink counting using the Eye Aspect Ratio (EAR) algorithm
- Live on-screen blink count, eye status, and session timer
- End-of-session report: duration, total blinks, blinks/minute

**Module 2 — Driving Safety Mode**
- **Warning stage**: eyes closed continuously for **5 seconds** →
  on-screen warning message + repeating beep
- **Emergency stage**: eyes closed continuously for **8 seconds** →
  loud continuous alarm that keeps playing until eyes reopen
- Warning/alarm counts included in the final report

No external audio files are needed — warning and alarm tones are
synthesized on the fly with NumPy.

## Project structure

```
drowsiness_monitor/
├── main.py                 # entry point, webcam loop, UI overlay
├── config.py                # all tunable thresholds/settings
├── blink_detector.py        # MediaPipe face mesh + EAR + blink counting
├── drowsiness_detector.py   # NORMAL/WARNING/DANGER state machine
├── audio_alerts.py          # synthesized beep/alarm sounds
├── session_report.py        # builds & saves the end-of-session report
└── requirements.txt
```

## Setup

1. **Install Python 3.9–3.12** (MediaPipe does not yet support 3.13 on all platforms).
2. Create a virtual environment (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Run

```bash
python3 main.py
```

- A window opens showing your live webcam feed with the overlay.
- Press **q** to end the session — a summary report prints to the
  console and is saved as JSON under `session_reports/`.
- Press **r** to reset the blink counter and session timer without quitting.

## Tuning

Everything is centralized in `config.py`:

| Setting | Purpose |
|---|---|
| `EAR_THRESHOLD` | Lower = eyes must be more closed to register. Try 0.18–0.25. |
| `EAR_CONSEC_FRAMES` | Frames of low EAR needed before counting a blink (noise filter). |
| `WARNING_TIME_SEC` / `DANGER_TIME_SEC` | Drowsiness escalation thresholds. |
| `WARNING_BEEP_FREQ` / `EMERGENCY_ALARM_FREQ` | Alert tone pitch. |
| `CAMERA_INDEX` | Change if you have multiple cameras (0, 1, 2...). |

If blinks are being over- or under-counted, the most common fix is
adjusting `EAR_THRESHOLD` for your lighting/camera — sit at your normal
distance from the camera and watch the "EAR" value on screen: note its
value with eyes open vs. closed, then set the threshold roughly halfway
between the two.

## How it works (brief)

1. Each frame is passed to MediaPipe Face Mesh, which returns 468 3D
   facial landmarks.
2. Six landmarks around each eye are used to compute the **Eye Aspect
   Ratio**: `EAR = (‖p2-p6‖ + ‖p3-p5‖) / (2‖p1-p4‖)`. EAR stays roughly
   constant while eyes are open and drops sharply when they close.
3. A short run of low-EAR frames followed by a return to normal EAR
   is counted as one blink.
4. A separate timer tracks *continuous* eye closure. Crossing 5s enters
   the WARNING stage; crossing 8s enters the DANGER stage. Either stage
   resets the moment eyes are seen open again.

## Notes & limitations

- Requires reasonable lighting and a front-facing camera view for
  reliable face-mesh tracking.
- Designed for a single driver/user in frame at a time
  (`MAX_NUM_FACES = 1` in `config.py`).
- This is a driver-assistance aid, not a certified safety device — it
  should not be relied upon as the sole safeguard against drowsy driving.
