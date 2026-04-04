"""Frame processing pipeline for the smart surveillance dashboard."""

from __future__ import annotations

from collections import deque
from time import perf_counter

import cv2
import numpy as np

import config
from surveillance.alerts import emit_alert_if_needed
from surveillance.detection import (
    build_detection_rows,
    build_frame_analytics,
    extract_available_class_names,
    helmet_status_label,
    is_negative_helmet_label,
    is_positive_helmet_label,
)
from surveillance.storage import log_detections
from surveillance.tracking import DeepSortTracker, MovementHeatmap


class SurveillanceProcessor:
    """Runs detection, tracking, analytics, logging, alerts, and annotation per frame."""

    def __init__(self, model, conf, helmet_model=None):
        self.model = model
        self.conf = conf
        self.helmet_model = helmet_model
        self.tracker = DeepSortTracker()
        self.heatmap = MovementHeatmap()
        self.incident_frames = deque(maxlen=config.INCIDENT_CLIP_MAX_FRAMES)
        self.last_frame_end_ts = None

    def reset(self):
        config.reset_runtime_state()
        self.tracker.reset()
        self.heatmap.reset()
        self.incident_frames.clear()
        self.last_frame_end_ts = None

    def process_frame(self, frame):
        frame_start = perf_counter()
        results = self.model.predict(frame, conf=self.conf, verbose=False)
        result = results[0]

        primary_detections = build_detection_rows(result)
        detections, available_names, helmet_detections = self._merge_helmet_detections(frame, result, primary_detections)
        tracks = self.tracker.update(primary_detections, frame)
        analytics = build_frame_analytics(detections, tracks, frame.shape[:2], available_class_names=available_names)
        analytics["tracked_objects"] = len(tracks)

        self.heatmap.update(tracks, frame.shape[:2])

        annotated = frame.copy() if config.ACTIVE_USE_CASE == "Helmet Detection System" else result.plot()
        if helmet_detections:
            annotated = self._draw_secondary_detection_boxes(annotated, helmet_detections)
        if config.SHOW_HEATMAP_OVERLAY:
            annotated = self.heatmap.overlay(annotated)

        log_detections(detections, tracked_outputs=tracks, use_case=config.ACTIVE_USE_CASE)
        processing_ms = (perf_counter() - frame_start) * 1000
        fps = self._calculate_fps(finalize=True)
        annotated = self.tracker.annotate_frame(annotated, tracks, fps=fps)
        annotated = self._draw_surveillance_overlay(annotated, analytics, fps)
        self._update_runtime_state(analytics, fps, processing_ms, tracks)
        self.incident_frames.append(annotated.copy())
        emit_alert_if_needed(
            snapshot_frame=annotated,
            incident_frames=list(self.incident_frames),
            incident_fps=fps or config.INCIDENT_CLIP_FPS,
        )
        return annotated, result

    def _merge_helmet_detections(self, frame, primary_result, primary_detections):
        available_names = set(extract_available_class_names(primary_result.names))
        helmet_detections = []
        combined = list(primary_detections)

        if config.ACTIVE_USE_CASE != "Helmet Detection System" or self.helmet_model is None:
            return combined, available_names, helmet_detections

        helmet_results = self.helmet_model.predict(frame, conf=self.conf, verbose=False)
        helmet_result = helmet_results[0]
        available_names.update(extract_available_class_names(helmet_result.names))
        helmet_detections = [
            detection
            for detection in build_detection_rows(helmet_result)
            if is_positive_helmet_label(detection["class_name"]) or is_negative_helmet_label(detection["class_name"])
        ]
        combined.extend(helmet_detections)
        return combined, available_names, helmet_detections

    def _draw_secondary_detection_boxes(self, frame, detections):
        for detection in detections:
            x1, y1, x2, y2 = detection["box"]
            label = f"{detection['class_name']} {detection['confidence']:.2f}"
            color = (0, 80, 255) if is_negative_helmet_label(detection["class_name"]) else (255, 196, 0)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                frame,
                label,
                (x1, max(22, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2,
                cv2.LINE_AA,
            )
        return frame

    def _calculate_fps(self, finalize=False):
        current_ts = perf_counter()
        fps = 0.0
        if self.last_frame_end_ts is not None:
            delta = current_ts - self.last_frame_end_ts
            if delta > 0:
                fps = 1.0 / delta
        if finalize:
            self.last_frame_end_ts = current_ts
        return fps

    def _update_runtime_state(self, analytics, fps, processing_ms, tracks):
        heatmap_image = self.heatmap.render_image()
        analytics["tracked_objects"] = len(tracks)
        analytics["fps"] = fps
        config.FRAME_ANALYTICS = analytics
        config.ALERT_STATE = {
            "active": analytics["alert_active"],
            "message": analytics["message"],
            "use_case": analytics["use_case"],
            "people_count": analytics["people_count"],
            "threshold": analytics["threshold"],
            "total_detections": analytics["total_detections"],
            "class_counts": analytics["class_counts"],
            "zone_hits": analytics["zone_hits"],
            "violations": analytics["violations"],
            "support_warning": analytics["support_warning"],
            "zone_points": analytics["zone_points"],
            "alert_boxes": analytics["alert_boxes"],
            "helmet_status_counts": analytics.get("helmet_status_counts", {}),
            "helmet_status_boxes": analytics.get("helmet_status_boxes", []),
            "fps": fps,
            "tracked_objects": len(tracks),
        }

        dashboard = config.DASHBOARD_ANALYTICS
        dashboard["frames_processed"] += 1
        dashboard["total_objects_detected"] += analytics["total_detections"]
        dashboard["violations_count"] += analytics["violations"]
        dashboard["fps"] = fps
        dashboard["frame_processing_ms"] = processing_ms
        dashboard["latest_heatmap"] = heatmap_image
        dashboard.setdefault("unique_tracking_ids", set()).update(track["tracking_id"] for track in tracks)

        for class_name, count in analytics["class_counts"].items():
            dashboard["object_frequency"][class_name] = dashboard["object_frequency"].get(class_name, 0) + count

        dashboard["detection_trend"].append(
            {
                "frame": dashboard["frames_processed"],
                "detections": analytics["total_detections"],
                "violations": analytics["violations"],
            }
        )
        dashboard["detection_trend"] = dashboard["detection_trend"][-config.MAX_ANALYTICS_HISTORY:]

    def _draw_surveillance_overlay(self, frame, analytics, fps):
        zone_points = analytics.get("zone_points") or []
        if zone_points:
            contour = np.array(zone_points, dtype=np.int32)
            cv2.polylines(frame, [contour], isClosed=True, color=(0, 255, 255), thickness=2)
            label_point = tuple(zone_points[0])
            cv2.putText(
                frame,
                "Restricted Zone",
                (label_point[0], max(24, label_point[1] - 12)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 255),
                2,
                cv2.LINE_AA,
            )

        if config.ACTIVE_USE_CASE == "Helmet Detection System":
            self._draw_helmet_status_boxes(frame, analytics.get("helmet_status_boxes", []))
        else:
            for box in analytics.get("alert_boxes", []):
                x1, y1, x2, y2 = [int(value) for value in box]
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)

        self._draw_banner(frame, analytics, fps)
        return frame

    def _draw_helmet_status_boxes(self, frame, helmet_status_boxes):
        colors = {
            "with_helmet": (46, 162, 112),
            "without_helmet": (0, 80, 255),
            "unknown": (148, 163, 184),
        }
        for item in helmet_status_boxes:
            x1, y1, x2, y2 = [int(value) for value in item["box"]]
            status = item.get("status", "unknown")
            color = colors.get(status, colors["unknown"])
            label = item.get("label", helmet_status_label(status))
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
            cv2.putText(
                frame,
                label,
                (x1, max(22, y1 - 12)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
                cv2.LINE_AA,
            )

    def _draw_banner(self, frame, analytics, fps):
        banner_color = (0, 0, 255) if analytics["alert_active"] else (46, 162, 112)
        height, width = frame.shape[:2]
        banner_height = min(112, max(76, height // 7))
        cv2.rectangle(frame, (0, 0), (width, banner_height), banner_color, -1)
        cv2.putText(frame, config.APP_TITLE, (16, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        summary = ""
        if config.ACTIVE_USE_CASE == "Helmet Detection System":
            counts = analytics.get("helmet_status_counts", {})
            summary = (
                f" | With Helmet: {counts.get('with_helmet', 0)}"
                f" | Without Helmet: {counts.get('without_helmet', 0)}"
                f" | Unknown: {counts.get('unknown', 0)}"
            )
        cv2.putText(
            frame,
            (
                f"Use Case: {config.ACTIVE_USE_CASE} | Detections: {analytics['total_detections']} | "
                f"Tracks: {analytics.get('tracked_objects', 0)} | FPS: {fps:.1f}{summary}"
            )[:150],
            (16, 54),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            analytics["message"][:110],
            (16, 82),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
