"""Shared anomaly detection heuristics used by demos and fallbacks."""

from __future__ import annotations

from typing import Any, Mapping


def detect_bypass_anomaly(
    reading: Mapping[str, Any],
    *,
    current_threshold: float = 5.0,
    voltage_threshold: float = 220.0,
) -> int:
    """Return 1 when a reading matches the meter-bypass heuristic."""

    current = float(reading.get("current", 10.0) or 0.0)
    voltage = float(reading.get("voltage", 200.0) or 0.0)
    return 1 if current < current_threshold and voltage > voltage_threshold else 0
