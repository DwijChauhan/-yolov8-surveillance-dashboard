#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Streamlit entrypoint for the smart surveillance dashboard."""

from pathlib import Path

import streamlit as st

import config
from surveillance.ui import apply_app_style, render_sidebar
from utils import infer_uploaded_image, infer_uploaded_video, infer_uploaded_webcam, load_model


st.set_page_config(
    page_title=config.APP_TITLE,
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_app_style()

st.title(config.APP_TITLE)
st.caption(config.APP_SUBTITLE)

model_type, confidence, source_selectbox = render_sidebar()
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
    helmet_model_path = Path(config.HELMET_MODEL_PATH).expanduser()
    if not helmet_model_path.is_absolute():
        helmet_model_path = Path.cwd() / helmet_model_path
    if helmet_model_path.exists() and helmet_model_path != model_path:
        try:
            helmet_model = load_model(helmet_model_path)
            st.sidebar.success(f"Loaded helmet model: {helmet_model_path.name}")
        except Exception as exc:
            st.sidebar.warning(f"Helmet model could not be loaded: {exc}")
    elif helmet_model_path == model_path:
        st.sidebar.info("Helmet model path matches the primary model; the app will use the selected main model only.")
    else:
        st.sidebar.warning(f"Helmet model not found at {helmet_model_path}")

if source_selectbox == config.SOURCES_LIST[0]:
    infer_uploaded_image(confidence, model, helmet_model=helmet_model)
elif source_selectbox == config.SOURCES_LIST[1]:
    infer_uploaded_video(confidence, model, helmet_model=helmet_model)
elif source_selectbox == config.SOURCES_LIST[2]:
    infer_uploaded_webcam(confidence, model, helmet_model=helmet_model)
else:
    st.error("Unsupported source selected.")
