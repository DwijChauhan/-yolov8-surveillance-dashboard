# Smart AI Surveillance System with Real-Time Alerts and Analytics

This project upgrades the original YOLOv8 + DeepSORT + Streamlit demo into a more production-oriented surveillance workflow with real-time alerts, persistent detection logging, analytics, zone monitoring, movement heatmaps, and incident capture.

## Overview

The repository still keeps the original strengths:

- YOLOv8 object detection
- DeepSORT tracking
- Streamlit interface
- Line-based object counting

It now extends them into a smarter surveillance dashboard for operational monitoring use cases such as:

- People counting with threshold alerts
- Intrusion detection inside configurable zones
- Helmet-compliance monitoring with dedicated helmet models
- Real-time alerting with cooldown protection
- Persistent SQLite detection logging
- Analytics panels with charts and recent detection history
- Movement heatmap generation from tracked object paths
- Incident snapshot and clip capture on alerts
- FPS visibility and frame-skipping controls for smoother live processing

## Before vs After

### Original project

- Basic Streamlit UI
- YOLOv8 detection
- DeepSORT tracking
- Object counting

### Upgraded system

- Production-style surveillance dashboard layout
- Alert panel with live incident messages
- Analytics panel with object frequency and trend charts
- SQLite-backed detection audit log
- Timestamped alert log
- Restricted-zone rectangle or polygon configuration
- Heatmap visualization for movement density
- Optional sound and SMTP email alerts
- Alert snapshot and short incident clip saving
- Lower-latency controls such as `yolov8n` recommendation and frame skipping

## Architecture

The existing codebase was extended, not rebuilt from scratch.

- `app.py`
  Main Streamlit entrypoint
- `utils.py`
  Source ingestion for image, video, and webcam
- `config.py`
  Shared app configuration and runtime state
- `surveillance/processor.py`
  End-to-end frame pipeline for detection, tracking, alerts, logging, overlays, and incident capture
- `surveillance/detection/analytics.py`
  Use-case logic for people counting, intrusion detection, and helmet status classification
- `surveillance/tracking/deepsort_tracker.py`
  DeepSORT tracking, trajectories, line counting, and track overlays
- `surveillance/tracking/heatmap.py`
  Movement heatmap generation
- `surveillance/alerts/manager.py`
  Alert logging, incident artifact saving, and optional sound/email delivery
- `surveillance/storage/detection_logger.py`
  SQLite detection persistence
- `surveillance/ui/dashboard.py`
  Sidebar controls, alert panel, analytics panel, charts, and latest incident preview

## Supported Workflows

### People Counting with Limit

- Counts detected people in each frame
- Triggers alerts when a configurable threshold is exceeded

### Intrusion Detection

- Supports rectangle or polygon restricted zones
- Triggers alerts when tracked objects enter the zone

### Helmet Detection

- Uses a dedicated helmet model alongside the main person detector
- Classifies people as `With Helmet`, `Without Helmet`, or `Unknown`
- Highlights likely helmet violations without forcing uncertain detections into false alerts

## Alerting

The dashboard supports:

- Streamlit alert messages in real time
- Timestamped alert logging in `alerts/alerts.jsonl`
- Incident snapshots saved in `incidents/snapshots/`
- Short incident clips saved in `incidents/clips/`
- Optional beep alert on supported systems
- Optional SMTP email notification using environment variables

SMTP environment variables:

- `SURVEILLANCE_SMTP_HOST`
- `SURVEILLANCE_SMTP_PORT`
- `SURVEILLANCE_SMTP_USERNAME`
- `SURVEILLANCE_SMTP_PASSWORD`
- `SURVEILLANCE_SMTP_FROM`
- `SURVEILLANCE_SMTP_TO`
- `SURVEILLANCE_SMTP_USE_TLS`

## Detection Logging

All detections are persisted to SQLite in `logs/detections.db`.

Each record stores:

- timestamp
- object class
- tracking ID
- confidence score
- active use case
- bounding box coordinates

## Analytics Dashboard

The Streamlit UI includes:

- Live video feed
- Alerts panel
- Analytics panel
- Object frequency chart
- Detection trend chart
- Recent detection table
- Movement heatmap preview
- Latest incident snapshot preview

## Tech Stack

- Python
- Streamlit
- YOLOv8
- DeepSORT
- OpenCV
- NumPy
- Pandas
- SQLite

## Setup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Add model weights

Create:

```text
weights/detection/
```

Place at least:

- `yolov8n.pt` for the main detector
- `helmet.pt` for helmet detection mode

The nano model is recommended for real-time monitoring with lower lag.

### 4. Run the app

```bash
python -m streamlit run app.py
```

## Demo Flow

1. Select a YOLOv8 model from the sidebar.
2. Choose a surveillance use case.
3. Configure thresholds, zone settings, or helmet model settings.
4. Upload an image or video, or start webcam mode.
5. Watch alerts, analytics, tracks, counts, incident captures, and the movement heatmap update in real time.

## Screenshots

Existing demo screenshot from the original project:

![YOLOv8 DeepSort Streamlit Counting](images/YOLOv8-DeepSort-Streamlit-Counting.jpg)

## Notes

- Helmet monitoring requires a dedicated helmet-trained model.
- Email alerting depends on valid SMTP credentials.
- Webcam mode is best used with lightweight weights such as `yolov8n.pt`.

## Acknowledgement

- https://github.com/ultralytics/ultralytics
- https://github.com/streamlit/streamlit
- https://github.com/ZQPei/deep_sort_pytorch
- https://github.com/JackDance/YOLOv8-streamlit-app
- https://github.com/MuhammadMoinFaisal/YOLOv8-DeepSORT-Object-Tracking
