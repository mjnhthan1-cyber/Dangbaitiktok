"""Mode B: Deterministic 1080x1920 30fps iOS/Android Vietnamese UI Simulator via Playwright + FFmpeg."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from .config import load_config

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1080px;
    height: 1920px;
    overflow: hidden;
    font-family: "Noto Sans", "DejaVu Sans", -apple-system, BlinkMacSystemFont, sans-serif;
    background: #0b1220;
    color: #fff;
  }

  .stage {
    position: relative;
    width: 1080px;
    height: 1920px;
    background:
      radial-gradient(circle at 22% 18%, rgba(40, 120, 220, 0.28), transparent 45%),
      radial-gradient(circle at 80% 78%, rgba(255, 130, 45, 0.20), transparent 48%),
      linear-gradient(165deg, #101829 0%, #1a2438 48%, #0d1322 100%);
    overflow: hidden;
  }

  .stage.danger {
    background:
      radial-gradient(circle at 50% 35%, rgba(255, 92, 51, 0.30), transparent 52%),
      radial-gradient(circle at 20% 80%, rgba(30, 90, 180, 0.22), transparent 50%),
      linear-gradient(165deg, #171019 0%, #241625 50%, #0e0e18 100%);
  }

  .stage.success {
    background:
      radial-gradient(circle at 50% 35%, rgba(34, 197, 94, 0.26), transparent 52%),
      radial-gradient(circle at 80% 80%, rgba(56, 189, 248, 0.22), transparent 50%),
      linear-gradient(165deg, #0b1a1e 0%, #102530 50%, #09131c 100%);
  }

  /* Subtle studio grid */
  .studio-grid {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
    background-size: 64px 64px;
    pointer-events: none;
  }

  /* Top area (y: 0..375) kept clean for @tombietne pill subtitle overlay */
  .step-badge {
    position: absolute;
    top: 345px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.18);
    color: #dbeafe;
    font-size: 24px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    padding: 8px 24px;
    border-radius: 999px;
    backdrop-filter: blur(8px);
    z-index: 5;
  }

  /* Phone chassis */
  .phone-wrap {
    position: absolute;
    top: 412px;
    left: 50%;
    transform: translateX(-50%);
    width: 724px;
    height: 1360px;
    z-index: 3;
  }

  .phone-chassis {
    position: relative;
    width: 100%;
    height: 100%;
    border-radius: 78px;
    padding: 18px;
    background: linear-gradient(145deg, #4b5563 0%, #1f2937 45%, #374151 100%);
    box-shadow:
      0 36px 90px rgba(0, 0, 0, 0.65),
      inset 0 2px 3px rgba(255, 255, 255, 0.35),
      inset 0 -2px 4px rgba(0, 0, 0, 0.5);
  }

  .side-btn {
    position: absolute;
    background: #6b7280;
    border-radius: 6px;
  }
  .side-btn.vol-up { left: -9px; top: 270px; width: 9px; height: 96px; }
  .side-btn.vol-dn { left: -9px; top: 390px; width: 9px; height: 96px; }
  .side-btn.power  { right: -9px; top: 330px; width: 9px; height: 135px; }

  .phone-screen {
    position: relative;
    width: 100%;
    height: 100%;
    border-radius: 62px;
    overflow: hidden;
    background: #f2f3f7;
    color: #111827;
    display: flex;
    flex-direction: column;
  }

  .phone-screen.dark-ui {
    background: linear-gradient(180deg, #0f172a 0%, #172033 100%);
    color: #f8fafc;
  }

  /* Status bar */
  .status-bar {
    height: 76px;
    padding: 20px 38px 0 38px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 26px;
    font-weight: 700;
    position: relative;
    flex-shrink: 0;
  }
  .notch-ios {
    position: absolute;
    top: 18px;
    left: 50%;
    transform: translateX(-50%);
    width: 196px;
    height: 44px;
    background: #05070b;
    border-radius: 24px;
  }
  .punch-android {
    position: absolute;
    top: 22px;
    left: 50%;
    transform: translateX(-50%);
    width: 28px;
    height: 28px;
    background: #090d16;
    border-radius: 50%;
    box-shadow: inset 0 0 0 3px #1f2937;
  }
  .status-icons {
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 22px;
  }
  .battery-pill {
    display: inline-flex;
    align-items: center;
    border: 2.5px solid currentColor;
    border-radius: 7px;
    padding: 2px 4px;
    font-size: 18px;
    font-weight: 800;
    line-height: 1;
  }

  /* Settings navigation header */
  .nav-header {
    padding: 18px 34px 16px 34px;
    display: flex;
    align-items: center;
    gap: 16px;
    flex-shrink: 0;
  }
  .nav-back {
    font-size: 38px;
    font-weight: 700;
    color: #2563eb;
    line-height: 1;
  }
  .nav-title {
    font-size: 40px;
    font-weight: 800;
    letter-spacing: -0.5px;
    color: #0f172a;
  }
  .nav-sub {
    padding: 0 34px 14px 34px;
    font-size: 23px;
    color: #64748b;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  /* Settings list group */
  .settings-body {
    padding: 6px 24px 30px 24px;
    display: flex;
    flex-direction: column;
    gap: 18px;
    flex: 1;
  }
  .settings-card {
    background: #ffffff;
    border-radius: 30px;
    overflow: hidden;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.06);
  }
  .settings-row {
    position: relative;
    display: flex;
    align-items: center;
    padding: 24px 26px;
    gap: 20px;
    border-bottom: 1.5px solid #edf0f5;
    transition: background-color 0.1s;
  }
  .settings-row:last-child { border-bottom: none; }
  .row-icon {
    width: 58px;
    height: 58px;
    border-radius: 16px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 30px;
    flex-shrink: 0;
    color: #fff;
    font-weight: 700;
  }
  .row-text { flex: 1; min-width: 0; }
  .row-title {
    font-size: 30px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.25;
  }
  .row-desc {
    font-size: 22px;
    color: #64748b;
    margin-top: 4px;
    line-height: 1.3;
  }
  .row-chevron {
    font-size: 34px;
    color: #94a3b8;
    font-weight: 600;
  }

  /* Highlight box (Signature orange border like @tombietne) */
  .settings-row.highlighted {
    background: rgba(255, 122, 26, 0.10);
  }
  .highlight-ring {
    position: absolute;
    inset: 4px 8px;
    border: 6px solid #ff7a1a;
    border-radius: 22px;
    box-shadow: 0 0 22px rgba(255, 122, 26, 0.55);
    pointer-events: none;
  }

  /* Toggle switch */
  .toggle-track {
    width: 102px;
    height: 58px;
    border-radius: 999px;
    background: #cbd5e1;
    position: relative;
    flex-shrink: 0;
  }
  .toggle-knob {
    position: absolute;
    top: 5px;
    left: 5px;
    width: 48px;
    height: 48px;
    border-radius: 50%;
    background: #ffffff;
    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.22);
  }

  /* Tap ripple indicator */
  .tap-ripple {
    position: absolute;
    width: 84px;
    height: 84px;
    border-radius: 50%;
    border: 6px solid #ff7a1a;
    background: rgba(255, 122, 26, 0.25);
    pointer-events: none;
    z-index: 20;
    transform: translate(-50%, -50%);
  }

  /* Lock screen & Quick Settings */
  .lock-screen {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 46px 34px 36px 34px;
    background: linear-gradient(175deg, #1b2a4a 0%, #3a2d4c 48%, #221c35 100%);
    color: #fff;
  }
  .lock-date { font-size: 28px; opacity: 0.9; font-weight: 600; margin-top: 12px; }
  .lock-time { font-size: 138px; font-weight: 800; line-height: 1.02; letter-spacing: -3px; margin-top: 8px; }
  .alert-banner {
    margin-top: 40px;
    width: 100%;
    background: rgba(239, 68, 68, 0.22);
    border: 3px solid rgba(248, 113, 113, 0.85);
    border-radius: 28px;
    padding: 26px 28px;
    text-align: center;
  }
  .alert-banner.ok {
    background: rgba(34, 197, 94, 0.20);
    border-color: rgba(74, 222, 128, 0.85);
  }
  .alert-title { font-size: 34px; font-weight: 800; margin-bottom: 10px; }
  .alert-body { font-size: 25px; line-height: 1.4; opacity: 0.95; }

  .qs-grid {
    margin-top: 34px;
    width: 100%;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 18px;
  }
  .qs-tile {
    position: relative;
    background: rgba(255, 255, 255, 0.13);
    border-radius: 28px;
    padding: 26px 14px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    text-align: center;
  }
  .qs-tile.active-orange { background: #f97316; color: #fff; }
  .qs-tile.active-blue { background: #2563eb; color: #fff; }
  .qs-tile.locked { background: rgba(15, 23, 42, 0.72); border: 2px solid rgba(148,163,184,0.4); }
  .qs-icon { font-size: 42px; }
  .qs-label { font-size: 22px; font-weight: 700; line-height: 1.2; }

  /* PIN pad / Power twist */
  .pin-area {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 24px 40px;
    gap: 28px;
    background: linear-gradient(180deg, #0f172a 0%, #1e1b2e 100%);
  }
  .pin-title { font-size: 34px; font-weight: 800; color: #f8fafc; text-align: center; }
  .pin-dots { display: flex; gap: 20px; }
  .pin-dot { width: 22px; height: 22px; border-radius: 50%; border: 3px solid #94a3b8; }
  .pin-pad {
    display: grid;
    grid-template-columns: repeat(3, 128px);
    gap: 22px;
    margin-top: 8px;
  }
  .pin-key {
    width: 128px;
    height: 128px;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.12);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 48px;
    font-weight: 700;
    color: #fff;
  }

  /* Side button pulse overlay (outside phone screen) */
  .btn-pulse {
    position: absolute;
    border-radius: 50%;
    border: 7px solid #ff7a1a;
    background: rgba(255, 122, 26, 0.18);
    pointer-events: none;
    z-index: 30;
    transform: translate(-50%, -50%);
  }

  /* Radar offline tracking scene */
  .radar-screen {
    flex: 1;
    position: relative;
    background:
      radial-gradient(circle at 50% 48%, #16304c 0%, #0d1b2d 65%, #08111e 100%);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 36px;
  }
  .map-grid {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(56, 189, 248, 0.12) 2px, transparent 2px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.12) 2px, transparent 2px);
    background-size: 72px 72px;
  }
  .radar-ring {
    position: absolute;
    top: 46%;
    left: 50%;
    border-radius: 50%;
    border: 5px solid rgba(56, 200, 255, 0.85);
    transform: translate(-50%, -50%);
  }
  .radar-pin {
    position: relative;
    z-index: 5;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 18px;
  }
  .pin-badge {
    width: 150px;
    height: 150px;
    border-radius: 50%;
    background: linear-gradient(135deg, #ef4444, #f97316);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 74px;
    box-shadow: 0 18px 44px rgba(239, 68, 68, 0.55);
  }
  .radar-card {
    position: relative;
    z-index: 6;
    margin-top: 38px;
    width: 100%;
    background: rgba(15, 23, 42, 0.88);
    border: 2px solid rgba(56, 200, 255, 0.55);
    border-radius: 26px;
    padding: 26px 28px;
    text-align: center;
  }
  .radar-card-title { font-size: 34px; font-weight: 800; color: #38c8ff; }
  .radar-card-desc { font-size: 25px; color: #e2e8f0; margin-top: 10px; line-height: 1.4; }

  /* Summary / CTA scene */
  .summary-screen {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 40px 34px;
    gap: 24px;
    background: linear-gradient(175deg, #0d2329 0%, #102a3b 55%, #0a1622 100%);
    color: #fff;
  }
  .check-circle {
    width: 140px;
    height: 140px;
    border-radius: 50%;
    background: linear-gradient(135deg, #22c55e, #10b981);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 72px;
    box-shadow: 0 14px 40px rgba(34, 197, 94, 0.45);
  }
  .summary-heading { font-size: 40px; font-weight: 800; text-align: center; line-height: 1.25; }
  .summary-list { width: 100%; display: flex; flex-direction: column; gap: 16px; margin-top: 8px; }
  .summary-item {
    background: rgba(255,255,255,0.10);
    border: 2px solid rgba(56, 200, 255, 0.4);
    border-radius: 22px;
    padding: 20px 24px;
    font-size: 28px;
    font-weight: 700;
    display: flex;
    align-items: center;
    gap: 16px;
  }
  .cta-pill {
    margin-top: 16px;
    background: linear-gradient(90deg, #ff7a1a, #f97316);
    color: #fff;
    font-size: 29px;
    font-weight: 800;
    padding: 20px 34px;
    border-radius: 999px;
    box-shadow: 0 12px 30px rgba(249, 115, 22, 0.45);
    text-align: center;
  }

  /* Technical footnote bar (same style as @tombietne bottom disclaimer) */
  .footnote-bar {
    position: absolute;
    bottom: 84px;
    left: 50%;
    transform: translateX(-50%);
    width: 920px;
    background: rgba(8, 15, 28, 0.88);
    border: 2px solid rgba(148, 163, 184, 0.45);
    border-radius: 22px;
    padding: 18px 28px;
    text-align: center;
    font-size: 26px;
    font-weight: 600;
    line-height: 1.38;
    color: #f1f5f9;
    z-index: 40;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
  }
</style>
</head>
<body>
<div id="root"></div>
<script>
const ICON_COLORS = {
  blue: "#2563eb",
  green: "#22c55e",
  orange: "#f97316",
  red: "#ef4444",
  purple: "#8b5cf6",
  teal: "#0ea5e9",
  slate: "#475569",
  amber: "#eab308",
};

function easeOutCubic(x) {
  const c = Math.max(0, Math.min(1, x));
  return 1 - Math.pow(1 - c, 3);
}

function lerp(a, b, t) {
  return a + (b - a) * Math.max(0, Math.min(1, t));
}

function renderStatusBar(platform, dark) {
  const notch = platform === "ios"
    ? '<div class="notch-ios"></div>'
    : '<div class="punch-android"></div>';
  const color = dark ? "#f8fafc" : "#0f172a";
  return `
    <div class="status-bar" style="color:${color}">
      <span>9:41</span>
      ${notch}
      <div class="status-icons">
        <span>5G</span>
        <span class="battery-pill">92</span>
      </div>
    </div>
  `;
}

function renderSettingsScene(scene, p) {
  const enter = easeOutCubic(p / 0.22);
  const toggleP = easeOutCubic((p - 0.42) / 0.26);
  const rippleP = (p >= 0.36 && p <= 0.62) ? (p - 0.36) / 0.26 : -1;

  const rowsHtml = (scene.rows || []).map((row, idx) => {
    const isHi = idx === scene.highlight_index;
    const bgColor = ICON_COLORS[row.color || "blue"] || ICON_COLORS.blue;
    let rightHtml = '<span class="row-chevron">›</span>';
    if (row.kind === "toggle") {
      const fromOn = !!row.from_on;
      const toOn = row.to_on !== undefined ? !!row.to_on : fromOn;
      const stateVal = isHi ? lerp(fromOn ? 1 : 0, toOn ? 1 : 0, toggleP) : (fromOn ? 1 : 0);
      const knobX = lerp(5, 49, stateVal);
      const trackBg = stateVal > 0.5
        ? (scene.platform === "ios" ? "#22c55e" : "#2563eb")
        : "#cbd5e1";
      rightHtml = `
        <div class="toggle-track" style="background:${trackBg}">
          <div class="toggle-knob" style="left:${knobX.toFixed(1)}px"></div>
        </div>
      `;
    } else if (row.value) {
      rightHtml = `<span style="font-size:25px;color:#64748b;font-weight:600;margin-right:8px">${row.value}</span><span class="row-chevron">›</span>`;
    }

    const hiRing = (isHi && p >= 0.16)
      ? `<div class="highlight-ring" style="opacity:${easeOutCubic((p - 0.16) / 0.18).toFixed(2)}"></div>`
      : "";
    const ripple = (isHi && rippleP >= 0)
      ? `<div class="tap-ripple" style="right:${row.kind === 'toggle' ? '26px' : '110px'};top:50%;transform:translate(0,-50%) scale(${lerp(0.55, 1.55, rippleP).toFixed(2)});opacity:${(1 - rippleP).toFixed(2)}"></div>`
      : "";

    return `
      <div class="settings-row ${isHi ? 'highlighted' : ''}">
        <div class="row-icon" style="background:${bgColor}">${row.icon || '⚙'}</div>
        <div class="row-text">
          <div class="row-title">${row.title}</div>
          ${row.desc ? `<div class="row-desc">${row.desc}</div>` : ''}
        </div>
        ${rightHtml}
        ${hiRing}
        ${ripple}
      </div>
    `;
  }).join("");

  const translateY = lerp(42, 0, enter);
  return `
    ${renderStatusBar(scene.platform || "android", false)}
    <div style="transform:translateY(${translateY.toFixed(1)}px);opacity:${enter.toFixed(2)};display:flex;flex-direction:column;flex:1">
      <div class="nav-header">
        ${scene.show_back !== false ? '<span class="nav-back">‹</span>' : ''}
        <div class="nav-title">${scene.header || "Cài đặt"}</div>
      </div>
      ${scene.section_label ? `<div class="nav-sub">${scene.section_label}</div>` : ''}
      <div class="settings-body">
        <div class="settings-card">${rowsHtml}</div>
      </div>
    </div>
  `;
}

function renderQuickSettingsScene(scene, p) {
  const enter = easeOutCubic(p / 0.25);
  const pulse = 0.5 + 0.5 * Math.sin(p * Math.PI * 4);
  const tiles = (scene.tiles || []).map((t, idx) => {
    const isHi = idx === scene.highlight_index;
    const cls = t.state === "orange" ? "active-orange" : (t.state === "blue" ? "active-blue" : (t.state === "locked" ? "locked" : ""));
    const ring = isHi ? `<div class="highlight-ring" style="inset:-4px;border-radius:30px;opacity:${(0.65 + 0.35 * pulse).toFixed(2)}"></div>` : "";
    return `
      <div class="qs-tile ${cls}">
        <div class="qs-icon">${t.icon || '●'}</div>
        <div class="qs-label">${t.label}</div>
        ${ring}
      </div>
    `;
  }).join("");

  return `
    ${renderStatusBar(scene.platform || "android", true)}
    <div class="lock-screen" style="opacity:${enter.toFixed(2)}">
      <div class="lock-date">${scene.date_label || "Thứ Tư, 30 tháng 12"}</div>
      <div class="lock-time" style="font-size:108px">9:41</div>
      <div class="qs-grid">${tiles}</div>
      ${scene.banner_title ? `
        <div class="alert-banner ${scene.banner_ok ? 'ok' : ''}">
          <div class="alert-title">${scene.banner_title}</div>
          <div class="alert-body">${scene.banner_body || ''}</div>
        </div>
      ` : ''}
    </div>
  `;
}

function renderPowerTwistScene(scene, p) {
  const keys = ["1","2","3","4","5","6","7","8","9","Khẩn","0","Hủy"];
  return `
    ${renderStatusBar(scene.platform || "android", true)}
    <div class="pin-area">
      <div style="font-size:54px">🔒</div>
      <div class="pin-title">${scene.prompt_title || "Nhập mã PIN để tắt nguồn"}</div>
      <div class="pin-dots">
        <div class="pin-dot"></div><div class="pin-dot"></div>
        <div class="pin-dot"></div><div class="pin-dot"></div>
        <div class="pin-dot"></div><div class="pin-dot"></div>
      </div>
      <div class="pin-pad">
        ${keys.map(k => `<div class="pin-key" style="${k.length > 1 ? 'font-size:26px;background:transparent' : ''}">${k}</div>`).join("")}
      </div>
      ${scene.banner_title ? `
        <div class="alert-banner" style="margin-top:8px;padding:18px 22px">
          <div class="alert-title" style="font-size:28px;margin-bottom:4px">${scene.banner_title}</div>
          <div class="alert-body" style="font-size:22px">${scene.banner_body || ''}</div>
        </div>
      ` : ''}
    </div>
  `;
}

function renderRadarScene(scene, p) {
  const r1 = lerp(160, 620, (p * 1.4) % 1);
  const o1 = Math.max(0, 1 - ((p * 1.4) % 1));
  const r2 = lerp(160, 620, ((p * 1.4) + 0.5) % 1);
  const o2 = Math.max(0, 1 - (((p * 1.4) + 0.5) % 1));
  const pinScale = 0.94 + 0.08 * Math.sin(p * Math.PI * 4);
  return `
    ${renderStatusBar(scene.platform || "android", true)}
    <div class="radar-screen">
      <div class="map-grid"></div>
      <div class="radar-ring" style="width:${r1.toFixed(0)}px;height:${r1.toFixed(0)}px;opacity:${o1.toFixed(2)}"></div>
      <div class="radar-ring" style="width:${r2.toFixed(0)}px;height:${r2.toFixed(0)}px;opacity:${o2.toFixed(2)}"></div>
      <div class="radar-pin" style="transform:scale(${pinScale.toFixed(3)})">
        <div class="pin-badge">📍</div>
      </div>
      <div class="radar-card">
        <div class="radar-card-title">${scene.card_title || "Đang phát tín hiệu ngoại tuyến"}</div>
        <div class="radar-card-desc">${scene.card_desc || ""}</div>
      </div>
    </div>
  `;
}

function renderSummaryScene(scene, p) {
  const enter = easeOutCubic(p / 0.28);
  const items = (scene.items || []).map(it => `
    <div class="summary-item"><span style="color:#4ade80;font-size:34px">✔</span><span>${it}</span></div>
  `).join("");
  return `
    ${renderStatusBar(scene.platform || "android", true)}
    <div class="summary-screen" style="opacity:${enter.toFixed(2)};transform:translateY(${lerp(28, 0, enter).toFixed(1)}px)">
      <div class="check-circle">✓</div>
      <div class="summary-heading">${scene.heading || "Bảo vệ máy hoàn tất!"}</div>
      <div class="summary-list">${items}</div>
      ${scene.cta_text ? `<div class="cta-pill">${scene.cta_text}</div>` : ''}
    </div>
  `;
}

window.renderScene = function(scene, progress) {
  const p = Math.max(0, Math.min(1, progress));
  const mood = scene.mood || "";
  const isDark = ["quick_settings", "power_twist", "radar_map", "summary_cta"].includes(scene.type);
  let inner = "";
  if (scene.type === "quick_settings") inner = renderQuickSettingsScene(scene, p);
  else if (scene.type === "power_twist") inner = renderPowerTwistScene(scene, p);
  else if (scene.type === "radar_map") inner = renderRadarScene(scene, p);
  else if (scene.type === "summary_cta") inner = renderSummaryScene(scene, p);
  else inner = renderSettingsScene(scene, p);

  let sidePulses = "";
  if (scene.type === "power_twist") {
    const k1 = lerp(70, 175, (p * 2.2) % 1);
    const op1 = Math.max(0, 1 - ((p * 2.2) % 1));
    sidePulses = `
      <div class="btn-pulse" style="left:-6px;top:380px;width:${k1.toFixed(0)}px;height:${k1.toFixed(0)}px;opacity:${op1.toFixed(2)}"></div>
      <div class="btn-pulse" style="right:-6px;top:395px;width:${k1.toFixed(0)}px;height:${k1.toFixed(0)}px;opacity:${op1.toFixed(2)}"></div>
    `;
  }

  document.getElementById("root").innerHTML = `
    <div class="stage ${mood}">
      <div class="studio-grid"></div>
      ${scene.step_badge ? `<div class="step-badge">${scene.step_badge}</div>` : ''}
      <div class="phone-wrap">
        <div class="phone-chassis">
          <div class="side-btn vol-up"></div>
          <div class="side-btn vol-dn"></div>
          <div class="side-btn power"></div>
          <div class="phone-screen ${isDark ? 'dark-ui' : ''}">${inner}</div>
          ${sidePulses}
        </div>
      </div>
      ${scene.footnote ? `<div class="footnote-bar">${scene.footnote}</div>` : ''}
    </div>
  `;
};
</script>
</body>
</html>
"""


def _is_continuous_scene(scene_type: str) -> bool:
    return scene_type in {"radar_map", "power_twist", "quick_settings"}


def render_phone_video(
    scenes: list[dict[str, Any]],
    scene_timings: list[dict[str, Any]],
    master_audio: Path,
    out_mp4: Path,
    work_dir: Path,
    platform: str = "android",
) -> Path:
    """Render deterministic 1080x1920 30fps video of phone UI scenes + master audio."""
    cfg = load_config()["video"]
    width = int(cfg["width"])
    height = int(cfg["height"])
    fps = int(cfg["fps"])

    html_path = work_dir / "phone_stage.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(HTML_TEMPLATE, encoding="utf-8")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-i",
        str(master_audio),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        cfg["video_codec"],
        "-preset",
        "medium",
        "-crf",
        str(cfg["crf"]),
        "-pix_fmt",
        cfg["pixel_format"],
        "-c:a",
        cfg["audio_codec"],
        "-b:a",
        cfg["audio_bitrate"],
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]

    proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto(html_path.resolve().as_uri(), wait_until="load")

        for idx, (scene, timing) in enumerate(zip(scenes, scene_timings)):
            sc = dict(scene)
            sc.setdefault("platform", platform)
            n_frames = max(1, int(round(timing["duration"] * fps)))

            if _is_continuous_scene(sc.get("type", "")):
                # Render a crisp 1.5s loop (30 unique frames @ 20fps cadence, or 45 frames @ 30fps)
                loop_frames = min(n_frames, int(fps * 1.5))
                loop_bufs: list[bytes] = []
                for lf in range(loop_frames):
                    prog = lf / max(1, loop_frames - 1)
                    page.evaluate("([s, p]) => window.renderScene(s, p)", [sc, prog])
                    loop_bufs.append(page.screenshot(type="jpeg", quality=92))
                for f in range(n_frames):
                    proc.stdin.write(loop_bufs[f % loop_frames])
            else:
                # Active motion bursts (enter: 0..0.24, tap/toggle: 0.35..0.70), reuse static buffers in holds
                last_buf: bytes | None = None
                for f in range(n_frames):
                    prog = f / max(1, n_frames - 1)
                    in_motion = (prog <= 0.25) or (0.35 <= prog <= 0.72) or (f == 0) or (f == n_frames - 1)
                    if in_motion or last_buf is None:
                        page.evaluate("([s, p]) => window.renderScene(s, p)", [sc, prog])
                        last_buf = page.screenshot(type="jpeg", quality=92)
                    proc.stdin.write(last_buf)

        browser.close()

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg phone simulator encoding failed (code {ret}): {stderr_out[-1200:]}")
    return out_mp4
