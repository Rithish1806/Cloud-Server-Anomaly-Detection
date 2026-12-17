"""Visual theme, CSS, and crisp inline SVG icons for the telemetry console.
Inspired by high-precision engineering bays: dark carbon surfaces, holographic cyan,
machined amber-gold, and alert crimson — using standard cloud observability terminology.
"""

from __future__ import annotations

import streamlit as st

ICONS: dict[str, str] = {
    "core_ok": (
        '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#00D4FF" '
        'stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9.5"/>'
        '<circle cx="12" cy="12" r="5.5" stroke-opacity="0.55"/>'
        '<circle cx="12" cy="12" r="2" fill="#00D4FF"/>'
        '<path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"/></svg>'
    ),
    "core_alert": (
        '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#FF2A4B" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9.5"/>'
        '<circle cx="12" cy="12" r="5.5" stroke-opacity="0.6"/>'
        '<circle cx="12" cy="12" r="2" fill="#FF2A4B"/>'
        '<path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"/></svg>'
    ),
    "cpu": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/>'
        '<path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg>'
    ),
    "mem": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="2" y="6" width="20" height="12" rx="2"/>'
        '<path d="M6 10v4M10 10v4M14 10v4M18 10v4M6 18v2M10 18v2M14 18v2M18 18v2"/></svg>'
    ),
    "disk": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
        '<ellipse cx="12" cy="5" rx="9" ry="3"/>'
        '<path d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/>'
        '<path d="M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3"/></svg>'
    ),
    "net": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>'
    ),
    "radar": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#00D4FF" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/>'
        '<path d="M12 3v4M12 12l6-4"/></svg>'
    ),
    "crosshair": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#FFB800" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/>'
        '<line x1="22" y1="12" x2="18" y2="12"/><line x1="6" y1="12" x2="2" y2="12"/>'
        '<line x1="12" y1="6" x2="12" y2="2"/><line x1="12" y1="22" x2="12" y2="18"/></svg>'
    ),
    "layers": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#FFB800" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'
    ),
    "terminal": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#00D4FF" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>'
    ),
    "check": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#00D4FF" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="20 6 9 17 4 12"/></svg>'
    ),
}

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --bg-bay: #06070B;
    --bg-panel: rgba(12, 15, 24, 0.92);
    --bg-surface: #0C101A;
    --border-bay: #1B2436;
    --text-primary: #EDF2F7;
    --text-secondary: #9AA8BD;
    --text-muted: #64748B;
    --hud-cyan: #00D4FF;
    --hud-gold: #FFB800;
    --hud-crimson: #FF2A4B;
}

/* Precision Diagnostic Garage Backdrop */
[data-testid="stAppViewContainer"] {
    background-color: var(--bg-bay);
    background-image:
        radial-gradient(circle at 12% 4%, rgba(255, 42, 75, 0.055), transparent 34%),
        radial-gradient(circle at 86% 6%, rgba(0, 212, 255, 0.08), transparent 38%),
        radial-gradient(circle at 50% 0%, rgba(255, 184, 0, 0.045), transparent 44%),
        linear-gradient(to right, rgba(0, 212, 255, 0.03) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(0, 212, 255, 0.03) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 32px 32px, 32px 32px;
}

[data-testid="stHeader"] { background: transparent; }

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--text-primary);
}

code, pre, .mono {
    font-family: 'JetBrains Mono', ui-monospace, monospace !important;
    font-variant-numeric: tabular-nums;
}

#MainMenu, footer {
    visibility: hidden;
    height: 0;
}

/* Keep sidebar expand button visible when collapsed */
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    color: var(--hud-cyan) !important;
}

/* Prevent Streamlit from dimming/fading the UI during reruns */
[data-stale="true"],
[data-testid="stAppViewContainer"] [data-stale="true"],
.element-container[data-stale="true"] {
    opacity: 1 !important;
    transition: none !important;
}

[data-testid="stMain"] .block-container {
    padding-top: 1rem;
    padding-bottom: 2.4rem;
    padding-left: 2rem;
    padding-right: 2rem;
    max-width: 1440px;
}

[data-testid="stSidebar"] {
    background-color: #080A11;
    border-right: 1px solid rgba(255, 184, 0, 0.16);
}

[data-testid="stSidebarUserContent"] {
    padding: 1.2rem 1.1rem !important;
}

/* Machined Nav & Action Buttons with Sweep Animation */
@keyframes navShimmer {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

@keyframes beaconPulse {
    0% { transform: scale(0.95); opacity: 0.9; }
    70% { transform: scale(2.1); opacity: 0; }
    100% { transform: scale(2.1); opacity: 0; }
}

@keyframes scanSweep {
    0% { transform: translateX(-100%); opacity: 0; }
    20% { opacity: 0.45; }
    80% { opacity: 0.45; }
    100% { transform: translateX(100%); opacity: 0; }
}

@keyframes growBar {
    from { width: 0%; }
}

@keyframes fadeSlideDown {
    from { opacity: 0; transform: translateY(-6px); }
    to { opacity: 1; transform: translateY(0); }
}

div[data-testid="stMain"] .stButton > button {
    font-family: 'Chakra Petch', sans-serif !important;
    font-weight: 600 !important;
    letter-spacing: 0.04em !important;
    border-radius: 5px !important;
    position: relative !important;
    overflow: hidden !important;
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.2s ease, box-shadow 0.25s ease, background 0.25s ease !important;
}

div[data-testid="stMain"] .stButton > button::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(110deg, transparent 25%, rgba(0, 212, 255, 0.16) 50%, transparent 75%);
    transform: translateX(-120%);
    transition: transform 0.45s ease;
    pointer-events: none;
}

div[data-testid="stMain"] .stButton > button:hover::after {
    transform: translateX(120%);
}

div[data-testid="stMain"] .stButton > button[kind="secondary"] {
    background: rgba(12, 16, 26, 0.92) !important;
    border: 1px solid #1E293B !important;
    color: #9AA8BD !important;
}

div[data-testid="stMain"] .stButton > button[kind="secondary"]:hover {
    border-color: rgba(0, 212, 255, 0.55) !important;
    color: #EDF2F7 !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(0, 212, 255, 0.10) !important;
}

div[data-testid="stMain"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, rgba(0, 212, 255, 0.18), rgba(255, 184, 0, 0.15)) !important;
    border: 1px solid var(--hud-cyan) !important;
    border-bottom: 2px solid var(--hud-gold) !important;
    color: #FFFFFF !important;
    box-shadow: 0 0 18px rgba(0, 212, 255, 0.16) !important;
}

div[data-testid="stMain"] .stButton > button[kind="primary"]:hover {
    box-shadow: 0 0 26px rgba(0, 212, 255, 0.32) !important;
    transform: translateY(-2px);
}

/* Custom Top Navbar with Animated Shimmer Rail */
.top-navbar {
    background: linear-gradient(90deg, rgba(12, 15, 24, 0.96), rgba(9, 12, 19, 0.96));
    border: 1px solid rgba(0, 212, 255, 0.24);
    border-radius: 6px;
    padding: 11px 16px;
    margin-bottom: 12px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    position: relative;
    overflow: hidden;
    animation: fadeSlideDown 0.35s ease-out;
}

.top-navbar::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: linear-gradient(90deg, var(--hud-gold), var(--hud-cyan), var(--hud-gold));
    background-size: 200% 100%;
    animation: navShimmer 4.5s ease infinite;
}

.nav-brand {
    display: flex;
    align-items: center;
    gap: 12px;
}

.nav-logo-ring {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(0, 212, 255, 0.18), rgba(0, 212, 255, 0.02));
    border: 1px solid rgba(0, 212, 255, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
}

.nav-logo-ring::after {
    content: "";
    position: absolute;
    inset: -3px;
    border-radius: 50%;
    border: 1px dashed rgba(0, 212, 255, 0.38);
    animation: spinSlow 14s linear infinite;
}

.nav-logo-ring.alert {
    background: radial-gradient(circle, rgba(255, 42, 75, 0.22), rgba(255, 42, 75, 0.03));
    border-color: rgba(255, 42, 75, 0.55);
}

.nav-logo-ring.alert::after {
    border-color: rgba(255, 42, 75, 0.45);
}

.nav-title {
    font-family: 'Chakra Petch', sans-serif;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.05em;
    color: var(--text-primary);
    line-height: 1.1;
}

.nav-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px;
    color: var(--hud-gold);
    letter-spacing: 0.08em;
}

.nav-status {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    font-family: 'Chakra Petch', sans-serif;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.07em;
    padding: 5px 12px;
    border-radius: 4px;
}

.nav-status.ok {
    color: var(--hud-cyan);
    background: rgba(0, 212, 255, 0.09);
    border: 1px solid rgba(0, 212, 255, 0.32);
}

.nav-status.alert {
    color: var(--hud-crimson);
    background: rgba(255, 42, 75, 0.12);
    border: 1px solid rgba(255, 42, 75, 0.4);
}

.pulse-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
    position: relative;
}

.pulse-dot::after {
    content: "";
    position: absolute;
    inset: -2px;
    border-radius: 50%;
    animation: beaconPulse 1.8s ease-out infinite;
}

.pulse-dot.ok { background: var(--hud-cyan); box-shadow: 0 0 8px var(--hud-cyan); }
.pulse-dot.ok::after { border: 1.5px solid var(--hud-cyan); }
.pulse-dot.alert { background: var(--hud-crimson); box-shadow: 0 0 8px var(--hud-crimson); }
.pulse-dot.alert::after { border: 1.5px solid var(--hud-crimson); }

/* SaaS Landing Page */
.hero-bay {
    background: linear-gradient(145deg, rgba(14, 18, 29, 0.94), rgba(7, 9, 15, 0.96));
    border: 1px solid rgba(0, 212, 255, 0.24);
    border-top: 2px solid var(--hud-gold);
    border-radius: 8px;
    padding: 34px 34px;
    margin: 10px 0 18px 0;
    position: relative;
    overflow: hidden;
    animation: fadeSlideUp 0.4s ease-out;
}

.hero-bay::after {
    content: "";
    position: absolute;
    top: 0;
    bottom: 0;
    width: 45%;
    background: linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.045), transparent);
    animation: scanSweep 5.5s ease-in-out infinite;
    pointer-events: none;
}

.hero-bay-kicker {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11.5px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--hud-gold);
    margin-bottom: 10px;
}

.hero-bay-title {
    font-family: 'Chakra Petch', sans-serif;
    font-size: 38px;
    font-weight: 700;
    line-height: 1.12;
    letter-spacing: 0.01em;
    color: var(--text-primary);
    margin: 0 0 14px 0;
    max-width: 780px;
}

.hero-bay-desc {
    font-size: 15.5px;
    line-height: 1.6;
    color: var(--text-secondary);
    max-width: 740px;
    margin: 0 0 6px 0;
}

.bay-grid-3 {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin: 18px 0 18px 0;
}

.bay-card {
    background: var(--bg-panel);
    border: 1px solid var(--border-bay);
    border-top: 2px solid rgba(0, 212, 255, 0.35);
    border-radius: 6px;
    padding: 18px 18px;
    transition: transform 0.22s ease, border-color 0.22s ease;
    animation: fadeSlideUp 0.45s ease-out backwards;
}

.bay-card:nth-child(1) { animation-delay: 0.06s; }
.bay-card:nth-child(2) { animation-delay: 0.14s; }
.bay-card:nth-child(3) { animation-delay: 0.22s; }
.bay-card:hover { transform: translateY(-3px); border-color: rgba(0, 212, 255, 0.45); }

.bay-step-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px;
    letter-spacing: 0.1em;
    color: var(--hud-gold);
    text-transform: uppercase;
    margin-bottom: 6px;
}

.bay-card-title {
    font-family: 'Chakra Petch', sans-serif;
    font-size: 17px;
    font-weight: 600;
    color: var(--text-primary);
    margin-bottom: 6px;
}

.bay-card-body {
    font-size: 13.5px;
    line-height: 1.55;
    color: var(--text-secondary);
}

.spec-strip {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
}

.spec-item {
    background: rgba(10, 13, 21, 0.85);
    border: 1px solid var(--border-bay);
    border-radius: 5px;
    padding: 11px 14px;
    animation: fadeSlideUp 0.45s ease-out backwards;
}

.spec-item:nth-child(1) { animation-delay: 0.10s; }
.spec-item:nth-child(2) { animation-delay: 0.16s; }
.spec-item:nth-child(3) { animation-delay: 0.22s; }
.spec-item:nth-child(4) { animation-delay: 0.28s; }

/* Animated Nav Bar Tabs (Zero-Fade Instant Client-Side Switching) */
@keyframes tabActivate {
    0% { transform: scale(0.97); box-shadow: 0 0 0 rgba(0, 212, 255, 0); }
    50% { transform: scale(1.015); box-shadow: 0 0 22px rgba(0, 212, 255, 0.28); }
    100% { transform: scale(1); box-shadow: 0 0 14px rgba(0, 212, 255, 0.14); }
}

@keyframes tabLineGrow {
    from { transform: scaleX(0.15); opacity: 0.4; }
    to { transform: scaleX(1); opacity: 1; }
}

.stTabs [data-baseweb="tab-list"] {
    background: rgba(10, 14, 23, 0.90);
    border: 1px solid rgba(0, 212, 255, 0.20);
    border-radius: 7px;
    padding: 6px;
    gap: 8px;
    margin-bottom: 12px;
}

.stTabs [data-baseweb="tab-highlight"] {
    display: none !important;
}

.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}

.stTabs [data-baseweb="tab"] {
    flex: 1 1 0;
    justify-content: center;
    font-family: 'Chakra Petch', sans-serif !important;
    font-size: 13.5px !important;
    font-weight: 600 !important;
    letter-spacing: 0.05em !important;
    color: #9AA8BD !important;
    background: rgba(15, 20, 32, 0.65) !important;
    border: 1px solid #1B2436 !important;
    border-radius: 5px !important;
    padding: 10px 16px !important;
    position: relative !important;
    overflow: hidden !important;
    transition: transform 0.18s ease, border-color 0.2s ease, color 0.2s ease, background 0.25s ease !important;
}

.stTabs [data-baseweb="tab"]::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(110deg, transparent 25%, rgba(0, 212, 255, 0.15) 50%, transparent 75%);
    transform: translateX(-120%);
    transition: transform 0.45s ease;
    pointer-events: none;
}

.stTabs [data-baseweb="tab"]:hover {
    color: #EDF2F7 !important;
    border-color: rgba(0, 212, 255, 0.5) !important;
    transform: translateY(-1px);
}

.stTabs [data-baseweb="tab"]:hover::after {
    transform: translateX(120%);
}

.stTabs [data-baseweb="tab"]:active {
    transform: scale(0.97) !important;
}

.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: #FFFFFF !important;
    background: linear-gradient(135deg, rgba(0, 212, 255, 0.16), rgba(255, 184, 0, 0.12)) !important;
    border: 1px solid var(--hud-cyan) !important;
    animation: tabActivate 0.32s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.stTabs [data-baseweb="tab"][aria-selected="true"]::before {
    content: "";
    position: absolute;
    left: 10%;
    right: 10%;
    bottom: 0;
    height: 2.5px;
    background: linear-gradient(90deg, var(--hud-cyan), var(--hud-gold));
    border-radius: 2px;
    animation: tabLineGrow 0.3s ease-out forwards;
}

/* Boot Calibration Animation (Full-Screen Launch Overlay) */
@keyframes spinSlow {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}

@keyframes spinRev {
    from { transform: rotate(360deg); }
    to { transform: rotate(0deg); }
}

@keyframes fillProgress {
    0% { width: 6%; }
    45% { width: 62%; }
    100% { width: 100%; }
}

@keyframes fadeSlideUp {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes laserDrop {
    0% { top: -4%; opacity: 0; }
    15% { opacity: 0.75; }
    85% { opacity: 0.75; }
    100% { top: 104%; opacity: 0; }
}

@keyframes coreBreathe {
    0%, 100% { transform: scale(0.95); box-shadow: 0 0 24px rgba(0, 212, 255, 0.45); }
    50% { transform: scale(1.08); box-shadow: 0 0 42px rgba(0, 212, 255, 0.78); }
}

.boot-fullscreen {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    z-index: 999999;
    background-color: #05070C;
    background-image:
        radial-gradient(circle at 50% 44%, rgba(0, 212, 255, 0.14), transparent 46%),
        radial-gradient(circle at 20% 80%, rgba(255, 184, 0, 0.08), transparent 40%),
        linear-gradient(to right, rgba(0, 212, 255, 0.04) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(0, 212, 255, 0.04) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
    overflow: hidden;
}

.boot-laser {
    position: absolute;
    left: 0;
    right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.75), rgba(255, 184, 0, 0.8), rgba(0, 212, 255, 0.75), transparent);
    box-shadow: 0 0 18px rgba(0, 212, 255, 0.55);
    animation: laserDrop 2.0s ease-in-out infinite;
    pointer-events: none;
}

.hud-corner {
    position: absolute;
    width: 34px;
    height: 34px;
    border-color: rgba(255, 184, 0, 0.65);
    border-style: solid;
    pointer-events: none;
}
.hud-corner.tl { top: 24px; left: 24px; border-width: 2px 0 0 2px; }
.hud-corner.tr { top: 24px; right: 24px; border-width: 2px 2px 0 0; }
.hud-corner.bl { bottom: 24px; left: 24px; border-width: 0 0 2px 2px; }
.hud-corner.br { bottom: 24px; right: 24px; border-width: 0 2px 2px 0; }

.boot-stage {
    width: 100%;
    max-width: 680px;
    background: rgba(10, 14, 24, 0.88);
    border: 1px solid rgba(0, 212, 255, 0.30);
    border-top: 2px solid var(--hud-gold);
    border-radius: 10px;
    padding: 38px 34px;
    text-align: center;
    box-shadow: 0 0 60px rgba(0, 212, 255, 0.12);
    animation: fadeSlideUp 0.35s ease-out;
    position: relative;
}

.boot-rings {
    position: relative;
    width: 136px;
    height: 136px;
    margin: 0 auto 24px auto;
}

.ring-outer {
    position: absolute;
    inset: 0;
    border-radius: 50%;
    border: 2px dashed rgba(0, 212, 255, 0.6);
    animation: spinSlow 5s linear infinite;
}

.ring-mid {
    position: absolute;
    inset: 14px;
    border-radius: 50%;
    border: 2px solid rgba(255, 184, 0, 0.72);
    border-top-color: transparent;
    border-bottom-color: transparent;
    animation: spinRev 2.2s linear infinite;
}

.ring-inner {
    position: absolute;
    inset: 28px;
    border-radius: 50%;
    border: 1.5px solid rgba(0, 212, 255, 0.5);
    border-left-color: transparent;
    animation: spinSlow 1.6s linear infinite;
}

.ring-core {
    position: absolute;
    inset: 46px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(0, 212, 255, 0.72), rgba(0, 212, 255, 0.12));
    animation: coreBreathe 1.4s ease-in-out infinite;
}

.boot-title {
    font-family: 'Chakra Petch', sans-serif;
    font-size: 21px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--text-primary);
    margin-bottom: 6px;
}

.boot-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: var(--hud-cyan);
    margin-bottom: 18px;
}

.boot-bar-track {
    width: 100%;
    height: 6px;
    background: #121726;
    border-radius: 3px;
    overflow: hidden;
    margin-bottom: 16px;
}

.boot-bar-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--hud-cyan), var(--hud-gold));
    animation: fillProgress 1.9s ease-in-out forwards;
}

.boot-checks {
    text-align: left;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11.5px;
    color: var(--text-secondary);
    background: rgba(6, 7, 11, 0.72);
    border: 1px solid var(--border-bay);
    border-radius: 5px;
    padding: 10px 14px;
    line-height: 1.75;
}

.boot-checks div {
    animation: fadeSlideUp 0.35s ease-out backwards;
}
.boot-checks div:nth-child(1) { animation-delay: 0.1s; }
.boot-checks div:nth-child(2) { animation-delay: 0.45s; }
.boot-checks div:nth-child(3) { animation-delay: 0.8s; }
.boot-checks div:nth-child(4) { animation-delay: 1.15s; }

/* Plain-English Summary Callout */
.summary-banner {
    background: var(--bg-panel);
    border: 1px solid var(--border-bay);
    border-left: 3px solid var(--hud-cyan);
    border-radius: 6px;
    padding: 12px 16px;
    margin: 6px 0 14px 0;
    font-size: 13.5px;
    line-height: 1.5;
    color: var(--text-secondary);
    animation: fadeSlideUp 0.35s ease-out;
}

.summary-banner.alert {
    border-left-color: var(--hud-crimson);
    background: rgba(255, 42, 75, 0.05);
}

.summary-banner strong { color: var(--text-primary); }

/* Subsystem Quick-Glance Grid */
.subsys-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 12px;
}

.subsys-card {
    background: var(--bg-panel);
    border: 1px solid var(--border-bay);
    border-radius: 6px;
    padding: 12px 14px;
    transition: transform 0.2s ease, border-color 0.2s ease;
    animation: fadeSlideUp 0.4s ease-out backwards;
}

.subsys-card:nth-child(1) { animation-delay: 0.05s; }
.subsys-card:nth-child(2) { animation-delay: 0.11s; }
.subsys-card:nth-child(3) { animation-delay: 0.17s; }
.subsys-card:nth-child(4) { animation-delay: 0.23s; }
.subsys-card:hover { transform: translateY(-2px); }

.subsys-card.CRITICAL { border-left: 3px solid var(--hud-crimson); border-color: rgba(255, 42, 75, 0.32); }
.subsys-card.WARNING { border-left: 3px solid var(--hud-gold); border-color: rgba(255, 184, 0, 0.32); }
.subsys-card.HEALTHY { border-left: 3px solid var(--hud-cyan); border-color: rgba(0, 212, 255, 0.24); }

.subsys-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 6px;
}

.subsys-name {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-family: 'Chakra Petch', sans-serif;
    font-size: 13.5px;
    font-weight: 600;
    color: var(--text-primary);
}

.subsys-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    font-weight: 600;
    padding: 2px 6px;
    border-radius: 3px;
    letter-spacing: 0.06em;
}

.subsys-tag.CRITICAL { color: var(--hud-crimson); background: rgba(255, 42, 75, 0.14); }
.subsys-tag.WARNING { color: var(--hud-gold); background: rgba(255, 184, 0, 0.14); }
.subsys-tag.HEALTHY { color: var(--hud-cyan); background: rgba(0, 212, 255, 0.12); }

.subsys-desc {
    font-size: 11.5px;
    color: var(--text-muted);
    margin-bottom: 9px;
    line-height: 1.35;
}

.subsys-bar-track {
    width: 100%;
    height: 5px;
    background: #121726;
    border-radius: 3px;
    overflow: hidden;
    margin-bottom: 6px;
}

.subsys-bar-fill {
    height: 100%;
    border-radius: 3px;
    animation: growBar 0.7s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.subsys-foot {
    display: flex;
    justify-content: space-between;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: var(--text-secondary);
}

/* KPI Strip */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 16px;
}

.kpi-cell {
    background: var(--bg-panel);
    border: 1px solid var(--border-bay);
    border-top: 1px solid rgba(255, 184, 0, 0.25);
    border-radius: 6px;
    padding: 11px 14px;
    animation: fadeSlideUp 0.45s ease-out backwards;
}

.kpi-cell:nth-child(1) { animation-delay: 0.08s; }
.kpi-cell:nth-child(2) { animation-delay: 0.14s; }
.kpi-cell:nth-child(3) { animation-delay: 0.20s; }
.kpi-cell:nth-child(4) { animation-delay: 0.26s; }

.kpi-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--hud-gold);
    margin-bottom: 4px;
}

.kpi-value {
    font-family: 'Chakra Petch', sans-serif;
    font-size: 22px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    color: var(--text-primary);
    line-height: 1.15;
}

.kpi-sub {
    font-size: 11.5px;
    color: var(--text-secondary);
    margin-top: 3px;
}

/* Section Headers */
.section-head {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 4px 0 2px 0;
}

.section-title {
    font-family: 'Chakra Petch', sans-serif;
    font-size: 15.5px;
    font-weight: 600;
    color: var(--text-primary);
    letter-spacing: 0.02em;
}

.section-help {
    font-size: 12.5px;
    color: var(--text-secondary);
    margin-bottom: 10px;
}

.sidebar-label {
    display: flex;
    align-items: center;
    gap: 7px;
    font-family: 'Chakra Petch', sans-serif;
    font-size: 12.5px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--hud-gold);
    margin: 6px 0 8px 0;
}

.artifact-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    padding: 5px 0;
    border-bottom: 1px solid #161D2E;
    color: var(--text-secondary);
}

.artifact-ok { color: var(--hud-cyan); }

/* Pipeline Diagram */
.pipeline-flow {
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    gap: 8px;
    margin: 10px 0 18px 0;
}

.pipe-node {
    flex: 1 1 150px;
    background: var(--bg-panel);
    border: 1px solid var(--border-bay);
    border-top: 2px solid rgba(0, 212, 255, 0.35);
    border-radius: 6px;
    padding: 11px 12px;
    animation: fadeSlideUp 0.4s ease-out backwards;
}

.pipe-node:nth-child(1) { animation-delay: 0.05s; }
.pipe-node:nth-child(2) { animation-delay: 0.11s; }
.pipe-node:nth-child(3) { animation-delay: 0.17s; }
.pipe-node:nth-child(4) { animation-delay: 0.23s; }
.pipe-node:nth-child(5) { animation-delay: 0.29s; }

.pipe-step {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    color: var(--hud-gold);
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

.pipe-name {
    font-family: 'Chakra Petch', sans-serif;
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary);
    margin: 3px 0;
}

.pipe-detail {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: var(--text-secondary);
}

@media (max-width: 960px) {
    .bay-grid-3 { grid-template-columns: 1fr; }
    .subsys-grid, .kpi-grid, .spec-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
"""


def inject_theme() -> None:
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def render_html(html: str) -> None:
    """Strip indentation and blank lines so CommonMark never turns HTML into a code block."""
    cleaned = "\n".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)
