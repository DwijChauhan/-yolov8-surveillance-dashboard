"""SQLite-backed detection logging for the surveillance app."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sqlite3
from threading import Lock

import config


_DB_LOCK = Lock()


def _db_path():
    return Path(config.DETECTIONS_DB_FILE)


def _ensure_database():
    db_path = _db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS detection_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                object_class TEXT NOT NULL,
                tracking_id INTEGER,
                confidence REAL NOT NULL,
                use_case TEXT,
                x1 INTEGER,
                y1 INTEGER,
                x2 INTEGER,
                y2 INTEGER
            )
            """
        )
        connection.commit()


def _timestamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _iou(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b

    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    inter_w = max(0, inter_x2 - inter_x1)
    inter_h = max(0, inter_y2 - inter_y1)
    intersection = inter_w * inter_h
    if intersection == 0:
        return 0.0

    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    denominator = max(area_a + area_b - intersection, 1)
    return intersection / denominator


def _normalize_tracked_outputs(tracked_outputs):
    normalized = []
    if tracked_outputs is None:
        return normalized

    for tracked in tracked_outputs:
        if isinstance(tracked, dict):
            normalized.append(
                {
                    "box": [int(value) for value in tracked["box"]],
                    "tracking_id": int(tracked["tracking_id"]),
                    "class_id": int(tracked["class_id"]),
                }
            )
            continue

        if len(tracked) < 6:
            continue
        normalized.append(
            {
                "box": [int(tracked[0]), int(tracked[1]), int(tracked[2]), int(tracked[3])],
                "tracking_id": int(tracked[4]),
                "class_id": int(tracked[5]),
            }
        )
    return normalized


def _assign_tracking_ids(detections, tracked_outputs):
    assignments = [None] * len(detections)
    if not tracked_outputs:
        return assignments

    used_track_indices = set()
    for detection_index, detection in enumerate(detections):
        best_index = None
        best_iou = 0.0
        for track_index, tracked in enumerate(tracked_outputs):
            if track_index in used_track_indices:
                continue
            if int(tracked["class_id"]) != int(detection["class_id"]):
                continue
            overlap = _iou(detection["box"], tracked["box"])
            if overlap > best_iou:
                best_iou = overlap
                best_index = track_index

        if best_index is not None and best_iou > 0:
            assignments[detection_index] = tracked_outputs[best_index]["tracking_id"]
            used_track_indices.add(best_index)

    return assignments


def log_detections(detections, tracked_outputs=None, use_case=None):
    if not config.ENABLE_DETECTION_LOGGING or not detections:
        return 0

    _ensure_database()
    normalized_tracks = _normalize_tracked_outputs(tracked_outputs)
    tracking_ids = _assign_tracking_ids(detections, normalized_tracks)
    timestamp = _timestamp()
    records = [
        (
            timestamp,
            detection["class_name"],
            tracking_ids[index],
            float(detection["confidence"]),
            use_case or config.ACTIVE_USE_CASE,
            int(detection["box"][0]),
            int(detection["box"][1]),
            int(detection["box"][2]),
            int(detection["box"][3]),
        )
        for index, detection in enumerate(detections)
    ]

    with _DB_LOCK:
        with sqlite3.connect(_db_path()) as connection:
            connection.executemany(
                """
                INSERT INTO detection_logs (
                    timestamp,
                    object_class,
                    tracking_id,
                    confidence,
                    use_case,
                    x1,
                    y1,
                    x2,
                    y2
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                records,
            )
            connection.commit()
    return len(records)


def fetch_recent_detections(limit=20):
    _ensure_database()
    with sqlite3.connect(_db_path()) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT timestamp, object_class, tracking_id, confidence, use_case, x1, y1, x2, y2
            FROM detection_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    return [dict(row) for row in rows]
