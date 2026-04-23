"""
wearable_monitor.py
────────────────────────────────────────────────────────────────
Heart Rhythm Monitor — Wearable Device Client
Reads from a BLE/serial wearable sensor, analyzes heart rhythm,
and uploads a snapshot to a REST dashboard API every hour.

Dependencies:  pip install -r requirements.txt

Hardware swap guide
  BLE:    replace MockHeartSensor with bleak.BleakClient
  Serial: replace MockHeartSensor with serial.Serial (pyserial)
────────────────────────────────────────────────────────────────
"""

import time
import json
import uuid
import logging
import schedule
import requests
import numpy as np
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
from typing import Optional

from config import Config

# ─── Logging ──────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════
# 1. DATA CLASSES
# ═══════════════════════════════════════════════════════════════

@dataclass
class HeartReading:
    device_id:        str
    timestamp_utc:    str
    bpm:              float
    hrv_ms:           float
    rr_intervals_ms:  list
    rhythm_label:     str    # Normal | Bradycardia | Tachycardia | Irregular
    confidence:       float  # 0.0 – 1.0
    battery_pct:      int
    signal_quality:   str    # Excellent | Good | Poor


# ═══════════════════════════════════════════════════════════════
# 2. MOCK SENSOR  (swap with real hardware driver)
# ═══════════════════════════════════════════════════════════════

class MockHeartSensor:
    """
    Simulates a BLE heart-rate / ECG wearable.
    Replace read_rr_intervals() with your actual hardware call.
    """

    def connect(self) -> bool:
        log.info("Connecting to wearable sensor…")
        time.sleep(0.5)
        log.info("Sensor connected ✓")
        return True

    def disconnect(self):
        log.info("Sensor disconnected.")

    def read_rr_intervals(self, duration_s: int = 30) -> list:
        log.info(f"Capturing ECG for {duration_s}s…")
        time.sleep(0.3)
        base_rr   = 857.0
        n_beats   = int(duration_s * 1000 / base_rr)
        variation = np.random.normal(0, 25, n_beats)
        rr        = np.clip(base_rr + variation, 400, 1500).tolist()
        return rr

    def battery_percent(self) -> int:
        return np.random.randint(72, 100)

    def signal_quality(self) -> str:
        return np.random.choice(
            ["Excellent", "Good", "Good", "Poor"],
            p=[0.5, 0.35, 0.10, 0.05]
        )


# ═══════════════════════════════════════════════════════════════
# 3. RHYTHM ANALYZER
# ═══════════════════════════════════════════════════════════════

class RhythmAnalyzer:

    @staticmethod
    def bpm(rr_intervals: list) -> float:
        return round(60_000.0 / np.mean(rr_intervals), 1)

    @staticmethod
    def hrv_rmssd(rr_intervals: list) -> float:
        diffs = np.diff(rr_intervals)
        return round(float(np.sqrt(np.mean(diffs ** 2))), 2)

    @staticmethod
    def classify(bpm: float, rr_intervals: list) -> tuple:
        cv = np.std(rr_intervals) / np.mean(rr_intervals)
        if cv > 0.20:
            return "Irregular", round(0.65 + min(cv - 0.20, 0.30), 2)
        elif bpm < 60:
            return "Bradycardia", 0.90
        elif bpm > 100:
            return "Tachycardia", 0.90
        else:
            return "Normal", round(0.92 - cv, 2)

    def analyze(self, rr_intervals: list) -> tuple:
        hr    = self.bpm(rr_intervals)
        hrv   = self.hrv_rmssd(rr_intervals)
        label, conf = self.classify(hr, rr_intervals)
        return hr, hrv, label, conf


# ═══════════════════════════════════════════════════════════════
# 4. DASHBOARD UPLOADER
# ═══════════════════════════════════════════════════════════════

class DashboardUploader:

    def __init__(self, api_url: str, api_key: str, device_id: str):
        self.api_url = api_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type":  "application/json",
            "X-Device-ID":   device_id,
        })

    def upload(self, reading: HeartReading, retries: int = 3) -> bool:
        payload = asdict(reading)
        payload["rr_intervals_ms"] = reading.rr_intervals_ms[:20]

        for attempt in range(1, retries + 1):
            try:
                resp = self.session.post(
                    self.api_url,
                    data=json.dumps(payload),
                    timeout=10,
                )
                if resp.status_code in (200, 201, 202):
                    log.info(f"Upload successful (HTTP {resp.status_code}) ✓")
                    return True
                log.warning(f"Attempt {attempt}: HTTP {resp.status_code}")
            except requests.exceptions.ConnectionError:
                log.warning(f"Attempt {attempt}: No internet connection.")
            except requests.exceptions.Timeout:
                log.warning(f"Attempt {attempt}: Request timed out.")
            except Exception as exc:
                log.error(f"Attempt {attempt}: {exc}")
            time.sleep(2 ** attempt)

        log.error("All upload attempts failed. Saving to offline queue.")
        self._save_locally(payload)
        return False

    @staticmethod
    def _save_locally(payload: dict):
        with open("offline_queue.jsonl", "a") as f:
            f.write(json.dumps(payload) + "\n")

    def retry_offline_queue(self):
        """Re-upload readings saved while offline."""
        import os
        path = "offline_queue.jsonl"
        if not os.path.exists(path):
            return
        with open(path) as f:
            lines = f.readlines()
        if not lines:
            return
        succeeded = []
        for i, line in enumerate(lines):
            payload = json.loads(line)
            try:
                resp = self.session.post(self.api_url, data=json.dumps(payload), timeout=10)
                if resp.status_code in (200, 201, 202):
                    succeeded.append(i)
            except Exception:
                pass
        remaining = [l for i, l in enumerate(lines) if i not in succeeded]
        with open(path, "w") as f:
            f.writelines(remaining)
        log.info(f"Offline queue: {len(succeeded)} retried, {len(remaining)} remaining.")


# ═══════════════════════════════════════════════════════════════
# 5. MAIN LOOP
# ═══════════════════════════════════════════════════════════════

DEVICE_ID = str(uuid.uuid4())

def run_measurement():
    log.info("━" * 55)
    log.info("Starting scheduled heart rhythm measurement…")

    sensor   = MockHeartSensor()
    analyzer = RhythmAnalyzer()
    uploader = DashboardUploader(Config.DASHBOARD_API_URL, Config.API_KEY, DEVICE_ID)

    try:
        if not sensor.connect():
            log.error("Could not connect to sensor. Skipping cycle.")
            return

        rr = sensor.read_rr_intervals(Config.SAMPLE_DURATION_S)
        bpm, hrv, label, conf = analyzer.analyze(rr)

        reading = HeartReading(
            device_id       = DEVICE_ID,
            timestamp_utc   = datetime.now(timezone.utc).isoformat(),
            bpm             = bpm,
            hrv_ms          = hrv,
            rr_intervals_ms = rr,
            rhythm_label    = label,
            confidence      = conf,
            battery_pct     = sensor.battery_percent(),
            signal_quality  = sensor.signal_quality(),
        )

        log.info(
            f"❤  BPM={bpm}  HRV={hrv}ms  "
            f"Rhythm={label} ({conf*100:.0f}%)  "
            f"Battery={reading.battery_pct}%  Signal={reading.signal_quality}"
        )

        uploader.upload(reading)
        uploader.retry_offline_queue()

    except Exception as exc:
        log.exception(f"Measurement failed: {exc}")
    finally:
        sensor.disconnect()


def main():
    log.info("═" * 55)
    log.info(" Heart Rhythm Monitor")
    log.info(f" Device ID : {DEVICE_ID}")
    log.info(f" Interval  : every {Config.UPLOAD_INTERVAL_H}h")
    log.info(f" Endpoint  : {Config.DASHBOARD_API_URL}")
    log.info("═" * 55)

    run_measurement()
    schedule.every(Config.UPLOAD_INTERVAL_H).hours.do(run_measurement)

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
