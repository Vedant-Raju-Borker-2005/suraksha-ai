"""Optional ESP32 Hardware Alert Bridge (HTTP Webhook / Standby mode)."""

import logging
from typing import Any, Dict
import httpx


logger = logging.getLogger("suraksha.hardware")


def risk_to_esp32_signal(risk_level: str) -> Dict[str, Any]:
    mapping = {
        "LOW": {"led": "GREEN", "buzzer": False, "pattern": "steady"},
        "MEDIUM": {"led": "AMBER", "buzzer": False, "pattern": "slow_blink"},
        "HIGH": {"led": "RED", "buzzer": True, "pattern": "fast_pulse"},
        "CRITICAL": {"led": "RED", "buzzer": True, "pattern": "continuous_alarm"},
    }
    return mapping.get(risk_level, mapping["LOW"])


async def dispatch_esp32_alert(
    enabled: bool,
    webhook_url: str,
    risk_level: str,
    risk_score: float,
    message: str,
    timeout_sec: float = 1.5,
) -> Dict[str, Any]:
    signal = risk_to_esp32_signal(risk_level)
    if not enabled or not webhook_url.strip():
        return {
            "enabled": False,
            "dispatched": False,
            "mode": "optional_standby",
            "signal": signal,
            "detail": "ESP32 hardware bridge disabled; visual/audio browser alerts active.",
        }

    payload = {
        "source": "SURAKSHA_AI",
        "risk_level": risk_level,
        "risk_score": risk_score,
        "message": message,
        **signal,
    }
    try:
        async with httpx.AsyncClient(timeout=timeout_sec) as client:
            resp = await client.post(webhook_url.strip(), json=payload)
            return {
                "enabled": True,
                "dispatched": resp.is_success,
                "status_code": resp.status_code,
                "signal": signal,
            }
    except Exception as exc:
        logger.warning("ESP32 bridge unreachable (%s): %s", webhook_url, exc)
        return {
            "enabled": True,
            "dispatched": False,
            "signal": signal,
            "detail": f"ESP32 unreachable: {exc}",
        }

