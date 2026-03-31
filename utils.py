#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Streamlit helpers for source ingestion and surveillance rendering."""

from __future__ import annotations

import os
import tempfile

import cv2
import numpy as np
import streamlit as st
from PIL import Image
from ultralytics import YOLO

import config
from surveillance.processor import SurveillanceProcessor
from surveillance.ui import create_dashboard_layout, refresh_dashboard


@st.cache_resource
def load_model(model_path):
    """Load and cache a YOLO model."""
    return YOLO(model_path)


def _render_processed_frame(processor, frame, st_frame, st_alert, st_analytics, caption):
    annotated_frame, result = processor.process_frame(frame)
    refresh_dashboard(st_alert, st_analytics)
    st_frame.image(annotated_frame, caption=caption, channels="BGR", use_container_width=True)
    return result


def infer_uploaded_image(conf, model, helmet_model=None):
    """Execute inference for an uploaded image."""
    source_img = st.sidebar.file_uploader(
        label="Choose an image...",
        type=("jpg", "jpeg", "png", "bmp", "webp"),
    )

    uploaded_image = Image.open(source_img) if source_img else None
    st_frame, st_alert, st_analytics = create_dashboard_layout("Live Video Feed")

    if uploaded_image:
        st_frame.image(uploaded_image, caption="Uploaded Image", use_container_width=True)

    if source_img and st.button("Run Surveillance Analysis", key="run_image"):
        with st.spinner("Running smart surveillance analysis..."):
            processor = SurveillanceProcessor(model, conf, helmet_model=helmet_model)
            processor.reset()
            frame = cv2.cvtColor(np.array(uploaded_image.convert("RGB")), cv2.COLOR_RGB2BGR)
            result = _render_processed_frame(processor, frame, st_frame, st_alert, st_analytics, "Analyzed Image")
            with st.expander("Detection Results", expanded=False):
                for box in result.boxes:
                    st.write(box.xywh)


def infer_uploaded_video(conf, model, helmet_model=None):
    """Execute inference for an uploaded video."""
    source_video = st.sidebar.file_uploader(label="Choose a video...")
    st_frame, st_alert, st_analytics = create_dashboard_layout("Live Video Feed")

    video_bytes = source_video.getvalue() if source_video else None
    if video_bytes:
        st_frame.video(video_bytes)

    if source_video and st.button("Run Surveillance Analysis", key="run_video"):
        with st.spinner("Running smart surveillance analysis..."):
            processor = SurveillanceProcessor(model, conf, helmet_model=helmet_model)
            processor.reset()
            temp_video_path = None
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tfile:
                    tfile.write(video_bytes)
                    temp_video_path = tfile.name

                vid_cap = cv2.VideoCapture(temp_video_path)
                frame_index = 0
                while vid_cap.isOpened():
                    success, frame = vid_cap.read()
                    if not success:
                        break
                    frame_index += 1
                    if frame_index % config.FRAME_SKIP != 0:
                        continue
                    _render_processed_frame(processor, frame, st_frame, st_alert, st_analytics, "Analyzed Video")
                vid_cap.release()
            except Exception as exc:
                st.error(f"Error loading video: {exc}")
            finally:
                if temp_video_path and os.path.exists(temp_video_path):
                    os.unlink(temp_video_path)


def infer_uploaded_webcam(conf, model, helmet_model=None):
    """Execute inference for a webcam feed."""
    st.info("Press start to run the webcam feed. Stop the Streamlit script or rerun the page to end the session.")
    st_frame, st_alert, st_analytics = create_dashboard_layout("Live Video Feed")

    if st.button("Start Webcam Session", key="run_webcam"):
        processor = SurveillanceProcessor(model, conf, helmet_model=helmet_model)
        processor.reset()
        vid_cap = cv2.VideoCapture(0)
        frame_index = 0
        try:
            while vid_cap.isOpened():
                success, frame = vid_cap.read()
                if not success:
                    break
                frame_index += 1
                if frame_index % config.FRAME_SKIP != 0:
                    continue
                _render_processed_frame(processor, frame, st_frame, st_alert, st_analytics, "Analyzed Webcam")
        except Exception as exc:
            st.error(f"Error loading video: {exc}")
        finally:
            vid_cap.release()
