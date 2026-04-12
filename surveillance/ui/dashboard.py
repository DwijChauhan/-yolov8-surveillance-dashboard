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
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=DM+Sans:wght@400;500;700&display=swap');

        :root {
            --bg-0: #04111f;
            --bg-1: #08172b;
            --bg-2: rgba(8, 25, 44, 0.84);
            --panel: rgba(8, 23, 40, 0.78);
            --panel-strong: rgba(13, 30, 51, 0.92);
            --border: rgba(153, 179, 204, 0.18);
            --text: #eef6ff;
            --muted: #9fb2c8;
            --accent: #f5b841;
            --accent-soft: rgba(245, 184, 65, 0.18);
            --signal: #42c98c;
            --danger: #ff6b57;
            --shadow: 0 24px 80px rgba(1, 8, 18, 0.35);
        }

        html, body, [class*="css"] {
            font-family: "DM Sans", sans-serif;
        }

        .stApp {
            background:
                radial-gradient(circle at 0% 0%, rgba(245, 184, 65, 0.16), transparent 28%),
                radial-gradient(circle at 100% 0%, rgba(66, 201, 140, 0.16), transparent 22%),
                linear-gradient(180deg, #04111f 0%, #08172b 45%, #0c1f34 100%);
            color: var(--text);
        }

        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2rem;
            max-width: 1440px;
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        [data-testid="stSidebar"] {
            background:
                linear-gradient(180deg, rgba(9, 22, 38, 0.97) 0%, rgba(7, 18, 33, 0.98) 100%);
            border-right: 1px solid rgba(153, 179, 204, 0.12);
        }

        [data-testid="stSidebar"] .block-container {
            padding-top: 1.25rem;
        }

        h1, h2, h3, h4 {
            font-family: "Space Grotesk", sans-serif;
            color: var(--text);
            letter-spacing: -0.02em;
        }

        .hero-shell {
            position: relative;
            overflow: hidden;
            border: 1px solid var(--border);
            border-radius: 28px;
            padding: 1.5rem 1.6rem;
            margin-bottom: 1.25rem;
            background:
                radial-gradient(circle at top right, rgba(245, 184, 65, 0.18), transparent 28%),
                linear-gradient(145deg, rgba(8, 24, 41, 0.94), rgba(11, 30, 52, 0.88));
            box-shadow: var(--shadow);
        }

        .hero-shell::after {
            content: "";
            position: absolute;
            inset: auto -4rem -5rem auto;
            width: 14rem;
            height: 14rem;
            border-radius: 999px;
            background: radial-gradient(circle, rgba(66, 201, 140, 0.26), transparent 68%);
            pointer-events: none;
        }

        .hero-kicker {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #ffd58a;
            margin-bottom: 0.7rem;
        }

        .hero-title {
            font-family: "Space Grotesk", sans-serif;
            font-size: clamp(2rem, 3.3vw, 3.4rem);
            line-height: 1.02;
            letter-spacing: -0.05em;
            max-width: 12ch;
            margin: 0;
        }

        .hero-copy {
            max-width: 60ch;
            color: var(--muted);
            font-size: 1rem;
            line-height: 1.65;
            margin: 0.75rem 0 0;
        }

        .hero-grid {
            display: grid;
            grid-template-columns: minmax(0, 1.7fr) minmax(280px, 0.95fr);
            gap: 1rem;
            align-items: stretch;
        }

        .hero-metrics,
        .meta-row {
            display: grid;
            gap: 0.8rem;
        }

        .hero-metrics {
            grid-template-columns: repeat(2, minmax(0, 1fr));
            align-content: start;
        }

        .metric-card,
        .meta-pill,
        .sidebar-card,
        .panel-card,
        .feed-card {
            border: 1px solid var(--border);
            background: var(--panel);
            box-shadow: var(--shadow);
            backdrop-filter: blur(12px);
        }

        .metric-card {
            border-radius: 22px;
            padding: 0.95rem 1rem;
        }

        .metric-label {
            font-size: 0.76rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--muted);
            margin-bottom: 0.45rem;
        }

        .metric-value {
            font-family: "Space Grotesk", sans-serif;
            font-size: 1.15rem;
            color: var(--text);
        }

        .meta-row {
            grid-template-columns: repeat(4, minmax(0, 1fr));
            margin-top: 1rem;
        }

        .meta-pill {
            border-radius: 999px;
            padding: 0.7rem 0.95rem;
            display: flex;
            flex-direction: column;
            gap: 0.15rem;
        }

        .meta-pill span:first-child {
            font-size: 0.72rem;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }

        .meta-pill strong {
            color: var(--text);
            font-size: 0.98rem;
        }

        .status-chip {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            border-radius: 999px;
            padding: 0.55rem 0.85rem;
            border: 1px solid rgba(255, 255, 255, 0.08);
            background: rgba(255, 255, 255, 0.04);
            color: var(--text);
            font-size: 0.9rem;
            font-weight: 600;
        }

        .status-chip::before {
            content: "";
            width: 0.52rem;
            height: 0.52rem;
            border-radius: 999px;
            background: var(--signal);
            box-shadow: 0 0 0 6px rgba(66, 201, 140, 0.14);
        }

        .status-chip.alert::before {
            background: var(--danger);
            box-shadow: 0 0 0 6px rgba(255, 107, 87, 0.12);
        }

        .status-chip.warning::before {
            background: var(--accent);
            box-shadow: 0 0 0 6px rgba(245, 184, 65, 0.12);
        }

        .panel-card,
        .feed-card {
            border-radius: 22px;
            padding: 1rem 1.05rem;
        }

        .panel-title,
        .feed-title,
        .sidebar-title {
            font-family: "Space Grotesk", sans-serif;
            font-size: 1.02rem;
            letter-spacing: -0.02em;
            margin: 0;
            color: var(--text);
        }

        .panel-subtitle,
        .feed-subtitle,
        .sidebar-subtitle {
            color: var(--muted);
            font-size: 0.88rem;
            margin-top: 0.15rem;
            margin-bottom: 0.9rem;
        }

        .sidebar-card {
            border-radius: 20px;
            padding: 0.9rem 0.95rem;
            margin-bottom: 0.9rem;
        }

        .sidebar-badge {
            display: inline-flex;
            border-radius: 999px;
            padding: 0.32rem 0.62rem;
            background: var(--accent-soft);
            color: #ffd58a;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.55rem;
        }

        .sidebar-note {
            color: var(--muted);
            font-size: 0.84rem;
            line-height: 1.55;
            margin: 0 0 0.85rem;
        }

        div[data-baseweb="select"] > div,
        .stTextInput > div > div > input,
        .stTextArea textarea,
        .stNumberInput input {
            background: rgba(255, 255, 255, 0.035) !important;
            border-radius: 16px !important;
            border: 1px solid rgba(159, 178, 200, 0.16) !important;
            color: var(--text) !important;
        }

        .stSlider [data-baseweb="slider"] {
            padding-top: 0.6rem;
        }

        .stButton > button,
        .stDownloadButton > button {
            border-radius: 999px;
            border: 1px solid rgba(245, 184, 65, 0.35);
            background: linear-gradient(135deg, #f5b841, #f08f33);
            color: #08111f;
            font-weight: 700;
            padding: 0.6rem 1rem;
            box-shadow: 0 14px 34px rgba(240, 143, 51, 0.28);
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            border-color: rgba(255, 224, 158, 0.6);
            transform: translateY(-1px);
        }

        .stAlert {
            border-radius: 18px;
            border: 1px solid rgba(255, 255, 255, 0.06);
        }

        .stream-frame-label {
            display: inline-flex;
            border-radius: 999px;
            padding: 0.38rem 0.68rem;
            background: rgba(66, 201, 140, 0.14);
            color: #a8f0cb;
            font-size: 0.77rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.5rem;
        }

        @media (max-width: 980px) {
            .hero-grid,
            .meta-row {
                grid-template-columns: 1fr;
            }

            .hero-metrics {
                grid-template-columns: 1fr 1fr;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _status_tone():
    state = config.ALERT_STATE or {}
    if state.get("active"):
        return "alert", "Live Alert"
    if state.get("support_warning"):
        return "warning", "Needs Attention"
    return "ok", "Monitoring"


def render_app_header(model_type, confidence, source):
    tone, label = _status_tone()
    card_values = [
        ("Inference Profile", f"{model_type} @ {confidence:.2f}"),
        ("Source Mode", source),
        ("Active Workflow", config.ACTIVE_USE_CASE),
        ("Incident Capture", "Snapshots + Clips" if config.ENABLE_INCIDENT_CLIPS else "Snapshots"),
    ]
    metric_markup = "".join(
        f"""
        <div class="metric-card">
            <div class="metric-label">{_escape(title)}</div>
            <div class="metric-value">{_escape(value)}</div>
        </div>
        """
        for title, value in card_values
    )
    meta_values = [
        ("Cooldown", f"{config.ALERT_COOLDOWN_SECONDS}s"),
        ("Frame Skip", f"Every {config.FRAME_SKIP}"),
        ("Heatmap", "On" if config.SHOW_HEATMAP_OVERLAY else "Off"),
        ("Snapshots", "Enabled" if config.ENABLE_INCIDENT_SNAPSHOTS else "Off"),
    ]
    meta_markup = "".join(
        f"""
        <div class="meta-pill">
            <span>{_escape(title)}</span>
            <strong>{_escape(value)}</strong>
        </div>
        """
        for title, value in meta_values
    )
    st.markdown(
        f"""
        <section class="hero-shell">
            <div class="hero-grid">
                <div>
                    <div class="hero-kicker">AI Surveillance Control Surface</div>
                    <h1 class="hero-title">Monitor scenes, surface incidents, and review live intelligence.</h1>
                    <p class="hero-copy">{_escape(config.APP_SUBTITLE)}</p>
                    <div class="meta-row">{meta_markup}</div>
                </div>
                <div>
                    <div class="status-chip {'alert' if tone == 'alert' else 'warning' if tone == 'warning' else ''}">{_escape(label)}</div>
                    <div class="hero-metrics" style="margin-top:0.9rem;">{metric_markup}</div>
                </div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def _sidebar_section(title, subtitle, badge):
    st.sidebar.markdown(
        f"""
        <div class="sidebar-card">
            <div class="sidebar-badge">{_escape(badge)}</div>
            <div class="sidebar-title">{_escape(title)}</div>
            <div class="sidebar-subtitle">{_escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar():
    _sidebar_section("Detection Controls", "Choose the model and confidence profile for the live pipeline.", "Model")
    model_type = st.sidebar.selectbox("Select Model", config.DETECTION_MODEL_LIST, index=0)
    confidence = float(st.sidebar.slider("Confidence Threshold", 20, 100, 45)) / 100

    _sidebar_section("Mission Settings", "Switch workflows, alert cadence, and evidence capture.", "Mission")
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
    st.sidebar.markdown(
        '<p class="sidebar-note">Use <code>yolov8n.pt</code> for the lowest-latency live feed and faster experimentation.</p>',
        unsafe_allow_html=True,
    )

    if config.ACTIVE_USE_CASE == "People Counting with Limit":
        config.PEOPLE_LIMIT_THRESHOLD = int(
            st.sidebar.slider("Max People Allowed", min_value=1, max_value=50, value=config.PEOPLE_LIMIT_THRESHOLD)
        )
    elif config.ACTIVE_USE_CASE == "Helmet Detection System":
        available_weights = sorted(path.name for path in Path(config.DETECTION_MODEL_DIR).glob("*.pt"))
        default_path = config.HELMET_MODEL_PATH or str(config.DEFAULT_HELMET_MODEL_PATH)
        config.HELMET_MODEL_PATH = st.sidebar.text_input("Helmet Model Path", value=default_path)
        st.sidebar.markdown(
            '<p class="sidebar-note">Use a dedicated helmet model here. The base <code>yolov8n.pt</code> model does not include helmet classes.</p>',
            unsafe_allow_html=True,
        )
        if available_weights:
            st.sidebar.caption(f"Available weights: {', '.join(available_weights)}")

    _sidebar_section("Spatial Logic", "Refine restricted zones when intrusion monitoring is active.", "Zones")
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

    _sidebar_section("Input Routing", "Choose whether the dashboard processes stills, uploaded video, or webcam.", "Source")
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
        st.markdown(
            """
            <div class="panel-card">
                <div class="panel-title">Incident Feed</div>
                <div class="panel-subtitle">Alert posture, latest evidence, and system notes.</div>
            """,
            unsafe_allow_html=True,
        )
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
        st.markdown(
            """
            <div class="panel-card">
                <div class="panel-title">Operational Analytics</div>
                <div class="panel-subtitle">Live telemetry, trendlines, and the last processed frame summary.</div>
            """,
            unsafe_allow_html=True,
        )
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
    feed_col, panel_col = st.columns([1.75, 1], gap="large")

    with feed_col:
        st.markdown(
            f"""
            <div class="feed-card">
                <div class="stream-frame-label">Live Visual Layer</div>
                <div class="feed-title">{_escape(feed_title)}</div>
                <div class="feed-subtitle">Annotated surveillance output, incident overlays, and per-frame intelligence.</div>
            """,
            unsafe_allow_html=True,
        )
        st_frame = st.empty()
        st.markdown("</div>", unsafe_allow_html=True)

    with panel_col:
        st_alert = st.empty()
        st_analytics = st.empty()

    refresh_dashboard(st_alert, st_analytics)
    return st_frame, st_alert, st_analytics


def refresh_dashboard(alert_placeholder, analytics_placeholder):
    _render_alert_panel(alert_placeholder)
    _render_analytics_panel(analytics_placeholder)
