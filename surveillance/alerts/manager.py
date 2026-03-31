"""Alert management utilities for the surveillance app."""

from __future__ import annotations

from datetime import datetime
from email.message import EmailMessage
import json
from pathlib import Path
import smtplib

import config

try:
    import winsound
except ImportError:  # pragma: no cover - not available on all platforms
    winsound = None


def _now():
    return datetime.now().astimezone()


def _alert_signature(state):
    return f"{state.get('use_case', config.ACTIVE_USE_CASE)}::{state.get('message', '')}"


def get_recent_alerts():
    return list(config.RECENT_ALERTS)


def get_recent_alerts_markdown():
    if not config.RECENT_ALERTS:
        return "- No alerts logged in this session."

    return "\n".join(
        f"- `{event['timestamp']}` | `{event['use_case']}` | {event['message']}"
        for event in config.RECENT_ALERTS
    )


def _append_alert_log(event):
    log_path = Path(config.ALERT_LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(event) + "\n")


def _play_sound_alert():
    if winsound is None:
        return "Sound alert unavailable on this platform."
    try:
        winsound.Beep(1400, 350)
        return "Sound alert sent."
    except RuntimeError:
        winsound.MessageBeep()
        return "Sound alert sent."


def _smtp_is_configured():
    required = [
        config.SMTP_HOST,
        config.SMTP_USERNAME,
        config.SMTP_PASSWORD,
        config.SMTP_FROM_EMAIL,
        config.SMTP_TO_EMAIL,
    ]
    return all(required)


def _send_email_notification(event):
    if not _smtp_is_configured():
        return "Email alert skipped: SMTP environment variables are incomplete."

    message = EmailMessage()
    message["Subject"] = f"[Surveillance Alert] {event['use_case']}"
    message["From"] = config.SMTP_FROM_EMAIL
    message["To"] = config.SMTP_TO_EMAIL
    message.set_content(
        "\n".join(
            [
                f"Timestamp: {event['timestamp']}",
                f"Use Case: {event['use_case']}",
                f"Message: {event['message']}",
                f"People Count: {event['people_count']}",
                f"Threshold: {event['threshold']}",
                f"Zone Hits: {event['zone_hits']}",
                f"Violations: {event['violations']}",
            ]
        )
    )

    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as smtp:
        if config.SMTP_USE_TLS:
            smtp.starttls()
        smtp.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
        smtp.send_message(message)
    return "Email alert sent."


def emit_alert_if_needed():
    state = config.ALERT_STATE or {}
    if not state.get("active"):
        return None

    current_time = _now()
    signature = _alert_signature(state)
    if config.LAST_ALERT_SIGNATURE == signature and config.LAST_ALERT_TS is not None:
        elapsed = (current_time - config.LAST_ALERT_TS).total_seconds()
        if elapsed < config.ALERT_COOLDOWN_SECONDS:
            return None

    event = {
        "timestamp": current_time.isoformat(timespec="seconds"),
        "use_case": state.get("use_case", config.ACTIVE_USE_CASE),
        "message": state.get("message", "Alert triggered."),
        "people_count": state.get("people_count", 0),
        "threshold": state.get("threshold", config.PEOPLE_LIMIT_THRESHOLD),
        "zone_hits": state.get("zone_hits", 0),
        "violations": state.get("violations", 0),
        "class_counts": state.get("class_counts", {}),
    }
    deliveries = []

    _append_alert_log(event)

    if config.ENABLE_SOUND_ALERT:
        deliveries.append(_play_sound_alert())
    if config.ENABLE_EMAIL_ALERT:
        try:
            deliveries.append(_send_email_notification(event))
        except Exception as exc:  # pragma: no cover - network/config dependent
            deliveries.append(f"Email alert failed: {exc}")

    if deliveries:
        event["deliveries"] = deliveries

    config.RECENT_ALERTS.insert(0, event)
    config.RECENT_ALERTS = config.RECENT_ALERTS[:config.MAX_RECENT_ALERTS]
    config.LAST_ALERT_SIGNATURE = signature
    config.LAST_ALERT_TS = current_time
    return event
