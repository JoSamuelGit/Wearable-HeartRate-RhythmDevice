"""
config.py — Central configuration for Heart Rhythm Monitor
Edit these values or set the corresponding environment variables.
"""

import os


class Config:
    # ── API ───────────────────────────────────────────────────
    DASHBOARD_API_URL: str = os.getenv(
        "DASHBOARD_API_URL",
        "https://your-dashboard.example.com/api/heartdata"
    )
    API_KEY: str = os.getenv("API_KEY", "YOUR_API_KEY_HERE")

    # ── Measurement ───────────────────────────────────────────
    SAMPLE_DURATION_S: int = int(os.getenv("SAMPLE_DURATION_S", "30"))   # seconds of ECG
    UPLOAD_INTERVAL_H: int = int(os.getenv("UPLOAD_INTERVAL_H", "1"))    # hours

    # ── Logging ───────────────────────────────────────────────
    LOG_FILE: str = os.getenv("LOG_FILE", "heart_monitor.log")

    # ── Thresholds (bpm) ──────────────────────────────────────
    BRADYCARDIA_THRESHOLD: int = 60
    TACHYCARDIA_THRESHOLD: int = 100
