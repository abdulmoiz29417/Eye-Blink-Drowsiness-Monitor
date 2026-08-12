"""
main.py
-------
AI-Based Eye Blink Detection and Driver Drowsiness Monitoring System.

Run this file to start the live webcam session. Controls:
    q  -  stop the session and show the summary report
    r  -  reset blink counter / timers without closing the app

Two things happen automatically while running:
  * Every blink is counted in real time (Module 1).
  * If eyes stay closed 4s -> on-screen warning + beeping sound.
    If eyes stay closed 6s -> continuous emergency alarm until eyes reopen
    (Module 2 - Driving Safety Mode).
"""

import time

import cv2

import config
from audio_alerts import AudioAlertManager
from blink_detector import BlinkDetector
from drowsiness_detector import DrowsinessMonitor, NORMAL, WARNING, DANGER
from session_report import build_report

# ---------------------------------------------------------------------------
# Colors (BGR, since we're drawing with OpenCV)
# ---------------------------------------------------------------------------
COLOR_GREEN = (80, 220, 100)
COLOR_YELLOW = (0, 210, 255)
COLOR_RED = (30, 30, 235)
COLOR_WHITE = (245, 245, 245)
COLOR_GRAY = (160, 160, 160)
COLOR_PANEL_BG = (30, 30, 30)

STATE_COLORS = {NORMAL: COLOR_GREEN, WARNING: COLOR_YELLOW, DANGER: COLOR_RED}
STATE_LABELS = {NORMAL: "NORMAL", WARNING: "WARNING", DANGER: "DANGER"}

WARNING_MESSAGE = "Warning! Please open your eyes. Drowsiness detected."
WARNING_MESSAGE_2 = "An accident may occur if you continue driving."
DANGER_MESSAGE = "EMERGENCY! WAKE UP! EYES CLOSED TOO LONG!"


def draw_overlay(frame, face_found, ear, eyes_closed, blink_count,
                  state, closed_duration, elapsed_session):
    h, w = frame.shape[:2]

    # Semi-transparent info panel across the top.
    panel_h = 118
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, panel_h), COLOR_PANEL_BG, -1)
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

    eye_status_text = "Not detected"
    eye_status_color = COLOR_GRAY
    if face_found:
        eye_status_text = "CLOSED" if eyes_closed else "OPEN"
        eye_status_color = COLOR_RED if eyes_closed else COLOR_GREEN

    cv2.putText(frame, f"Blinks: {blink_count}", (16, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLOR_WHITE, 2)
    cv2.putText(frame, f"Eye status: {eye_status_text}", (16, 58),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, eye_status_color, 2)
    cv2.putText(frame, f"EAR: {ear:.2f}", (16, 84),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_GRAY, 1)

    mins, secs = divmod(int(elapsed_session), 60)
    cv2.putText(frame, f"Session time: {mins:02d}:{secs:02d}", (16, 108),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_WHITE, 1)

    # Driving mode status, right-aligned.
    mode_text = f"Driving Mode: {STATE_LABELS[state]}"
    (tw, th), _ = cv2.getTextSize(mode_text, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)
    cv2.putText(frame, mode_text, (w - tw - 16, 34),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, STATE_COLORS[state], 2)

    if state in (WARNING, DANGER):
        timer_text = f"Eyes closed: {closed_duration:.1f}s"
        (tw2, th2), _ = cv2.getTextSize(timer_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.putText(frame, timer_text, (w - tw2 - 16, 62),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, STATE_COLORS[state], 2)

    # Big centered alert banner for WARNING / DANGER.
    if state == WARNING:
        _draw_alert_banner(frame, [WARNING_MESSAGE, WARNING_MESSAGE_2], COLOR_YELLOW)
    elif state == DANGER:
        _draw_alert_banner(frame, [DANGER_MESSAGE], COLOR_RED, pulse=True)

    cv2.putText(frame, "Press 'q' to end session and view report | 'r' to reset",
                (16, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_GRAY, 1)

    return frame


def _draw_alert_banner(frame, lines, color, pulse=False):
    h, w = frame.shape[:2]
    banner_h = 40 * len(lines) + 30
    y0 = h - banner_h - 40

    box_color = color
    if pulse and int(time.time() * 3) % 2 == 0:
        box_color = COLOR_WHITE  # flashing effect for the emergency stage

    overlay = frame.copy()
    cv2.rectangle(overlay, (30, y0), (w - 30, y0 + banner_h), (10, 10, 10), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
    cv2.rectangle(frame, (30, y0), (w - 30, y0 + banner_h), box_color, 3)

    y = y0 + 38
    for line in lines:
        (tw, th), _ = cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        x = (w - tw) // 2
        cv2.putText(frame, line, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, box_color, 2)
        y += 38


def run():
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    if not cap.isOpened():
        print("ERROR: Could not open webcam. Check that a camera is connected "
              "and not in use by another application.")
        return

    audio = AudioAlertManager()
    blink_detector = BlinkDetector()
    drowsiness = DrowsinessMonitor(audio)

    window_name = "AI Eye Blink & Drowsiness Monitor"
    session_start = time.time()

    print("Session started. Press 'q' in the video window to end and see your report.")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("WARNING: Failed to read frame from webcam. Stopping.")
                break

            if config.MIRROR_FEED:
                frame = cv2.flip(frame, 1)

            result = blink_detector.process(frame)
            state = drowsiness.update(result.eyes_closed if result.face_found else False)

            elapsed = time.time() - session_start
            frame = draw_overlay(
                frame,
                face_found=result.face_found,
                ear=result.avg_ear,
                eyes_closed=result.eyes_closed,
                blink_count=blink_detector.blink_count,
                state=state,
                closed_duration=drowsiness.closed_duration,
                elapsed_session=elapsed,
            )

            cv2.imshow(window_name, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                blink_detector.blink_count = 0
                session_start = time.time()
                print("Blink counter and session timer reset.")

    finally:
        session_end = time.time()
        audio.stop_all()
        cap.release()
        cv2.destroyAllWindows()
        blink_detector.close()

        report = build_report(
            start_time=session_start,
            end_time=session_end,
            total_blinks=blink_detector.blink_count,
            warning_count=drowsiness.warning_count,
            alarm_count=drowsiness.alarm_count,
        )
        report.pretty_print()
        saved_path = report.save()
        print(f"Report saved to: {saved_path}")


if __name__ == "__main__":
    run()
