"""Detection parsing and surveillance use-case analytics."""

from __future__ import annotations

import cv2
import numpy as np
import torch

import config


def _normalize_label(label):
    return " ".join(str(label).strip().lower().replace("_", " ").replace("-", " ").split())


def is_positive_helmet_label(label):
    normalized = _normalize_label(label)
    negative_markers = (
        "no helmet",
        "without helmet",
        "no hardhat",
        "without hardhat",
        "helmetless",
    )
    if any(marker in normalized for marker in negative_markers):
        return False
    return "helmet" in normalized or "hardhat" in normalized or "hard hat" in normalized


def is_negative_helmet_label(label):
    normalized = _normalize_label(label)
    negative_markers = (
        "no helmet",
        "without helmet",
        "no hardhat",
        "without hardhat",
        "helmetless",
    )
    return any(marker in normalized for marker in negative_markers)


def find_supported_helmet_labels(names):
    return [str(name) for name in names if is_positive_helmet_label(name)]


def find_supported_negative_helmet_labels(names):
    return [str(name) for name in names if is_negative_helmet_label(name)]


def helmet_status_label(status):
    labels = {
        "with_helmet": "With Helmet",
        "without_helmet": "Without Helmet",
        "unknown": "Unknown",
    }
    return labels.get(status, str(status))


def _to_list(data):
    if isinstance(data, torch.Tensor):
        return data.cpu().tolist()
    return data.tolist()


def _resolve_class_name(names, class_id):
    if isinstance(names, dict):
        return str(names.get(class_id, class_id))
    if isinstance(names, list) and 0 <= class_id < len(names):
        return str(names[class_id])
    return str(class_id)


def extract_available_class_names(names):
    if isinstance(names, dict):
        return [str(value) for value in names.values()]
    if isinstance(names, list):
        return [str(value) for value in names]
    return []


def build_detection_rows(result):
    boxes = result.boxes
    if boxes is None or len(boxes) == 0:
        return []

    xyxy_values = _to_list(boxes.xyxy.int())
    cls_values = _to_list(boxes.cls.int())
    conf_values = _to_list(boxes.conf)
    detections = []
    for box, cls_idx, conf in zip(xyxy_values, cls_values, conf_values):
        class_id = int(cls_idx)
        x1, y1, x2, y2 = [int(value) for value in box]
        detections.append(
            {
                "box": [x1, y1, x2, y2],
                "class_id": class_id,
                "class_name": _resolve_class_name(result.names, class_id),
                "confidence": float(conf),
                "center": ((x1 + x2) // 2, (y1 + y2) // 2),
            }
        )
    return detections


def format_polygon_text(points):
    return "\n".join(f"{x},{y}" for x, y in points)


def parse_polygon_text(text):
    points = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            x_str, y_str = [item.strip() for item in line.split(",", 1)]
            x_val = max(0, min(100, int(float(x_str))))
            y_val = max(0, min(100, int(float(y_str))))
        except ValueError as exc:
            raise ValueError("Polygon points must use one 'x,y' pair per line.") from exc
        points.append((x_val, y_val))

    if len(points) < 3:
        raise ValueError("Polygon zones require at least three points.")
    return points


def _rectangle_zone_points(frame_shape):
    height, width = frame_shape[:2]
    zone = config.INTRUSION_ZONE
    x1 = int(width * zone["x1_pct"] / 100)
    y1 = int(height * zone["y1_pct"] / 100)
    x2 = int(width * zone["x2_pct"] / 100)
    y2 = int(height * zone["y2_pct"] / 100)
    return [
        (min(x1, x2), min(y1, y2)),
        (max(x1, x2), min(y1, y2)),
        (max(x1, x2), max(y1, y2)),
        (min(x1, x2), max(y1, y2)),
    ]


def _polygon_zone_points(frame_shape):
    height, width = frame_shape[:2]
    return [
        (int(width * x_pct / 100), int(height * y_pct / 100))
        for x_pct, y_pct in config.ZONE_POLYGON_PERCENTAGES
    ]


def resolve_zone_points(frame_shape):
    if config.ZONE_SHAPE == "Polygon" and len(config.ZONE_POLYGON_PERCENTAGES) >= 3:
        return _polygon_zone_points(frame_shape)
    return _rectangle_zone_points(frame_shape)


def _point_inside_zone(point, zone_points):
    contour = np.array(zone_points, dtype=np.int32)
    return cv2.pointPolygonTest(contour, point, False) >= 0


def _boxes_overlap(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    return min(ax2, bx2) > max(ax1, bx1) and min(ay2, by2) > max(ay1, by1)


def _person_has_helmet(person_box, helmet_detections):
    x1, y1, x2, y2 = person_box
    head_height = max(1, int((y2 - y1) * 0.35))
    head_box = [x1, y1, x2, y1 + head_height]
    head_zone = [
        (head_box[0], head_box[1]),
        (head_box[2], head_box[1]),
        (head_box[2], head_box[3]),
        (head_box[0], head_box[3]),
    ]
    for helmet in helmet_detections:
        hx1, hy1, hx2, hy2 = helmet["box"]
        helmet_center = ((hx1 + hx2) // 2, (hy1 + hy2) // 2)
        if _point_inside_zone(helmet_center, head_zone) or _boxes_overlap(head_box, helmet["box"]):
            return True
    return False


def _base_analytics(detections, zone_points):
    class_counts = {}
    for detection in detections:
        class_name = detection["class_name"]
        class_counts[class_name] = class_counts.get(class_name, 0) + 1

    return {
        "use_case": config.ACTIVE_USE_CASE,
        "people_count": class_counts.get(config.PERSON_CLASS_NAME, 0),
        "threshold": int(config.PEOPLE_LIMIT_THRESHOLD),
        "total_detections": len(detections),
        "class_counts": class_counts,
        "alert_active": False,
        "message": "Monitoring the current surveillance feed.",
        "zone_hits": 0,
        "violations": 0,
        "support_warning": None,
        "zone_points": [],
        "alert_boxes": [],
        "helmet_status_counts": {},
        "helmet_status_boxes": [],
    }


def build_frame_analytics(detections, tracks, frame_shape, available_class_names=None):
    zone_points = resolve_zone_points(frame_shape)
    analytics = _base_analytics(detections, zone_points)

    if config.ACTIVE_USE_CASE == "People Counting with Limit":
        analytics["violations"] = max(0, analytics["people_count"] - analytics["threshold"])
        analytics["alert_boxes"] = [
            detection["box"]
            for detection in detections
            if detection["class_name"].lower() == config.PERSON_CLASS_NAME
        ]
        analytics["alert_active"] = analytics["people_count"] > analytics["threshold"]
        analytics["message"] = (
            f"Alert: people count {analytics['people_count']} exceeds limit {analytics['threshold']}."
            if analytics["alert_active"]
            else f"People count {analytics['people_count']} is within the configured limit."
        )

    elif config.ACTIVE_USE_CASE == "Intrusion Detection System":
        analytics["zone_points"] = zone_points
        candidates = tracks if tracks else detections
        hits = [item for item in candidates if _point_inside_zone(tuple(item["center"]), zone_points)]
        analytics["zone_hits"] = len(hits)
        analytics["violations"] = len(hits)
        analytics["alert_boxes"] = [item["box"] for item in hits]
        analytics["alert_active"] = bool(hits)
        analytics["message"] = (
            f"Alert: {len(hits)} object(s) entered the restricted zone."
            if hits
            else "Restricted zone is currently clear."
        )

    elif config.ACTIVE_USE_CASE == "Helmet Detection System":
        supported_helmet_labels = find_supported_helmet_labels(available_class_names or [])
        supported_negative_labels = find_supported_negative_helmet_labels(available_class_names or [])
        supported = bool(supported_helmet_labels or supported_negative_labels)
        persons = [item for item in detections if item["class_name"].lower() == config.PERSON_CLASS_NAME]
        helmets = [item for item in detections if is_positive_helmet_label(item["class_name"])]
        no_helmets = [item for item in detections if is_negative_helmet_label(item["class_name"])]
        analytics["people_count"] = len(persons)
        if not supported:
            analytics["support_warning"] = (
                "Helmet detection requires the primary model or the configured helmet model to include 'helmet' or 'hardhat' classes."
            )
            analytics["message"] = analytics["support_warning"]
        else:
            violations = []
            unknown = 0
            helmet_status_boxes = []
            for person in persons:
                has_positive = _person_has_helmet(person["box"], helmets)
                has_negative = _person_has_helmet(person["box"], no_helmets)
                if has_positive:
                    status = "with_helmet"
                elif has_negative:
                    status = "without_helmet"
                    violations.append(person)
                else:
                    status = "unknown"
                    unknown += 1
                helmet_status_boxes.append(
                    {
                        "box": person["box"],
                        "status": status,
                        "label": helmet_status_label(status),
                    }
                )
            analytics["violations"] = len(violations)
            analytics["alert_boxes"] = [item["box"] for item in violations]
            analytics["helmet_status_boxes"] = helmet_status_boxes
            analytics["helmet_status_counts"] = {
                "with_helmet": sum(1 for item in helmet_status_boxes if item["status"] == "with_helmet"),
                "without_helmet": sum(1 for item in helmet_status_boxes if item["status"] == "without_helmet"),
                "unknown": sum(1 for item in helmet_status_boxes if item["status"] == "unknown"),
            }
            analytics["alert_active"] = bool(violations)
            if violations:
                analytics["message"] = f"Alert: {len(violations)} person(s) detected without a helmet."
                if unknown:
                    analytics["message"] += f" {unknown} person(s) could not be classified confidently."
            elif unknown:
                analytics["message"] = f"No clear helmet violations detected. {unknown} person(s) could not be classified confidently."
            else:
                analytics["message"] = "All detected people appear to be wearing helmets."

    return analytics
