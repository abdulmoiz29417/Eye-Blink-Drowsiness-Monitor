"""
audio_alerts.py
----------------
Handles all sound alerts for the drowsiness monitor.

Tones are synthesized on the fly with NumPy (simple sine waves), so the
project needs no external .wav/.mp3 asset files and works right out of
the box on any machine with a working audio device.
"""

import threading
import time

import numpy as np
import pygame

import config


def _make_tone(frequency: float, duration: float, volume: float = 0.5) -> "pygame.mixer.Sound":
    """Generate a stereo sine-wave tone as a pygame Sound object."""
    n_samples = int(config.SAMPLE_RATE * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    # Fade in/out a few ms to avoid audible clicks at tone edges.
    fade_len = max(1, int(config.SAMPLE_RATE * 0.01))
    envelope = np.ones(n_samples)
    envelope[:fade_len] = np.linspace(0, 1, fade_len)
    envelope[-fade_len:] = np.linspace(1, 0, fade_len)

    wave = np.sin(2 * np.pi * frequency * t) * envelope * volume
    stereo = np.column_stack([wave, wave])
    audio = (stereo * 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.ascontiguousarray(audio))


class AudioAlertManager:
    """Plays warning beeps and emergency alarm tones on background threads
    so the video loop is never blocked waiting on audio."""

    def __init__(self):
        pygame.mixer.pre_init(frequency=config.SAMPLE_RATE, channels=2)
        try:
            pygame.mixer.init()
            self._audio_available = True
        except pygame.error:
            # No audio device present (e.g. headless server). Fail soft:
            # the app keeps working, it just won't make sound.
            self._audio_available = False
            print("[AudioAlertManager] No audio device found - sound alerts disabled.")
            return

        self._warning_sound = _make_tone(config.WARNING_BEEP_FREQ, config.WARNING_BEEP_DURATION)
        self._emergency_sound = _make_tone(config.EMERGENCY_ALARM_FREQ, config.EMERGENCY_ALARM_DURATION, volume=0.8)

        self._warning_channel = pygame.mixer.Channel(0)
        self._emergency_channel = pygame.mixer.Channel(1)

        self._warning_thread = None
        self._warning_stop_event = threading.Event()

    # ------------------------------------------------------------------
    # Warning stage: periodic beep, not continuous
    # ------------------------------------------------------------------
    def start_warning(self):
        if not self._audio_available:
            return
        if self._warning_thread and self._warning_thread.is_alive():
            return  # already beeping

        self._warning_stop_event.clear()

        def _loop():
            while not self._warning_stop_event.is_set():
                self._warning_channel.play(self._warning_sound)
                self._warning_stop_event.wait(config.WARNING_BEEP_INTERVAL)

        self._warning_thread = threading.Thread(target=_loop, daemon=True)
        self._warning_thread.start()

    def stop_warning(self):
        if not self._audio_available:
            return
        self._warning_stop_event.set()
        self._warning_channel.stop()

    # ------------------------------------------------------------------
    # Emergency stage: loud continuous alarm
    # ------------------------------------------------------------------
    def start_emergency(self):
        if not self._audio_available:
            return
        if not self._emergency_channel.get_busy():
            self._emergency_channel.play(self._emergency_sound, loops=-1)

    def stop_emergency(self):
        if not self._audio_available:
            return
        self._emergency_channel.stop()

    def stop_all(self):
        self.stop_warning()
        self.stop_emergency()
