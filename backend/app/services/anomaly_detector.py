"""
Statistical Anomaly Detector for automotive telemetry signals.

Uses a rolling-window Z-score algorithm — a standard approach in
industrial condition monitoring (used at Bosch, Siemens, etc.).

For each signal:
  - Maintains a sliding window of `window_size` recent samples
  - Computes mean and std over the window
  - Flags a sample as anomalous if |z-score| > threshold
  - Also applies hard-limit bounds for safety-critical signals
"""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Tuple

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)

# Hard-limit safety bounds for signals (ISO 26262 inspired)
SIGNAL_SAFETY_BOUNDS: Dict[str, Tuple[float, float]] = {
    "engine_rpm":          (0.0, 7500.0),
    "coolant_temp_c":      (-10.0, 130.0),   # >130°C = overtemp
    "throttle_pct":        (0.0, 100.0),
    "vehicle_speed_kph":   (0.0, 340.0),
    "battery_voltage_v":   (10.5, 15.5),
    "lambda_sensor_v":     (0.0, 1.275),
    "intake_air_temp_c":   (-20.0, 80.0),
    "boost_pressure_kpa":  (80.0, 320.0),
    "engine_load_pct":     (0.0, 100.0),
    "fuel_trim_pct":       (-30.0, 30.0),    # >±25% = concern
    "mass_airflow_gs":     (0.0, 600.0),
    "oil_temp_c":          (-10.0, 150.0),
}


class SignalBuffer:
    """Circular buffer for a single signal channel."""

    def __init__(self, window_size: int):
        self._buf: deque = deque(maxlen=window_size)

    def push(self, value: float) -> None:
        self._buf.append(value)

    @property
    def is_ready(self) -> bool:
        return len(self._buf) >= 5  # need at least 5 samples

    def zscore(self, value: float) -> float:
        if not self.is_ready:
            return 0.0
        n = len(self._buf)
        mean = sum(self._buf) / n
        variance = sum((x - mean) ** 2 for x in self._buf) / n
        std = variance ** 0.5
        if std < 1e-9:
            return 0.0
        return abs(value - mean) / std


class AnomalyDetector:
    """
    Per-vehicle anomaly detector.

    Maintains independent signal buffers and detects anomalies via:
    1. Rolling Z-score (statistical)
    2. Hard safety bound violation (deterministic)
    """

    def __init__(self):
        self._buffers: Dict[str, SignalBuffer] = {}
        self._threshold = settings.anomaly_zscore_threshold
        self._window = settings.anomaly_window_size

    def _get_buffer(self, signal_name: str) -> SignalBuffer:
        if signal_name not in self._buffers:
            self._buffers[signal_name] = SignalBuffer(self._window)
        return self._buffers[signal_name]

    def update(self, signals: Dict[str, float]) -> Tuple[List[str], Dict[str, float]]:
        """
        Process a new signal sample set.

        Returns:
            anomaly_flags: list of signal names with anomalies
            anomaly_scores: z-score per anomalous signal
        """
        flags: List[str] = []
        scores: Dict[str, float] = {}

        for name, value in signals.items():
            buf = self._get_buffer(name)

            # Check hard bounds first
            bounds = SIGNAL_SAFETY_BOUNDS.get(name)
            if bounds:
                lo, hi = bounds
                if value < lo or value > hi:
                    flags.append(name)
                    scores[name] = float("inf")  # bound violation
                    buf.push(value)
                    continue

            # Z-score check
            z = buf.zscore(value)
            buf.push(value)

            if z > self._threshold:
                flags.append(name)
                scores[name] = round(z, 3)

        return flags, scores
