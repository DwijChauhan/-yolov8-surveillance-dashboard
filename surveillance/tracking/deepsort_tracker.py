"""DeepSORT tracking and trajectory annotation helpers."""

from __future__ import annotations

from collections import deque
from pathlib import Path

import cv2
import numpy as np
import torch

import config
from ultralytics.yolo.v8.detect.deep_sort_pytorch.deep_sort import DeepSort
from ultralytics.yolo.v8.detect.deep_sort_pytorch.utils.parser import get_config


PALETTE = (2 ** 11 - 1, 2 ** 15 - 1, 2 ** 20 - 1)


def _compute_color_for_label(label):
    return tuple(int((value * (label ** 2 - label + 1)) % 255) for value in PALETTE)


def _ccw(point_a, point_b, point_c):
    return (point_c[1] - point_a[1]) * (point_b[0] - point_a[0]) > (point_b[1] - point_a[1]) * (point_c[0] - point_a[0])


def _intersect(point_a, point_b, point_c, point_d):
    return _ccw(point_a, point_c, point_d) != _ccw(point_b, point_c, point_d) and _ccw(point_a, point_b, point_c) != _ccw(point_a, point_b, point_d)


def _get_direction(point1, point2):
    direction = ""
    if point1[1] > point2[1]:
        direction += "South"
    elif point1[1] < point2[1]:
        direction += "North"

    if point1[0] > point2[0]:
        direction += "East"
    elif point1[0] < point2[0]:
        direction += "West"
    return direction


class DeepSortTracker:
    """Maintains DeepSORT state, trajectories, and line-crossing counts."""

    def __init__(self):
        cfg_path = (
            Path(__file__).resolve().parents[2]
            / "ultralytics"
            / "yolo"
            / "v8"
            / "detect"
            / "deep_sort_pytorch"
            / "configs"
            / "deep_sort.yaml"
        )
        cfg = get_config()
        cfg.merge_from_file(str(cfg_path))
        self.cfg = cfg
        self.tracker = self._create_tracker()
        self.trails = {}
        self.entry_counter = {}
        self.exit_counter = {}
        self.counted_tracks = {}

    def _create_tracker(self):
        return DeepSort(
            self.cfg.DEEPSORT.REID_CKPT,
            max_dist=self.cfg.DEEPSORT.MAX_DIST,
            min_confidence=self.cfg.DEEPSORT.MIN_CONFIDENCE,
            nms_max_overlap=self.cfg.DEEPSORT.NMS_MAX_OVERLAP,
            max_iou_distance=self.cfg.DEEPSORT.MAX_IOU_DISTANCE,
            max_age=self.cfg.DEEPSORT.MAX_AGE,
            n_init=self.cfg.DEEPSORT.N_INIT,
            nn_budget=self.cfg.DEEPSORT.NN_BUDGET,
            use_cuda=torch.cuda.is_available(),
        )

    def reset(self):
        self.tracker = self._create_tracker()
        self.trails.clear()
        self.entry_counter.clear()
        self.exit_counter.clear()
        self.counted_tracks.clear()
        config.OBJECT_COUNTER = None
        config.OBJECT_COUNTER1 = None

    def _line_points(self, frame_shape):
        height, width = frame_shape[:2]
        return (
            (int(width * config.COUNTING_LINE["x1_pct"] / 100), int(height * config.COUNTING_LINE["y1_pct"] / 100)),
            (int(width * config.COUNTING_LINE["x2_pct"] / 100), int(height * config.COUNTING_LINE["y2_pct"] / 100)),
        )

    @staticmethod
    def _boxes_close(box_a, box_b, tolerance=40):
        return sum(abs(int(a) - int(b)) for a, b in zip(box_a, box_b)) <= tolerance

    def update(self, detections, frame):
        if not detections:
            self._prune_inactive_tracks(set())
            config.OBJECT_COUNTER = dict(self.exit_counter)
            config.OBJECT_COUNTER1 = dict(self.entry_counter)
            return []

        xywhs = []
        confs = []
        class_ids = []
        for detection in detections:
            x1, y1, x2, y2 = detection["box"]
            xywhs.append([(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1])
            confs.append([detection["confidence"]])
            class_ids.append(int(detection["class_id"]))

        outputs = self.tracker.update(
            torch.tensor(xywhs, dtype=torch.float32),
            torch.tensor(confs, dtype=torch.float32),
            class_ids,
            frame,
        )

        line_start, line_end = self._line_points(frame.shape)
        tracks = []
        active_ids = set()

        for output in outputs:
            x1, y1, x2, y2, track_id, class_id = [int(value) for value in output]
            class_name = next(
                (
                    detection["class_name"]
                    for detection in detections
                    if detection["class_id"] == class_id and self._boxes_close(detection["box"], [x1, y1, x2, y2])
                ),
                str(class_id),
            )
            center = ((x1 + x2) // 2, y2)
            active_ids.add(track_id)
            trail = self.trails.setdefault(track_id, deque(maxlen=64))
            trail.appendleft(center)

            if len(trail) >= 2 and _intersect(trail[0], trail[1], line_start, line_end):
                direction = _get_direction(trail[0], trail[1])
                counted_directions = self.counted_tracks.setdefault(track_id, set())
                if "South" in direction and "South" not in counted_directions:
                    self.exit_counter[class_name] = self.exit_counter.get(class_name, 0) + 1
                    counted_directions.add("South")
                if "North" in direction and "North" not in counted_directions:
                    self.entry_counter[class_name] = self.entry_counter.get(class_name, 0) + 1
                    counted_directions.add("North")

            tracks.append(
                {
                    "box": [x1, y1, x2, y2],
                    "tracking_id": track_id,
                    "class_id": class_id,
                    "class_name": class_name,
                    "center": center,
                }
            )

        self._prune_inactive_tracks(active_ids)
        config.OBJECT_COUNTER = dict(self.exit_counter)
        config.OBJECT_COUNTER1 = dict(self.entry_counter)
        return tracks

    def _prune_inactive_tracks(self, active_ids):
        for track_id in list(self.trails):
            if track_id not in active_ids:
                self.trails.pop(track_id, None)

    def annotate_frame(self, frame, tracks, fps=0.0):
        show_counting_ui = config.ACTIVE_USE_CASE == "People Counting with Limit"
        if show_counting_ui:
            line_start, line_end = self._line_points(frame.shape)
            cv2.line(frame, line_start, line_end, (46, 162, 112), 3)

        for track in tracks:
            x1, y1, x2, y2 = track["box"]
            track_id = track["tracking_id"]
            class_id = track["class_id"]
            color = _compute_color_for_label(class_id)
            label = f"{track_id}: {track['class_name']}"
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, label, (x1, max(22, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2, cv2.LINE_AA)

            trail = self.trails.get(track_id, [])
            for index in range(1, len(trail)):
                thickness = int(np.sqrt(64 / float(index + 1)) * 1.5)
                cv2.line(frame, trail[index - 1], trail[index], color, thickness)

        self._draw_counter_panel(frame)
        if fps > 0:
            cv2.putText(
                frame,
                f"FPS: {fps:.1f}",
                (frame.shape[1] - 160, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )
        if show_counting_ui:
            self._draw_counter_panel(frame)
        return frame

    def _draw_counter_panel(self, frame):
        cv2.rectangle(frame, (16, 44), (320, 84), (20, 20, 20), -1)
        cv2.putText(frame, "Exit Count", (28, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        for index, (label, value) in enumerate(self.exit_counter.items()):
            y = 58 + (index + 1) * 28
            cv2.putText(frame, f"{label}: {value}", (28, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (240, 240, 240), 2, cv2.LINE_AA)

        right_x = frame.shape[1] - 320
        cv2.rectangle(frame, (right_x, 44), (frame.shape[1] - 16, 84), (20, 20, 20), -1)
        cv2.putText(frame, "Entry Count", (right_x + 12, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        for index, (label, value) in enumerate(self.entry_counter.items()):
            y = 58 + (index + 1) * 28
            cv2.putText(frame, f"{label}: {value}", (right_x + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (240, 240, 240), 2, cv2.LINE_AA)
