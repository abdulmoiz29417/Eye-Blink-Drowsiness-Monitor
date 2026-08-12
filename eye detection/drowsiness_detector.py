"""
drowsiness_detector.py
------------------------
State machine that turns "eyes closed for how long" into the three
Driving Safety Mode stages: NORMAL, WARNING, DANGER.

    NORMAL  -> eyes open, or closed for < WARNING_TIME_SEC (a normal blink)
    WARNING -> eyes closed continuously for >= WARNING_TIME_SEC
    DANGER  -> eyes closed continuously for >= DANGER_TIME_SEC (alarm keeps
               sounding until eyes are detected open again)

The manager also keeps counters of how many times each stage was
triggered during the session, for the end-of-session report.
"""

import time

import config
from audio_alerts import AudioAlertManager

NORMAL = "NORMAL"
WARNING = "WARNING"
DANGER = "DANGER"


class DrowsinessMonitor:
    def __init__(self, audio_manager: AudioAlertManager):
        self.audio = audio_manager
        self.state = NORMAL

        self._closed_since = None  # timestamp when eyes first closed, or None
        self.closed_duration = 0.0

        self.warning_count = 0
        self.alarm_count = 0

        self._warning_fired_this_closure = False
        self._danger_fired_this_closure = False

    def update(self, eyes_closed: bool) -> str:
        """Call once per frame with the current eyes_closed flag.
        Returns the current stage: NORMAL / WARNING / DANGER."""
        now = time.time()

        if eyes_closed:
            if self._closed_since is None:
                self._closed_since = now
                self._warning_fired_this_closure = False
                self._danger_fired_this_closure = False

            self.closed_duration = now - self._closed_since

            if self.closed_duration >= config.DANGER_TIME_SEC:
                self.state = DANGER
                if not self._danger_fired_this_closure:
                    self.alarm_count += 1
                    self._danger_fired_this_closure = True
                    self.audio.stop_warning()
                self.audio.start_emergency()

            elif self.closed_duration >= config.WARNING_TIME_SEC:
                self.state = WARNING
                if not self._warning_fired_this_closure:
                    self.warning_count += 1
                    self._warning_fired_this_closure = True
                self.audio.start_warning()

            else:
                self.state = NORMAL

        else:
            # Eyes just opened (or were already open) - reset everything.
            if self._closed_since is not None:
                self.audio.stop_all()
            self._closed_since = None
            self.closed_duration = 0.0
            self.state = NORMAL

        return self.state
