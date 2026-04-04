#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Shared configuration and runtime state for the surveillance dashboard."""

from pathlib import Path
import os
import sys

file_path = Path(__file__).resolve()
root_path = file_path.parent

if str(root_path) not in sys.path:
    sys.path.append(str(root_path))

ROOT = root_path

SOURCES_LIST = ["Image", "Video", "Webcam"]

APP_TITLE = "Smart AI Surveillance System with Real-Time Alerts and Analytics"
APP_SUBTITLE = "Production-style monitoring with YOLOv8, DeepSORT, live alerts, logging, and analytics."

USE_CASE_OPTIONS = [
    "People Counting with Limit",
    "Intrusion Detection System",
    "Helmet Detection System",
]
ACTIVE_USE_CASE = USE_CASE_OPTIONS[0]

DETECTION_MODEL_DIR = ROOT / "weights" / "detection"
DETECTION_MODEL_LIST = [
    "yolov8n.pt",
    "yolov8s.pt",
    "yolov8m.pt",
    "yolov8l.pt",
    "yolov8x.pt",
]
DEFAULT_MODEL = DETECTION_MODEL_LIST[0]
DEFAULT_HELMET_MODEL_NAME = "helmet.pt"
DEFAULT_HELMET_MODEL_PATH = DETECTION_MODEL_DIR / DEFAULT_HELMET_MODEL_NAME
HELMET_MODEL_PATH = str(DEFAULT_HELMET_MODEL_PATH)

PERSON_CLASS_NAME = "person"
DEFAULT_PEOPLE_LIMIT = 5
PEOPLE_LIMIT_THRESHOLD = DEFAULT_PEOPLE_LIMIT
HELMET_CLASS_NAMES = ["helmet", "hardhat"]

ZONE_SHAPE_OPTIONS = ["Rectangle", "Polygon"]
ZONE_SHAPE = ZONE_SHAPE_OPTIONS[0]
DEFAULT_INTRUSION_ZONE = {
    "x1_pct": 25,
    "y1_pct": 20,
    "x2_pct": 75,
    "y2_pct": 80,
}
INTRUSION_ZONE = DEFAULT_INTRUSION_ZONE.copy()
DEFAULT_ZONE_POLYGON_PERCENTAGES = [(25, 20), (75, 20), (75, 80), (25, 80)]
ZONE_POLYGON_PERCENTAGES = list(DEFAULT_ZONE_POLYGON_PERCENTAGES)
ZONE_POLYGON_TEXT = "25,20\n75,20\n75,80\n25,80"

COUNTING_LINE = {
    "x1_pct": 8,
    "y1_pct": 68,
    "x2_pct": 92,
    "y2_pct": 68,
}

ALERT_LOG_DIR = ROOT / "alerts"
ALERT_LOG_FILE = ALERT_LOG_DIR / "alerts.jsonl"
ALERT_COOLDOWN_SECONDS = 10
MAX_RECENT_ALERTS = 10
ENABLE_SOUND_ALERT = False
ENABLE_EMAIL_ALERT = False
INCIDENTS_DIR = ROOT / "incidents"
INCIDENT_SNAPSHOTS_DIR = INCIDENTS_DIR / "snapshots"
INCIDENT_CLIPS_DIR = INCIDENTS_DIR / "clips"
ENABLE_INCIDENT_SNAPSHOTS = True
ENABLE_INCIDENT_CLIPS = True
INCIDENT_CLIP_MAX_FRAMES = 24
INCIDENT_CLIP_FPS = 8.0

LOGGING_DIR = ROOT / "logs"
DETECTIONS_DB_FILE = LOGGING_DIR / "detections.db"
ENABLE_DETECTION_LOGGING = True

FRAME_SKIP = 1
MAX_ANALYTICS_HISTORY = 60
SHOW_HEATMAP_OVERLAY = True
HEATMAP_OPACITY = 0.30
HEATMAP_POINT_RADIUS = 18
HEATMAP_BLUR_SIZE = 35

SMTP_HOST = os.getenv("SURVEILLANCE_SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SURVEILLANCE_SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SURVEILLANCE_SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SURVEILLANCE_SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SURVEILLANCE_SMTP_FROM", "")
SMTP_TO_EMAIL = os.getenv("SURVEILLANCE_SMTP_TO", "")
SMTP_USE_TLS = os.getenv("SURVEILLANCE_SMTP_USE_TLS", "true").lower() != "false"

OBJECT_COUNTER = None
OBJECT_COUNTER1 = None
FRAME_ANALYTICS = None
DASHBOARD_ANALYTICS = None
RECENT_ALERTS = []
LAST_ALERT_SIGNATURE = None
LAST_ALERT_TS = None


def _default_alert_state():
    return {
        "active": False,
        "message": "Monitoring the current surveillance feed.",
        "use_case": ACTIVE_USE_CASE,
        "people_count": 0,
        "threshold": PEOPLE_LIMIT_THRESHOLD,
        "total_detections": 0,
        "class_counts": {},
        "zone_hits": 0,
        "violations": 0,
        "support_warning": None,
        "zone_points": [],
        "alert_boxes": [],
        "helmet_status_counts": {},
        "helmet_status_boxes": [],
        "fps": 0.0,
        "tracked_objects": 0,
    }


def _default_dashboard_analytics():
    return {
        "frames_processed": 0,
        "total_objects_detected": 0,
        "violations_count": 0,
        "object_frequency": {},
        "detection_trend": [],
        "fps": 0.0,
        "frame_processing_ms": 0.0,
        "unique_tracking_ids": set(),
        "latest_heatmap": None,
    }


ALERT_STATE = _default_alert_state()
DASHBOARD_ANALYTICS = _default_dashboard_analytics()


def reset_runtime_state():
    global OBJECT_COUNTER, OBJECT_COUNTER1, FRAME_ANALYTICS, ALERT_STATE
    global DASHBOARD_ANALYTICS
    global RECENT_ALERTS, LAST_ALERT_SIGNATURE, LAST_ALERT_TS

    OBJECT_COUNTER = None
    OBJECT_COUNTER1 = None
    FRAME_ANALYTICS = None
    ALERT_STATE = _default_alert_state()
    DASHBOARD_ANALYTICS = _default_dashboard_analytics()
    RECENT_ALERTS = []
    LAST_ALERT_SIGNATURE = None
    LAST_ALERT_TS = None
