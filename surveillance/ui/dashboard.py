"""Streamlit UI builders for the surveillance dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

import config
from surveillance.alerts import get_recent_alerts_markdown
from surveillance.detection.analytics import format_polygon_text, parse_polygon_text
from surveillance.storage import fetch_recent_detections


def apply_app_style():
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(54, 139, 94, 0.18), transparent 32%),
                linear-gradient(180deg, #07111b 0%, #0e1823 45%, #111827 100%);
            color: #f4f7fb;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0c1824 0%, #12263a 100%);
        }
        .panel-card {
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 14px;
            padding: 0.75rem 1rem;
            background: rgba(15, 23, 42, 0.50);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar():
    st.sidebar.header("Model Config")
    model_type = st.sidebar.selectbox("Select Model", config.DETECTION_MODEL_LIST, index=0)
    confidence = float(st.sidebar.slider("Confidence Threshold", 20, 100, 45)) / 100

    st.sidebar.header("Surveillance Config")
    config.ACTIVE_USE_CASE = st.sidebar.selectbox("Use Case", config.USE_CASE_OPTIONS)
    config.ALERT_COOLDOWN_SECONDS = int(
        st.sidebar.slider("Alert Cooldown (sec)", min_value=1, max_value=60, value=config.ALERT_COOLDOWN_SECONDS)
    )
    config.FRAME_SKIP = int(st.sidebar.slider("Process Every Nth Frame", min_value=1, max_value=5, value=config.FRAME_SKIP))
    config.ENABLE_SOUND_ALERT = st.sidebar.checkbox("Enable Sound Alert", value=config.ENABLE_SOUND_ALERT)
    config.ENABLE_EMAIL_ALERT = st.sidebar.checkbox("Enable Email Alert", value=config.ENABLE_EMAIL_ALERT)
    config.ENABLE_INCIDENT_SNAPSHOTS = st.sidebar.checkbox(
        "Save Alert Snapshots", value=config.ENABLE_INCIDENT_SNAPSHOTS
    )
    config.ENABLE_INCIDENT_CLIPS = st.sidebar.checkbox("Save Alert Clips", value=config.ENABLE_INCIDENT_CLIPS)
    config.SHOW_HEATMAP_OVERLAY = st.sidebar.checkbox("Overlay Heatmap", value=config.SHOW_HEATMAP_OVERLAY)
    config.HEATMAP_OPACITY = float(st.sidebar.slider("Heatmap Opacity", 0.05, 0.80, config.HEATMAP_OPACITY, 0.05))
    st.sidebar.caption("Tip: use `yolov8n.pt` for the lowest latency live feed.")

    if config.ACTIVE_USE_CASE == "People Counting with Limit":
        config.PEOPLE_LIMIT_THRESHOLD = int(
            st.sidebar.slider("Max People Allowed", min_value=1, max_value=50, value=config.PEOPLE_LIMIT_THRESHOLD)
        )
    elif config.ACTIVE_USE_CASE == "Helmet Detection System":
        available_weights = sorted(path.name for path in Path(config.DETECTION_MODEL_DIR).glob("*.pt"))
        default_path = config.HELMET_MODEL_PATH or str(config.DEFAULT_HELMET_MODEL_PATH)
        config.HELMET_MODEL_PATH = st.sidebar.text_input("Helmet Model Path", value=default_path)
        st.sidebar.caption(
            "Use a helmet-trained YOLO model here. The standard `yolov8n.pt` model does not include helmet classes."
        )
        if available_weights:
            st.sidebar.caption(f"Available weights in folder: {', '.join(available_weights)}")

    with st.sidebar.expander("Zone Settings", expanded=config.ACTIVE_USE_CASE == "Intrusion Detection System"):
        shape_index = config.ZONE_SHAPE_OPTIONS.index(config.ZONE_SHAPE)
        config.ZONE_SHAPE = st.selectbox("Zone Shape", config.ZONE_SHAPE_OPTIONS, index=shape_index)
        if config.ZONE_SHAPE == "Rectangle":
            x1_pct = st.slider("Zone Left (%)", 0, 95, config.INTRUSION_ZONE["x1_pct"])
            x2_pct = st.slider("Zone Right (%)", x1_pct + 1, 100, max(x1_pct + 1, config.INTRUSION_ZONE["x2_pct"]))
            y1_pct = st.slider("Zone Top (%)", 0, 95, config.INTRUSION_ZONE["y1_pct"])
            y2_pct = st.slider("Zone Bottom (%)", y1_pct + 1, 100, max(y1_pct + 1, config.INTRUSION_ZONE["y2_pct"]))
            config.INTRUSION_ZONE = {
                "x1_pct": int(x1_pct),
                "y1_pct": int(y1_pct),
                "x2_pct": int(x2_pct),
                "y2_pct": int(y2_pct),
            }
        else:
            default_text = config.ZONE_POLYGON_TEXT or format_polygon_text(config.ZONE_POLYGON_PERCENTAGES)
            polygon_text = st.text_area("Polygon Points (% x,% y per line)", value=default_text, height=140)
            try:
                config.ZONE_POLYGON_PERCENTAGES = parse_polygon_text(polygon_text)
                config.ZONE_POLYGON_TEXT = polygon_text
            except ValueError as exc:
                st.warning(str(exc))

    st.sidebar.header("Input Source")
    source = st.sidebar.selectbox("Select Source", config.SOURCES_LIST)
    return model_type, confidence, source


def _build_object_frequency_chart_data():
    dashboard = config.DASHBOARD_ANALYTICS or {}
    object_frequency = dashboard.get("object_frequency", {})
    if not object_frequency:
        return pd.DataFrame({"count": [0]}, index=["No detections"])

    chart_data = pd.DataFrame({"count": list(object_frequency.values())}, index=list(object_frequency.keys()))
    return chart_data.sort_values("count", ascending=False)


def _build_detection_trend_chart_data():
    dashboard = config.DASHBOARD_ANALYTICS or {}
    detection_trend = dashboard.get("detection_trend", [])
    if not detection_trend:
        return pd.DataFrame({"detections": [0], "violations": [0]}, index=[0])

    chart_data = pd.DataFrame(detection_trend).set_index("frame")
    return chart_data[["detections", "violations"]]


def _build_recent_detections_df(limit=10):
    rows = fetch_recent_detections(limit=limit)
    if not rows:
        return pd.DataFrame(columns=["timestamp", "object_class", "tracking_id", "confidence", "use_case"])
    dataframe = pd.DataFrame(rows)
    return dataframe[["timestamp", "object_class", "tracking_id", "confidence", "use_case"]]


def _frame_summary_markdown():
    frame = config.FRAME_ANALYTICS or {}
    status = "ALERT" if frame.get("alert_active") else "Monitoring"
    class_counts = frame.get("class_counts", {})
    classes = ", ".join(f"{label}: {count}" for label, count in class_counts.items()) if class_counts else "none"
    lines = [
        f"**Use Case:** {config.ACTIVE_USE_CASE}",
        f"**Status:** {status}",
        f"**Message:** {frame.get('message', 'Monitoring the scene.')}",
        f"**Tracked Objects:** {frame.get('tracked_objects', 0)}",
        f"**Detected Classes:** {classes}",
    ]
    if config.ACTIVE_USE_CASE == "People Counting with Limit":
        lines.append(f"**People in Frame:** {frame.get('people_count', 0)} / {frame.get('threshold', config.PEOPLE_LIMIT_THRESHOLD)}")
    if config.ACTIVE_USE_CASE == "Intrusion Detection System":
        lines.append(f"**Zone Hits:** {frame.get('zone_hits', 0)}")
    if config.ACTIVE_USE_CASE == "Helmet Detection System":
        helmet_counts = frame.get("helmet_status_counts", {})
        lines.append(f"**Helmet Violations:** {frame.get('violations', 0)}")
        lines.append(f"**With Helmet:** {helmet_counts.get('with_helmet', 0)}")
        lines.append(f"**Without Helmet:** {helmet_counts.get('without_helmet', 0)}")
        lines.append(f"**Unknown:** {helmet_counts.get('unknown', 0)}")
    if frame.get("support_warning"):
        lines.append(f"**Model Warning:** {frame['support_warning']}")
    return "  \n".join(lines)


def _render_alert_panel(placeholder):
    alert_state = config.ALERT_STATE or {}
    with placeholder.container():
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Alerts Panel")
        if alert_state.get("active"):
            st.error(alert_state.get("message", "Alert triggered."))
        elif alert_state.get("support_warning"):
            st.warning(alert_state["support_warning"])
        else:
            st.info(alert_state.get("message", "Monitoring detections."))

        st.caption(
            f"Use case: {alert_state.get('use_case', config.ACTIVE_USE_CASE)} | "
            f"Tracked objects: {alert_state.get('tracked_objects', 0)} | "
            f"FPS: {alert_state.get('fps', 0.0):.1f}"
        )
        latest_event = config.RECENT_ALERTS[0] if config.RECENT_ALERTS else None
        if latest_event and latest_event.get("snapshot_path") and Path(latest_event["snapshot_path"]).exists():
            st.markdown("**Latest Incident Snapshot**")
            st.image(str(latest_event["snapshot_path"]), use_container_width=True)
        if latest_event and latest_event.get("clip_path"):
            st.caption(f"Latest clip saved to: {latest_event['clip_path']}")
        st.markdown("**Recent Alerts**")
        st.markdown(get_recent_alerts_markdown())
        st.markdown("</div>", unsafe_allow_html=True)


def _render_analytics_panel(placeholder):
    dashboard = config.DASHBOARD_ANALYTICS or {}
    with placeholder.container():
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Analytics Panel")
        metric_cols = st.columns(4)
        metric_cols[0].metric("Total Objects", dashboard.get("total_objects_detected", 0))
        metric_cols[1].metric("Violations", dashboard.get("violations_count", 0))
        metric_cols[2].metric("Unique Tracks", len(dashboard.get("unique_tracking_ids", set())))
        metric_cols[3].metric("FPS", f"{dashboard.get('fps', 0.0):.1f}")

        st.caption(
            f"Frames processed: {dashboard.get('frames_processed', 0)} | "
            f"Frame time: {dashboard.get('frame_processing_ms', 0.0):.1f} ms"
        )
        st.markdown("**Object Frequency Chart**")
        st.bar_chart(_build_object_frequency_chart_data(), use_container_width=True)
        st.markdown("**Detection Trend**")
        st.line_chart(_build_detection_trend_chart_data(), use_container_width=True)

        heatmap_image = dashboard.get("latest_heatmap")
        if heatmap_image is not None:
            st.markdown("**Movement Heatmap**")
            st.image(heatmap_image, channels="BGR", use_container_width=True)

        with st.expander("Current Frame Summary", expanded=True):
            st.markdown(_frame_summary_markdown())

        with st.expander("Recent Detection Log", expanded=False):
            st.dataframe(_build_recent_detections_df(), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)


def create_dashboard_layout(feed_title):
    feed_col, panel_col = st.columns([1.8, 1], gap="large")

    with feed_col:
        st.subheader(feed_title)
        st.caption("Annotated surveillance output appears here.")
        st_frame = st.empty()

    with panel_col:
        st_alert = st.empty()
        st_analytics = st.empty()

    refresh_dashboard(st_alert, st_analytics)
    return st_frame, st_alert, st_analytics


def refresh_dashboard(alert_placeholder, analytics_placeholder):
    _render_alert_panel(alert_placeholder)
    _render_analytics_panel(analytics_placeholder)
