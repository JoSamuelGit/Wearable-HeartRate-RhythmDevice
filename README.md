# Heart Rhythm Monitor

A Python-based wearable IoT system that captures heart rhythm every hour, analyzes it for arrhythmias, and uploads the data to a live web dashboard.

---

## Features

- **Hourly ECG capture** from a BLE or serial wearable sensor
- **Rhythm classification** — Normal, Bradycardia, Tachycardia, Irregular
- **HRV analysis** using RMSSD (root-mean-square of successive differences)
- **Automatic upload** to a REST API with retry + offline queue
- **Live dashboard** — real-time ECG trace, 24-hour BPM trend, upload history
- **GitHub Actions CI** — runs pytest on every push

---

## Project structure

```
heart-rhythm-monitor/
├── src/
│   ├── wearable_monitor.py   # device client — sensor → analyzer → uploader
│   └── config.py             # all settings (env-var driven)
├── dashboard/
│   ├── index.html            # live dashboard UI
│   ├── styles.css            # styling (dark-mode aware)
│   └── dashboard.js          # Chart.js charts + real-time updates
├── tests/
│   └── test_analyzer.py      # pytest unit tests
├── .github/
│   └── workflows/ci.yml      # GitHub Actions CI
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Quick start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/heart-rhythm-monitor.git
cd heart-rhythm-monitor
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# edit .env and set DASHBOARD_API_URL and API_KEY
```

Or export environment variables directly:

```bash
export DASHBOARD_API_URL=https://your-api.example.com/api/heartdata
export API_KEY=your-secret-key
```

### 3. Run the device client

```bash
cd src
python wearable_monitor.py
```

The script runs a measurement immediately, then repeats every hour.

### 4. Open the dashboard

Open `dashboard/index.html` in a browser. For real data, update the `updateMetrics()` function in `dashboard.js` to connect to your WebSocket or polling endpoint.

---

## Configuration reference

| Variable | Default | Description |
|---|---|---|
| `DASHBOARD_API_URL` | — | REST endpoint to POST readings |
| `API_KEY` | — | Bearer token for the API |
| `SAMPLE_DURATION_S` | `30` | Seconds of ECG to capture per reading |
| `UPLOAD_INTERVAL_H` | `1` | Hours between uploads |
| `LOG_FILE` | `heart_monitor.log` | Log file path |

---

## Connecting real hardware

### BLE wearable (e.g. Polar H10, Garmin)

```bash
pip install bleak
```

Replace `MockHeartSensor.read_rr_intervals()` with:

```python
import asyncio
from bleak import BleakClient

DEVICE_ADDRESS = "XX:XX:XX:XX:XX:XX"   # your device MAC

async def read_ble():
    rr = []
    async with BleakClient(DEVICE_ADDRESS) as client:
        # subscribe to Heart Rate Measurement characteristic (0x2A37)
        await client.start_notify("00002a37-0000-1000-8000-00805f9b34fb",
                                  lambda _, data: rr.extend(parse_rr(data)))
        await asyncio.sleep(30)
    return rr
```

### Serial / USB ECG module

```bash
pip install pyserial
```

```python
import serial

ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
rr = []
# read lines and parse R-R values from your module's protocol
```

---

## API payload

Each upload is a JSON object:

```json
{
  "device_id": "uuid-...",
  "timestamp_utc": "2025-04-23T14:00:00+00:00",
  "bpm": 72.4,
  "hrv_ms": 38.2,
  "rr_intervals_ms": [854, 861, 849, "..."],
  "rhythm_label": "Normal",
  "confidence": 0.91,
  "battery_pct": 87,
  "signal_quality": "Excellent"
}
```

---

## Running tests

```bash
pytest tests/ -v
```

---

## License

MIT
