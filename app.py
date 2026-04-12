#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Streamlit entrypoint for the smart surveillance dashboard."""

from pathlib import Path

import streamlit as st

import config
from surveillance.detection import extract_available_class_names, find_supported_helmet_labels
from surveillance.ui import apply_app_style, render_app_header, render_sidebar
from utils import infer_uploaded_image, infer_uploaded_video, infer_uploaded_webcam, load_model


def _model_class_names(loaded_model):
    names = getattr(getattr(loaded_model, "model", None), "names", None)
    if names is None:
        names = getattr(loaded_model, "names", None)
    return extract_available_class_names(names)


st.set_page_config(
    page_title=config.APP_TITLE,
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_app_style()

model_type, confidence, source_selectbox = render_sidebar()
render_app_header(model_type, confidence, source_selectbox)
model_path = Path(config.DETECTION_MODEL_DIR, str(model_type))
helmet_model = None

if not model_path.exists():
    st.error(f"Model weights were not found at: {model_path}")
    st.stop()

try:
    model = load_model(model_path)
except Exception as exc:
    st.error(f"Unable to load model from {model_path}: {exc}")
    st.stop()

if config.ACTIVE_USE_CASE == "Helmet Detection System":
    primary_model_labels = _model_class_names(model)
    primary_helmet_labels = find_supported_helmet_labels(primary_model_labels)
    helmet_model_path = Path(config.HELMET_MODEL_PATH).expanduser()
    if not helmet_model_path.is_absolute():
        helmet_model_path = Path.cwd() / helmet_model_path
    if helmet_model_path.exists() and helmet_model_path != model_path:
        try:
            candidate_helmet_model = load_model(helmet_model_path)
            candidate_labels = _model_class_names(candidate_helmet_model)
            helmet_labels = find_supported_helmet_labels(candidate_labels)
            if helmet_labels:
                helmet_model = candidate_helmet_model
                st.sidebar.success(
                    f"Loaded helmet model: {helmet_model_path.name} ({', '.join(helmet_labels[:3])})"
                )
            else:
                label_preview = ", ".join(candidate_labels[:5]) if candidate_labels else "no labels found"
                st.sidebar.error(
                    f"{helmet_model_path.name} does not include helmet classes. Detected labels: {label_preview}"
                )
        except Exception as exc:
            st.sidebar.warning(f"Helmet model could not be loaded: {exc}")
    elif helmet_model_path == model_path:
        if primary_helmet_labels:
            st.sidebar.info("Helmet model path matches the primary model; the app will use the selected main model only.")
        else:
            st.sidebar.error(
                f"The selected main model does not include helmet classes. Detected labels: {', '.join(primary_model_labels[:5])}"
            )
    else:
        st.sidebar.warning(f"Helmet model not found at {helmet_model_path}")

    if not primary_helmet_labels and helmet_model is None:
        st.warning(
            "Helmet mode is enabled, but no helmet-trained model is configured. Replace `weights/detection/helmet.pt` with a model that has helmet or hardhat labels."
        )

if source_selectbox == config.SOURCES_LIST[0]:
    infer_uploaded_image(confidence, model, helmet_model=helmet_model)
elif source_selectbox == config.SOURCES_LIST[1]:
    infer_uploaded_video(confidence, model, helmet_model=helmet_model)
elif source_selectbox == config.SOURCES_LIST[2]:
    infer_uploaded_webcam(confidence, model, helmet_model=helmet_model)
else:
    st.error("Unsupported source selected.")
