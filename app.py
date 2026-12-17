"""Cloud Server Anomaly Detection Console (machine-1-1).
SaaS overview landing page, calibration boot transition, custom navigation bar,
and interactive BiLSTM Autoencoder diagnostic console.
"""

from __future__ import annotations

import io
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from model import InferenceResult, LoadedArtifacts, load_artifacts, run_inference
from telemetry_sim import generate_telemetry, get_feature_names, summarize_subsystems
from ui_theme import ICONS, inject_theme, render_html

BASE_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="PulseGrid · Cloud Anomaly Diagnostics",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()


@st.cache_resource(show_spinner="Loading neural network checkpoint and scaler...")
def get_artifacts() -> LoadedArtifacts:
    return load_artifacts(BASE_DIR)


def _hide_sidebar() -> None:
    st.markdown(
        "<style>[data-testid='stSidebar'], [data-testid='collapsedControl']{display:none !important;}</style>",
        unsafe_allow_html=True,
    )


def _parse_uploaded_telemetry(
    uploaded_file: st.runtime.uploaded_file_manager.UploadedFile,
    artifacts: LoadedArtifacts,
    auto_adapt_scale: bool = True,
) -> tuple[np.ndarray, list[str], str]:
    """Parse CSV/TXT/TSV/NPY from any server and adapt it to the 38-channel model."""
    expected_dim = int(artifacts.config["input_dim"])
    seq_len = int(artifacts.config["sequence_length"])
    name = uploaded_file.name.lower()
    raw_bytes = uploaded_file.getvalue()

    if name.endswith(".npy"):
        arr = np.load(io.BytesIO(raw_bytes))
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        if arr.ndim != 2:
            raise ValueError(f"NumPy array must be 2D (rows x metrics), got shape {arr.shape}.")
        raw_matrix = arr.astype(np.float32)
        orig_cols = [f"sensor_{i + 1:02d}" for i in range(raw_matrix.shape[1])]
    else:
        text_buf = io.StringIO(raw_bytes.decode("utf-8", errors="replace"))
        df = pd.read_csv(text_buf, sep=None, engine="python")
        try:
            [float(c) for c in df.columns]
            text_buf.seek(0)
            df = pd.read_csv(text_buf, sep=None, engine="python", header=None)
            numeric_df = df.select_dtypes(include=[np.number])
            orig_cols = [f"sensor_{i + 1:02d}" for i in range(numeric_df.shape[1])]
        except ValueError:
            numeric_df = df.select_dtypes(include=[np.number])
            orig_cols = [str(c) for c in numeric_df.columns]

        if numeric_df.shape[1] == 0:
            raise ValueError("No numeric metric columns found in the uploaded file.")
        raw_matrix = numeric_df.to_numpy(dtype=np.float32)

    n_rows, n_cols = raw_matrix.shape
    notes: list[str] = [f"Read {n_rows} rows × {n_cols} numeric metrics"]

    # Pad short files up to sequence_length so the sliding window can run
    if n_rows < seq_len:
        pad_count = seq_len - n_rows
        raw_matrix = np.pad(raw_matrix, ((0, pad_count), (0, 0)), mode="edge")
        notes.append(f"padded {n_rows} → {seq_len} steps")

    # Align columns to 38 channels
    if n_cols == expected_dim:
        aligned = raw_matrix
        col_names = orig_cols
        adapt = auto_adapt_scale
    elif n_cols > expected_dim:
        variances = np.nanvar(raw_matrix, axis=0)
        top_idx = np.sort(np.argsort(variances)[::-1][:expected_dim])
        aligned = raw_matrix[:, top_idx]
        col_names = [orig_cols[i] for i in top_idx]
        notes.append(f"selected top {expected_dim} active metrics")
        adapt = True
    else:
        # Fewer than 38 columns: fill remaining channels with healthy medians
        aligned = np.tile(artifacts.feature_medians, (len(raw_matrix), 1)).astype(np.float32)
        col_names = get_feature_names(expected_dim)
        adapt = True
        for i in range(n_cols):
            col_names[i] = orig_cols[i]
        notes.append(f"mapped {n_cols} metrics (remaining {expected_dim - n_cols} set to baseline)")

    # Auto-adapt any external server's unit scale to match the trained scaler
    if adapt:
        scales = getattr(artifacts.scaler, "scale_", np.ones(expected_dim, dtype=np.float32))
        medians = artifacts.feature_medians
        active_cols = min(n_cols, expected_dim)
        for j in range(active_cols):
            col = aligned[:, j]
            finite = np.isfinite(col)
            if not finite.any():
                aligned[:, j] = medians[j]
                continue
            c_med = float(np.nanmedian(col[finite]))
            q90, q10 = np.nanpercentile(col[finite], [90, 10])
            iqr = float(q90 - q10)
            if iqr < 1e-6:
                iqr = float(np.nanstd(col[finite]))
            if iqr < 1e-6:
                iqr = 1.0
            # Map uploaded server's (median, iqr) into machine-1-1's (median, scale)
            aligned[:, j] = ((col - c_med) / iqr) * float(scales[j]) + float(medians[j])
        notes.append("auto-scaled to model baseline")

    return aligned.astype(np.float32), col_names, " · ".join(notes)


def _base_plotly_layout(height: int = 340) -> dict:
    return dict(
        height=height,
        margin=dict(l=52, r=22, t=26, b=42),
        paper_bgcolor="rgba(12, 15, 24, 0.55)",
        plot_bgcolor="rgba(6, 7, 11, 0.85)",
        font=dict(family="JetBrains Mono, monospace", size=11, color="#9AA8BD"),
        xaxis=dict(
            gridcolor="#152033",
            zeroline=False,
            showline=True,
            linecolor="#1E2C42",
        ),
        yaxis=dict(
            gridcolor="#152033",
            zeroline=False,
            showline=True,
            linecolor="#1E2C42",
        ),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor="#0D1422",
            bordercolor="#22344E",
            font=dict(family="JetBrains Mono, monospace", size=11.5, color="#EDF2F7"),
        ),
    )


def _plot_timeline(
    steps: np.ndarray,
    scores: np.ndarray,
    threshold: float,
    incidents: list[dict],
) -> go.Figure:
    fig = go.Figure()

    for inc in incidents:
        fig.add_vrect(
            x0=inc["start_step"],
            x1=inc["end_step"],
            fillcolor="rgba(255, 42, 75, 0.14)",
            line_width=0,
            layer="below",
        )

    fig.add_trace(
        go.Scatter(
            x=steps,
            y=scores,
            mode="lines",
            name="Abnormality Score",
            line=dict(color="#00D4FF", width=1.8),
            fill="tozeroy",
            fillcolor="rgba(0, 212, 255, 0.08)",
            hovertemplate="Time Step %{x}<br>Abnormality: %{y:.4f}<extra></extra>",
        )
    )

    breach_mask = scores > threshold
    if breach_mask.any():
        fig.add_trace(
            go.Scatter(
                x=steps[breach_mask],
                y=scores[breach_mask],
                mode="markers",
                name="Alert Triggered (> Limit)",
                marker=dict(color="#FF2A4B", size=5),
                hovertemplate="Time Step %{x}<br>Alert Score: %{y:.4f}<extra></extra>",
            )
        )

    fig.add_hline(
        y=threshold,
        line_dash="dash",
        line_color="#FFB800",
        line_width=1.5,
        annotation_text=f"normal ceiling = {threshold:.4f}",
        annotation_position="top right",
        annotation_font=dict(color="#FFB800", size=11),
    )

    layout = _base_plotly_layout(height=355)
    layout.update(
        xaxis_title="Time Step (100-step inspection window)",
        yaxis_title="Abnormality Score",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    fig.update_layout(**layout)
    return fig


def _plot_feature_attribution(
    contributions: np.ndarray,
    feature_names: list[str],
    top_k: int = 12,
) -> go.Figure:
    order = np.argsort(contributions)[::-1][:top_k][::-1]
    vals = contributions[order]
    labels = [feature_names[i] for i in order]
    max_val = float(vals.max()) if len(vals) else 1.0
    colors = ["#FF2A4B" if v >= max_val * 0.65 else "#00D4FF" for v in vals]

    fig = go.Figure(
        go.Bar(
            x=vals,
            y=labels,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            hovertemplate="%{y}: %{x:.4f}<extra></extra>",
        )
    )
    layout = _base_plotly_layout(height=350)
    layout.update(
        margin=dict(l=84, r=20, t=14, b=38),
        xaxis_title="Average Deviation From Expected Baseline",
        yaxis_title="",
        hovermode="y unified",
    )
    fig.update_layout(**layout)
    return fig


def _plot_signal_comparison(
    actual: np.ndarray,
    recon: np.ndarray,
    pointwise_err: np.ndarray,
    feature_name: str,
    incidents: list[dict],
) -> go.Figure:
    steps = np.arange(len(actual))
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.09,
        row_heights=[0.66, 0.34],
    )

    for inc in incidents:
        for row in (1, 2):
            fig.add_vrect(
                x0=inc["start_step"],
                x1=inc["end_step"],
                fillcolor="rgba(255, 42, 75, 0.12)",
                line_width=0,
                layer="below",
                row=row,
                col=1,
            )

    fig.add_trace(
        go.Scatter(
            x=steps,
            y=actual,
            mode="lines",
            name=f"{feature_name} (Actual Server Reading)",
            line=dict(color="#EDF2F7", width=1.5),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=steps,
            y=recon,
            mode="lines",
            name="Expected Normal Behavior",
            line=dict(color="#00D4FF", width=1.5, dash="dot"),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=steps,
            y=pointwise_err,
            mode="lines",
            name="Deviation Gap",
            fill="tozeroy",
            fillcolor="rgba(255, 42, 75, 0.22)",
            line=dict(color="#FF2A4B", width=1.3),
        ),
        row=2,
        col=1,
    )

    layout = _base_plotly_layout(height=390)
    layout.update(
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
        )
    )
    fig.update_layout(**layout)
    fig.update_yaxes(title_text="Normalized Value", gridcolor="#152033", row=1, col=1)
    fig.update_yaxes(title_text="Gap", gridcolor="#152033", row=2, col=1)
    fig.update_xaxes(title_text="Time Step", gridcolor="#152033", row=2, col=1)
    return fig


def _severity_label(peak_score: float, threshold: float) -> str:
    ratio = peak_score / max(threshold, 1e-8)
    if ratio >= 1.5:
        return "CRITICAL"
    if ratio >= 1.15:
        return "HIGH"
    return "MODERATE"


# ---------------------------------------------------------------------------
# Stage 1: SaaS Overview Landing Page
# ---------------------------------------------------------------------------
SCENARIO_MAP: dict[str, str] = {
    "Two Problems (CPU + Memory)": "Mixed Multi-Incident",
    "High CPU Overload": "CPU & Load Saturation",
    "Slow Memory Leak": "Memory Leak & Swap Drift",
    "Sudden Network Spike": "Network Packet Burst",
    "Normal Healthy Server": "Baseline (Healthy)",
}


def render_landing_page(artifacts: LoadedArtifacts) -> None:
    _hide_sidebar()
    cfg = artifacts.config

    # Top SaaS Navbar
    nav_l, nav_r = st.columns([3.5, 1], vertical_alignment="center")
    with nav_l:
        render_html(
            f"""
            <div class="top-navbar" style="margin-bottom:0;">
                <div class="nav-brand">
                    <div class="nav-logo-ring">{ICONS["core_ok"]}</div>
                    <div>
                        <div class="nav-title">PULSEGRID · SERVER HEALTH MONITOR</div>
                        <div class="nav-sub">SMART CLOUD FAILURE &amp; ANOMALY DETECTOR</div>
                    </div>
                </div>
                <div class="nav-status ok"><span class="pulse-dot ok"></span>SYSTEM READY · {cfg['machine_name']}</div>
            </div>
            """
        )
    with nav_r:
        if st.button("Open Dashboard →", type="primary", width="stretch", key="nav_open"):
            st.session_state.view = "booting"
            st.rerun()

    # Hero Overview Section
    render_html(
        f"""
        <div class="hero-bay">
            <div class="hero-bay-kicker">AUTOMATIC CLOUD SERVER MONITORING</div>
            <h1 class="hero-bay-title">Catch Server Problems Early, Before Anything Crashes.</h1>
            <p class="hero-bay-desc">
                Cloud servers constantly track CPU speed, memory, disk space, and network traffic. When something goes wrong,
                guessing from raw numbers is hard. <strong>PulseGrid</strong> uses a trained deep-learning model to learn what
                a healthy server looks like and instantly points out when and where unusual behavior starts.
            </p>
        </div>
        """
    )

    cta_col, info_col = st.columns([1.2, 2.5], vertical_alignment="center")
    with cta_col:
        if st.button(
            "Get Started — Open Live Monitor",
            type="primary",
            width="stretch",
            key="hero_get_started",
        ):
            st.session_state.view = "booting"
            st.rerun()
    with info_col:
        st.caption(
            "Try built-in server test scenarios (CPU spike, memory leak, network burst) or upload your own server data file."
        )

    # 3-Step Plain-English Project Overview Cards
    render_html(
        f"""
        <div class="bay-grid-3">
            <div class="bay-card">
                <div class="bay-step-tag">STEP 01 · WATCH</div>
                <div class="bay-card-title">Reads 38 Live Server Signals</div>
                <div class="bay-card-body">
                    Keeps an eye on CPU speed, memory usage, disk read/write activity, and network traffic together—so
                    no single warning sign is missed.
                </div>
            </div>
            <div class="bay-card">
                <div class="bay-step-tag">STEP 02 · COMPARE</div>
                <div class="bay-card-title">Knows Normal vs. Unusual</div>
                <div class="bay-card-body">
                    Our neural network studies the last 100 time steps and checks whether the server's current behavior
                    matches its healthy daily pattern.
                </div>
            </div>
            <div class="bay-card">
                <div class="bay-step-tag">STEP 03 · EXPLAIN</div>
                <div class="bay-card-title">Points to the Exact Cause</div>
                <div class="bay-card-body">
                    Whenever the health score crosses the safe limit ({cfg['threshold']:.2f}), it marks the exact time period
                    and tells you which hardware part caused it.
                </div>
            </div>
        </div>
        """
    )

    # Mounted System Specs Strip
    render_html(
        f"""
        <div class="spec-strip">
            <div class="spec-item">
                <div class="spec-k">Server Monitored</div>
                <div class="spec-v">{cfg['machine_name']}</div>
            </div>
            <div class="spec-item">
                <div class="spec-k">Health Signals Watched</div>
                <div class="spec-v">{cfg['input_dim']} Live Metrics</div>
            </div>
            <div class="spec-item">
                <div class="spec-k">History Checked Each Time</div>
                <div class="spec-v">Last {cfg['sequence_length']} Readings</div>
            </div>
            <div class="spec-item">
                <div class="spec-k">Safe Alert Limit</div>
                <div class="spec-v">{cfg['threshold']:.2f} (Auto-Tuned)</div>
            </div>
        </div>
        """
    )


# ---------------------------------------------------------------------------
# Stage 2: Full-Screen Calibration Launch Animation
# ---------------------------------------------------------------------------
def render_boot_sequence(artifacts: LoadedArtifacts) -> None:
    _hide_sidebar()
    cfg = artifacts.config
    render_html(
        f"""
        <div class="boot-fullscreen">
            <div class="boot-laser"></div>
            <div class="hud-corner tl"></div>
            <div class="hud-corner tr"></div>
            <div class="hud-corner bl"></div>
            <div class="hud-corner br"></div>
            <div class="boot-stage">
                <div class="boot-rings">
                    <div class="ring-outer"></div>
                    <div class="ring-mid"></div>
                    <div class="ring-inner"></div>
                    <div class="ring-core"></div>
                </div>
                <div class="boot-title">Launching Health Monitor</div>
                <div class="boot-sub">PREPARING SERVER: {cfg['machine_name']} · CALIBRATING 38 SENSORS</div>
                <div class="boot-bar-track"><div class="boot-bar-fill"></div></div>
                <div class="boot-checks">
                    <div>[OK] Loaded data scaler · ready to normalize readings</div>
                    <div>[OK] Loaded trained AI model · BiLSTM ({cfg['num_layers']} layers)</div>
                    <div>[OK] Synced healthy baseline values · {cfg['input_dim']} server sensors</div>
                    <div>[OK] Alert trigger armed · safe limit {cfg['threshold']:.2f}</div>
                </div>
            </div>
        </div>
        """
    )
    time.sleep(2.1)
    st.session_state.view = "console"
    st.rerun()


# ---------------------------------------------------------------------------
# Stage 3: Unified Animated Navbar + Zero-Fade Health Console
# ---------------------------------------------------------------------------
def _render_console_navbar(
    cfg: dict,
    is_alert: bool,
    incident_count: int,
) -> None:
    ring_cls = "nav-logo-ring alert" if is_alert else "nav-logo-ring"
    icon_svg = ICONS["core_alert"] if is_alert else ICONS["core_ok"]
    status_cls = "nav-status alert" if is_alert else "nav-status ok"
    dot_cls = "pulse-dot alert" if is_alert else "pulse-dot ok"
    status_text = (
        f"ISSUE FOUND · {incident_count} PROBLEM(S)"
        if is_alert
        else "ALL GOOD · SERVER HEALTHY"
    )

    nav_l, nav_r = st.columns([4.4, 0.9], vertical_alignment="center")
    with nav_l:
        render_html(
            f"""
            <div class="top-navbar" style="margin-bottom:0;">
                <div class="nav-brand">
                    <div class="{ring_cls}">{icon_svg}</div>
                    <div>
                        <div class="nav-title">PULSEGRID · HEALTH MONITOR</div>
                        <div class="nav-sub">SERVER: {cfg['machine_name']} · WATCHING {cfg['input_dim']} SIGNALS</div>
                    </div>
                </div>
                <div class="{status_cls}"><span class="{dot_cls}"></span>{status_text}</div>
            </div>
            """
        )
    with nav_r:
        if st.button(
            "← Overview",
            type="secondary",
            width="stretch",
            key="nav_back_landing",
        ):
            st.session_state.view = "landing"
            st.rerun()


def _render_plain_summary(
    cfg: dict,
    result: InferenceResult,
    subsystems: list[dict[str, object]],
) -> None:
    critical = [str(s["label"]) for s in subsystems if s["state"] == "CRITICAL"]
    warning = [str(s["label"]) for s in subsystems if s["state"] == "WARNING"]

    if result.incidents:
        impacted = ", ".join(critical or warning or ["multiple parts of the server"])
        top_ch = result.incidents[0]["top_features"]
        msg = (
            f"<strong>Quick Summary:</strong> We found <strong>{len(result.incidents)} unusual period(s)</strong> "
            f"on server <code>{cfg['machine_name']}</code>. The biggest trouble happened in <strong>{impacted}</strong> "
            f"(top sensors: <code>{top_ch}</code>). Look at the red zones below or click <strong>02 · What Caused It?</strong> above."
        )
        cls = "summary-banner alert"
    else:
        msg = (
            f"<strong>Quick Summary:</strong> Server <code>{cfg['machine_name']}</code> looks completely healthy across "
            f"CPU, Memory, Disk, and Network. All activity stayed below the safe limit of <code>{result.threshold:.2f}</code>."
        )
        cls = "summary-banner"

    render_html(f'<div class="{cls}">{msg}</div>')


def render_console(artifacts: LoadedArtifacts) -> None:
    cfg = artifacts.config

    with st.sidebar:
        render_html(
            f'<div class="sidebar-label">{ICONS["terminal"]}<span>Choose Server Data</span></div>'
        )
        source_mode = st.radio(
            "Data Source",
            options=["Try Demo Scenarios", "Upload Your Own File"],
            label_visibility="collapsed",
        )

        feature_names = get_feature_names(int(cfg["input_dim"]))
        raw_data: np.ndarray | None = None

        if source_mode == "Try Demo Scenarios":
            friendly_scenario = st.selectbox(
                "Pick a Test Scenario",
                options=list(SCENARIO_MAP.keys()),
                help="Simulates real server issues so you can see how quickly the system catches them.",
            )
            num_steps = st.slider("How Long to Simulate (steps)", 250, 1200, 600, step=50)
            severity = st.slider("Problem Strength", 0.5, 2.0, 1.0, step=0.1)
            seed = st.number_input("Random Variation", min_value=0, max_value=9999, value=42, step=1)
            raw_data = generate_telemetry(
                artifacts,
                num_steps=num_steps,
                scenario=SCENARIO_MAP[friendly_scenario],
                severity=severity,
                seed=int(seed),
            )

            sample_csv = pd.DataFrame(raw_data, columns=feature_names).to_csv(index=False)
            st.download_button(
                "Download Test Data (CSV)",
                data=sample_csv,
                file_name=f"{cfg['machine_name']}_telemetry.csv",
                mime="text/csv",
                width="stretch",
            )
        else:
            uploaded = st.file_uploader(
                "Upload Any Server File (CSV, TXT, TSV, or NPY)",
                type=["csv", "txt", "tsv", "npy"],
                help="Works with any number of numeric metric columns; timestamps/text columns are ignored automatically.",
            )
            auto_adapt = st.checkbox(
                "Auto-adapt scale (for external servers)",
                value=False,
                help="Keep unchecked for 38-metric machine-1-1 files. Enable if uploading logs from a different server with different units (e.g., 0–100% CPU).",
            )
            if uploaded is not None:
                try:
                    raw_data, feature_names, upload_note = _parse_uploaded_telemetry(
                        uploaded, artifacts, auto_adapt_scale=auto_adapt
                    )
                    st.caption(f"File ready: {upload_note}")
                except Exception as exc:
                    st.error(f"Could not read file: {exc}")
                    st.stop()
            else:
                st.info("Upload any server CSV/TXT/NPY file, or switch to Try Demo Scenarios.")
                st.stop()

        st.divider()
        render_html(
            f'<div class="sidebar-label">{ICONS["crosshair"]}<span>Alert Sensitivity</span></div>'
        )
        thresh_mode = st.radio(
            "When should an alert fire?",
            options=["Automatic (Recommended)", "Set Custom Limit", "Auto Strictness %"],
        )
        custom_thresh: float | None = None
        adaptive_pct: float | None = None

        if thresh_mode == "Automatic (Recommended)":
            custom_thresh = float(cfg["threshold"])
        elif thresh_mode == "Set Custom Limit":
            custom_thresh = st.number_input(
                "Safe Limit Score",
                min_value=0.01,
                max_value=20.0,
                value=float(round(cfg["threshold"], 4)),
                step=0.05,
                format="%.4f",
            )
        else:
            adaptive_pct = st.slider("Strictness Percentile", 80.0, 99.9, 95.0, step=0.5)

        stride = st.select_slider(
            "Check Frequency (every N steps)", options=[1, 2, 5], value=int(cfg.get("stride", 1))
        )

        st.divider()
        render_html(
            f'<div class="sidebar-label">{ICONS["layers"]}<span>Loaded Model Files</span></div>'
        )
        render_html(
            f"""
            <div class="artifact-row"><span>model_config.json</span><span class="artifact-ok">READY</span></div>
            <div class="artifact-row"><span>best_lstm_autoencoder...zip</span><span class="artifact-ok">{artifacts.device.type.upper()}</span></div>
            <div class="artifact-row"><span>scaler.pkl</span><span class="artifact-ok">READY</span></div>
            <div class="artifact-row"><span>feature_medians.npy</span><span class="artifact-ok">38 SENSORS</span></div>
            """
        )

    assert raw_data is not None
    prelim = run_inference(
        raw_data=raw_data,
        artifacts=artifacts,
        threshold_override=custom_thresh if custom_thresh is not None else float(cfg["threshold"]),
        stride_override=stride,
        feature_names=feature_names,
    )

    if adaptive_pct is not None:
        resolved_thresh = float(np.percentile(prelim.window_scores, adaptive_pct))
        result = run_inference(
            raw_data=raw_data,
            artifacts=artifacts,
            threshold_override=resolved_thresh,
            stride_override=stride,
            feature_names=feature_names,
        )
    else:
        result = prelim

    n_windows = len(result.window_scores)
    n_anom = int(result.anomaly_mask.sum())
    anom_rate = (100.0 * n_anom / n_windows) if n_windows else 0.0
    peak_score = float(result.window_scores.max())
    severity_ratio = peak_score / max(result.threshold, 1e-8)
    is_alert = n_anom > 0

    _render_console_navbar(cfg, is_alert=is_alert, incident_count=len(result.incidents))
    subsystems = summarize_subsystems(result.pointwise_huber, result.threshold)

    # Client-side animated Nav Bar (0ms instant switch, zero rerun fade)
    tab_timeline, tab_forensics, tab_blueprint = st.tabs(
        ["01 · Health Timeline", "02 · What Caused It?", "03 · How It Works"]
    )

    with tab_timeline:
        _render_plain_summary(cfg, result, subsystems)

        # 4 Hardware Subsystem Health Cards
        cards_html = []
        for sub in subsystems:
            key = str(sub["key"])
            state = str(sub["state"])
            pct = min(100.0, float(sub["ratio"]) * 100.0)
            bar_color = (
                "#FF2A4B"
                if state == "CRITICAL"
                else ("#FFB800" if state == "WARNING" else "#00D4FF")
            )
            cards_html.append(
                f"""
                <div class="subsys-card {state}">
                    <div class="subsys-top">
                        <span class="subsys-name">{ICONS[key]}<span>{sub['label']}</span></span>
                        <span class="subsys-tag {state}">{state}</span>
                    </div>
                    <div class="subsys-desc">{sub['desc']}</div>
                    <div class="subsys-bar-track">
                        <div class="subsys-bar-fill" style="width:{pct:.1f}%;background:{bar_color};"></div>
                    </div>
                    <div class="subsys-foot">
                        <span>Peak Score: {sub['peak_error']:.2f}</span>
                        <span>{sub['channels']}</span>
                    </div>
                </div>
                """
            )
        render_html(f'<div class="subsys-grid">{"".join(cards_html)}</div>')

        # Plain-English KPI Strip
        render_html(
            f"""
            <div class="kpi-grid">
                <div class="kpi-cell">
                    <div class="kpi-label">Worst Spike Score</div>
                    <div class="kpi-value">{peak_score:.2f}</div>
                    <div class="kpi-sub">{severity_ratio:.2f}x of safe limit</div>
                </div>
                <div class="kpi-cell">
                    <div class="kpi-label">Unhealthy Time Checks</div>
                    <div class="kpi-value">{n_anom} / {n_windows}</div>
                    <div class="kpi-sub">{anom_rate:.1f}% of trace flagged</div>
                </div>
                <div class="kpi-cell">
                    <div class="kpi-label">Problems Found</div>
                    <div class="kpi-value">{len(result.incidents)}</div>
                    <div class="kpi-sub">Separate unusual periods</div>
                </div>
                <div class="kpi-cell">
                    <div class="kpi-label">Safe Limit</div>
                    <div class="kpi-value">{result.threshold:.2f}</div>
                    <div class="kpi-sub">{thresh_mode}</div>
                </div>
            </div>
            """
        )

        render_html(
            f'<div class="section-head">{ICONS["radar"]}<span class="section-title">When Did Abnormal Activity Happen?</span></div>'
            '<div class="section-help">Blue curve = how unusual the server looked at each step. Anything crossing the gold dashed line triggers an alert (shaded red).</div>'
        )
        st.plotly_chart(
            _plot_timeline(
                steps=result.window_end_indices,
                scores=result.window_scores,
                threshold=result.threshold,
                incidents=result.incidents,
            ),
            width="stretch",
        )

        render_html(
            f'<div class="section-head">{ICONS["terminal"]}<span class="section-title">Detected Fault Episodes</span></div>'
            '<div class="section-help">Exact start/end time steps for every abnormal period and the hardware metrics that spiked most.</div>'
        )
        if result.incidents:
            rows = [
                {
                    "Episode ID": inc["incident_id"],
                    "Severity": _severity_label(inc["peak_score"], result.threshold),
                    "Start Step": inc["start_step"],
                    "End Step": inc["end_step"],
                    "Duration (steps)": inc["duration_steps"],
                    "Peak Step": inc["peak_step"],
                    "Peak Score": inc["peak_score"],
                    "Main Metrics Involved": inc["top_features"],
                }
                for inc in result.incidents
            ]
            st.dataframe(
                pd.DataFrame(rows),
                width="stretch",
                hide_index=True,
                column_config={
                    "Start Step": st.column_config.NumberColumn(format="%d"),
                    "End Step": st.column_config.NumberColumn(format="%d"),
                    "Duration (steps)": st.column_config.NumberColumn(format="%d"),
                    "Peak Step": st.column_config.NumberColumn(format="%d"),
                    "Peak Score": st.column_config.NumberColumn(format="%.4f"),
                },
            )
        else:
            st.caption("No abnormal periods detected under the active alert limit.")

    with tab_forensics:
        col_left, col_right = st.columns([1, 1.35], gap="large")

        with col_left:
            render_html(
                f'<div class="section-head">{ICONS["crosshair"]}<span class="section-title">Which Server Metrics Caused the Alert?</span></div>'
                '<div class="section-help">Top 12 channels ranked by deviation from normal behavior. Red bars indicate the main fault drivers.</div>'
            )
            scope_options = ["Full Trace Average"] + [
                f"{inc['incident_id']} (steps {inc['start_step']}–{inc['end_step']})"
                for inc in result.incidents
            ]
            selected_scope = st.selectbox("Inspect Period", options=scope_options)

            if selected_scope == "Full Trace Average" or not result.incidents:
                contrib = result.feature_contributions
            else:
                inc_idx = scope_options.index(selected_scope) - 1
                inc = result.incidents[inc_idx]
                contrib = result.pointwise_huber[inc["start_step"] : inc["end_step"] + 1].mean(axis=0)

            st.plotly_chart(
                _plot_feature_attribution(contrib, feature_names, top_k=12),
                width="stretch",
            )

        with col_right:
            render_html(
                f'<div class="section-head">{ICONS["net"]}<span class="section-title">Actual Server Reading vs. Expected Normal</span></div>'
                '<div class="section-help">White = what the server actually recorded. Dotted blue = what the model expected. Red gap = abnormal spike or drift.</div>'
            )
            default_feat_idx = int(np.argmax(contrib))
            selected_feat = st.selectbox(
                "Choose Metric to Inspect",
                options=feature_names,
                index=default_feat_idx,
            )
            feat_idx = feature_names.index(selected_feat)

            st.plotly_chart(
                _plot_signal_comparison(
                    actual=result.scaled_input[:, feat_idx],
                    recon=result.reconstructed_scaled[:, feat_idx],
                    pointwise_err=result.pointwise_huber[:, feat_idx],
                    feature_name=selected_feat,
                    incidents=result.incidents,
                ),
                width="stretch",
            )

    with tab_blueprint:
        render_html(
            f'<div class="section-head">{ICONS["layers"]}<span class="section-title">How the Detection Pipeline Works</span></div>'
            '<div class="section-help">Step-by-step data flow powered by the 4 saved model artifacts in this workspace.</div>'
        )
        render_html(
            f"""
            <div class="pipeline-flow">
                <div class="pipe-node">
                    <div class="pipe-step">Step 01 · Input</div>
                    <div class="pipe-name">38 Server Metrics</div>
                    <div class="pipe-detail">CPU, Mem, Disk, Net</div>
                </div>
                <div class="pipe-node">
                    <div class="pipe-step">Step 02 · Clean</div>
                    <div class="pipe-name">Median Fill</div>
                    <div class="pipe-detail">feature_medians.npy</div>
                </div>
                <div class="pipe-node">
                    <div class="pipe-step">Step 03 · Scale</div>
                    <div class="pipe-name">Robust(10, 90)</div>
                    <div class="pipe-detail">scaler.pkl · clip ±{cfg['clip_value']}</div>
                </div>
                <div class="pipe-node">
                    <div class="pipe-step">Step 04 · Encode</div>
                    <div class="pipe-name">BiLSTM ({cfg['num_layers']}L × {cfg['hidden_dim']}H)</div>
                    <div class="pipe-detail">100 steps → {cfg['latent_dim']}D code</div>
                </div>
                <div class="pipe-node">
                    <div class="pipe-step">Step 05 · Score</div>
                    <div class="pipe-name">Reconstruct &amp; Compare</div>
                    <div class="pipe-detail">Huber vs {cfg['threshold']:.4f}</div>
                </div>
            </div>
            """
        )

        c1, c2 = st.columns([1, 1.2], gap="large")
        with c1:
            render_html('<div class="section-title">Model Configuration (model_config.json)</div>')
            cfg_rows = [{"Parameter": k, "Value": str(v)} for k, v in cfg.items()]
            st.dataframe(pd.DataFrame(cfg_rows), width="stretch", hide_index=True)
        with c2:
            render_html('<div class="section-title">Metric Calibration (scaler.pkl &amp; medians)</div>')
            calib_df = pd.DataFrame(
                {
                    "Channel": feature_names,
                    "Median": artifacts.feature_medians,
                    "Center": artifacts.scaler.center_,
                    "Scale (10–90)": artifacts.scaler.scale_,
                }
            )
            st.dataframe(
                calib_df,
                width="stretch",
                hide_index=True,
                column_config={
                    "Median": st.column_config.NumberColumn(format="%.5f"),
                    "Center": st.column_config.NumberColumn(format="%.5f"),
                    "Scale (10–90)": st.column_config.NumberColumn(format="%.5f"),
                },
            )


def main() -> None:
    if "view" not in st.session_state:
        st.session_state.view = "landing"
    if "active_tab" not in st.session_state:
        st.session_state.active_tab = "timeline"

    artifacts = get_artifacts()
    view = st.session_state.view

    if view == "landing":
        render_landing_page(artifacts)
    elif view == "booting":
        render_boot_sequence(artifacts)
    else:
        render_console(artifacts)


if __name__ == "__main__":
    main()
