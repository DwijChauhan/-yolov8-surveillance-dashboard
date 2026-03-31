# Smart AI Surveillance System with Real-Time Alerts and Analytics

This project upgrades the original YOLOv8 + DeepSORT + Streamlit demo into a more production-oriented surveillance workflow with real-time alerts, persistent detection logging, analytics, zone monitoring, and movement heatmaps.

## Overview

The repository still keeps the original strengths:

- YOLOv8 object detection
- DeepSORT tracking
- Streamlit interface
- Line-based object counting

It now extends them into a smarter surveillance dashboard for operational monitoring use cases such as:

- People counting with threshold alerts
- Intrusion detection inside configurable zones
- Helmet-compliance monitoring when the model supports helmet classes
- Real-time alerting with cooldown protection
- Persistent SQLite detection logging
- Analytics panels with charts and recent detection history
- Movement heatmap generation from tracked object paths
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
  End-to-end frame pipeline for detection, tracking, alerts, logging, and overlays
- `surveillance/detection/analytics.py`
  Use-case logic for people counting, intrusion detection, and helmet logic
- `surveillance/tracking/deepsort_tracker.py`
  DeepSORT tracking, trajectories, line counting, and track overlays
- `surveillance/tracking/heatmap.py`
  Movement heatmap generation
- `surveillance/alerts/manager.py`
  Alert logging plus optional sound and email delivery
- `surveillance/storage/detection_logger.py`
  SQLite detection persistence
- `surveillance/ui/dashboard.py`
  Sidebar controls, alert panel, analytics panel, and charts

## Mandatory Use Case Implemented

### People Counting with Limit

This is the primary fully implemented real-world workflow.

- The system counts detected people in each frame
- A configurable threshold is set from the sidebar
- If the live count exceeds the threshold, an alert is triggered
- The UI highlights the alert, logs the event, and increments violation analytics

Additional supported workflows:

- Intrusion detection with rectangle or polygon zone selection
- Helmet detection when the loaded model contains `helmet` or `hardhat` classes

## Alerting

The dashboard now supports:

- Streamlit alert messages in real time
- Timestamped alert logging in `alerts/alerts.jsonl`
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

The Streamlit UI now includes:

- Live video feed
- Alerts panel
- Analytics panel
- Object frequency chart
- Detection trend chart
- Recent detection table
- Movement heatmap preview

## Zone-Based Detection

The system supports two zone modes from the sidebar:

- Rectangle zone using percentage sliders
- Polygon zone using percentage coordinate points

For intrusion monitoring, if an object center enters the selected zone, an alert is triggered and the violating object is highlighted.

## Heatmap Generation

Tracked object centers are accumulated over time to create a density map. The heatmap can be:

- shown as a standalone preview in the analytics panel
- overlaid on the live surveillance frame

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

### 3. Download YOLO weights

Create:

```text
weights/detection/
```

Place one or more of these files inside it:

- `yolov8n.pt`
- `yolov8s.pt`
- `yolov8m.pt`
- `yolov8l.pt`
- `yolov8x.pt`

The nano model is recommended for real-time monitoring with lower lag.

### 4. Run the app

```bash
streamlit run app.py
```

## Demo Flow

1. Select a YOLOv8 model from the sidebar.
2. Choose a surveillance use case.
3. Configure people threshold or restricted zone settings.
4. Upload an image or video, or start webcam mode.
5. Watch alerts, analytics, tracks, counts, and the movement heatmap update in real time.

## Screenshots

Existing demo screenshot from the original project:

![YOLOv8 DeepSort Streamlit Counting](images/YOLOv8-DeepSort-Streamlit-Counting.jpg)

## Notes

- Helmet monitoring requires a custom model that includes helmet-related class labels.
- Email alerting depends on valid SMTP credentials.
- Webcam mode is best used with lightweight weights such as `yolov8n.pt`.

## Acknowledgement

- https://github.com/ultralytics/ultralytics
- https://github.com/streamlit/streamlit
- https://github.com/ZQPei/deep_sort_pytorch
- https://github.com/JackDance/YOLOv8-streamlit-app
- https://github.com/MuhammadMoinFaisal/YOLOv8-DeepSORT-Object-Tracking
