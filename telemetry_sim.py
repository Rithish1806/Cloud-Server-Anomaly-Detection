"""Synthetic server telemetry generator calibrated to the loaded scaler
and feature medians for interactive demonstration and testing.
"""

from __future__ import annotations

import numpy as np

from model import LoadedArtifacts

METRIC_GROUPS: list[tuple[str, str, slice, str]] = [
    ("cpu", "CPU & Speed", slice(0, 10), "Processor workload, task queue & speed"),
    ("mem", "Memory (RAM)", slice(10, 19), "Active memory usage & swap pressure"),
    ("disk", "Disk Storage", slice(19, 28), "File read/write speed & storage wait"),
    ("net", "Network Traffic", slice(28, 38), "Data sent/received & active connections"),
]


def summarize_subsystems(
    pointwise_huber: np.ndarray,
    threshold: float,
) -> list[dict[str, object]]:
    """Compute per-subsystem peak/mean anomaly pressure for quick-glance cards."""
    summary: list[dict[str, object]] = []
    for key, label, sl, desc in METRIC_GROUPS:
        sub_err = pointwise_huber[:, sl]
        peak_mean = float(sub_err.mean(axis=1).max())
        overall_mean = float(sub_err.mean())
        ratio = peak_mean / max(threshold, 1e-8)
        if ratio >= 1.0:
            state = "CRITICAL"
        elif ratio >= 0.45:
            state = "WARNING"
        else:
            state = "HEALTHY"
        summary.append(
            {
                "key": key,
                "label": label,
                "desc": desc,
                "peak_error": peak_mean,
                "mean_error": overall_mean,
                "ratio": ratio,
                "state": state,
                "channels": f"sensors {sl.start + 1}–{sl.stop}",
            }
        )
    return summary


def get_feature_names(num_features: int = 38) -> list[str]:
    names: list[str] = []
    prefixes = {
        range(0, 10): "cpu",
        range(10, 19): "mem",
        range(19, 28): "disk",
        range(28, 38): "net",
    }
    for idx in range(num_features):
        prefix = "sys"
        for rng, p in prefixes.items():
            if idx in rng:
                prefix = p
                break
        names.append(f"{prefix}_{idx:02d}")
    return names


def generate_telemetry(
    artifacts: LoadedArtifacts,
    num_steps: int = 600,
    scenario: str = "Mixed Multi-Incident",
    severity: float = 1.0,
    seed: int = 42,
) -> np.ndarray:
    """Generate a (num_steps, 38) telemetry matrix anchored to feature_medians."""
    rng = np.random.default_rng(seed)
    num_features = int(artifacts.config["input_dim"])

    medians = artifacts.feature_medians.astype(np.float32)
    scales = getattr(artifacts.scaler, "scale_", np.ones(num_features, dtype=np.float32))
    scales = np.where(np.abs(scales) < 1e-6, 1.0, scales).astype(np.float32)

    t = np.linspace(0.0, 4.0 * np.pi, num_steps, dtype=np.float32)
    base = np.tile(medians, (num_steps, 1))

    # Subtle correlated diurnal wave + low-amplitude sensor noise
    phase_offsets = rng.uniform(0, 2 * np.pi, size=(1, num_features)).astype(np.float32)
    diurnal = 0.08 * np.sin(t[:, None] + phase_offsets) * scales[None, :]
    noise = rng.normal(0.0, 0.05, size=(num_steps, num_features)).astype(np.float32) * scales[None, :]
    data = base + diurnal + noise

    if scenario == "Baseline (Healthy)":
        return data

    if scenario == "CPU & Load Saturation":
        start, end = int(num_steps * 0.40), int(num_steps * 0.65)
        envelope = np.hanning(end - start)[:, None].astype(np.float32)
        # Correlated CPU, scheduler, and system-wide load surge
        channels = list(range(0, 14)) + [19, 20, 21, 28, 29]
        data[start:end, channels] += (
            (9.5 * severity) * envelope * scales[channels][None, :]
        )
        return data

    if scenario == "Memory Leak & Swap Drift":
        start, end = int(num_steps * 0.30), int(num_steps * 0.85)
        ramp = np.linspace(0.0, 10.0 * severity, end - start)[:, None].astype(np.float32)
        channels = list(range(10, 26)) + [0, 1, 2]
        data[start:end, channels] += ramp * scales[channels][None, :]
        return data

    if scenario == "Network Packet Burst":
        start, end = int(num_steps * 0.45), int(num_steps * 0.68)
        burst = rng.uniform(7.0, 10.5, size=(end - start, 1)).astype(np.float32) * severity
        channels = list(range(22, 38)) + [0, 1, 2, 3]
        data[start:end, channels] += burst * scales[channels][None, :]
        return data

    # Default: "Mixed Multi-Incident"
    # Incident 1: Sharp CPU & network saturation burst
    s1, e1 = int(num_steps * 0.25), int(num_steps * 0.42)
    env1 = np.hanning(e1 - s1)[:, None].astype(np.float32)
    ch1 = list(range(0, 10)) + list(range(28, 38))
    data[s1:e1, ch1] += (9.8 * severity) * env1 * scales[ch1][None, :]

    # Incident 2: Sustained memory + disk I/O pressure
    s2, e2 = int(num_steps * 0.60), int(num_steps * 0.84)
    ramp2 = np.sin(np.linspace(0.0, np.pi, e2 - s2))[:, None].astype(np.float32)
    ch2 = list(range(10, 28))
    data[s2:e2, ch2] += (9.2 * severity) * ramp2 * scales[ch2][None, :]

    return data
