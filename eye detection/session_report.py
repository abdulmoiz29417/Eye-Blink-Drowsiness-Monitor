"""
session_report.py
-------------------
Builds and saves the end-of-session summary report.
"""

import json
import os
import time
from dataclasses import dataclass, asdict

import config


@dataclass
class SessionReport:
    start_time_str: str
    end_time_str: str
    duration_seconds: float
    total_blinks: int
    blinks_per_minute: float
    warning_count: int
    alarm_count: int
    session_status: str

    def duration_str(self) -> str:
        mins, secs = divmod(int(self.duration_seconds), 60)
        return f"{mins} min {secs} sec"

    def pretty_print(self):
        print("\n" + "=" * 52)
        print(" " * 12 + "SESSION SUMMARY REPORT")
        print("=" * 52)
        print(f" Session start        : {self.start_time_str}")
        print(f" Session end          : {self.end_time_str}")
        print(f" Total duration       : {self.duration_str()}")
        print(f" Total eye blinks     : {self.total_blinks}")
        print(f" Blink rate           : {self.blinks_per_minute:.1f} blinks/min")
        print(f" Drowsiness warnings  : {self.warning_count}")
        print(f" Emergency alarms     : {self.alarm_count}")
        print(f" Session status       : {self.session_status}")
        print("=" * 52 + "\n")

    def save(self) -> str:
        os.makedirs(config.REPORT_DIR, exist_ok=True)
        filename = f"session_{time.strftime('%Y%m%d_%H%M%S')}.json"
        path = os.path.join(config.REPORT_DIR, filename)
        with open(path, "w") as f:
            json.dump(asdict(self), f, indent=2)
        return path


def build_report(start_time: float, end_time: float, total_blinks: int,
                  warning_count: int, alarm_count: int) -> SessionReport:
    duration = max(end_time - start_time, 0.0001)
    bpm = total_blinks / (duration / 60.0)

    status = "Completed normally"
    if alarm_count > 0:
        status = "Completed - emergency drowsiness alarm(s) triggered"
    elif warning_count > 0:
        status = "Completed - drowsiness warning(s) issued"

    return SessionReport(
        start_time_str=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(start_time)),
        end_time_str=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(end_time)),
        duration_seconds=duration,
        total_blinks=total_blinks,
        blinks_per_minute=bpm,
        warning_count=warning_count,
        alarm_count=alarm_count,
        session_status=status,
    )
