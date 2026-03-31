"""Movement heatmap generation for tracked objects."""

from __future__ import annotations

import cv2
import numpy as np

import config


class MovementHeatmap:
    """Accumulates tracked centers and renders a density heatmap."""

    def __init__(self):
        self.accumulator = None

    def reset(self):
        self.accumulator = None

    def _ensure_size(self, frame_shape):
        height, width = frame_shape[:2]
        if self.accumulator is None or self.accumulator.shape != (height, width):
            self.accumulator = np.zeros((height, width), dtype=np.float32)

    def update(self, tracks, frame_shape):
        self._ensure_size(frame_shape)
        for track in tracks:
            cx, cy = track["center"]
            cv2.circle(self.accumulator, (int(cx), int(cy)), config.HEATMAP_POINT_RADIUS, 1.0, -1)

    def render_image(self):
        if self.accumulator is None or float(self.accumulator.max()) <= 0:
            return None

        heat = cv2.GaussianBlur(self.accumulator, (config.HEATMAP_BLUR_SIZE, config.HEATMAP_BLUR_SIZE), 0)
        normalized = cv2.normalize(heat, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        return cv2.applyColorMap(normalized, cv2.COLORMAP_JET)

    def overlay(self, frame, opacity=None):
        heatmap = self.render_image()
        if heatmap is None:
            return frame
        alpha = config.HEATMAP_OPACITY if opacity is None else opacity
        return cv2.addWeighted(frame, 1.0 - alpha, heatmap, alpha, 0)
