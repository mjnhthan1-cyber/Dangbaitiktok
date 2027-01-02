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
      radial-gradient(circle at 22% 16%, rgba(225, 29, 46, 0.26), transparent 44%),
      radial-gradient(circle at 82% 82%, rgba(255, 255, 255, 0.08), transparent 48%),
      linear-gradient(165deg, #090a0f 0%, #12141c 50%, #07080c 100%);
    overflow: hidden;
  }

  .stage.danger {
    background:
      radial-gradient(circle at 50% 34%, rgba(225, 29, 46, 0.38), transparent 52%),
      radial-gradient(circle at 18% 82%, rgba(185, 28, 28, 0.22), transparent 48%),
      linear-gradient(165deg, #12070a 0%, #1d0c11 50%, #09080c 100%);
  }

  .stage.success {
    background:
      radial-gradient(circle at 50% 32%, rgba(225, 29, 46, 0.22), transparent 50%),
      radial-gradient(circle at 80% 78%, rgba(255, 255, 255, 0.10), transparent 48%),
      linear-gradient(165deg, #0a0c10 0%, #141720 52%, #08090d 100%);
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

  /* Top area (y: 0..340) kept clean for pill subtitle overlay */
  .step-badge {
    position: absolute;
    top: 345px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(225, 29, 46, 0.18);
    border: 1.5px solid rgba(225, 29, 46, 0.72);
    color: #ffffff;
    font-size: 24px;
    font-weight: 800;
    letter-spacing: 1px;
    text-transform: uppercase;
    padding: 8px 26px;
    border-radius: 999px;
    backdrop-filter: blur(8px);
    z-index: 5;
  }

  /* Feature D: Subtle branded watermark in TikTok top-right safe zone */
  .brand-watermark {
    position: absolute;
    top: 48px;
    right: 42px;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 8px 18px;
    border-radius: 999px;
    background: rgba(11, 13, 18, 0.56);
    border: 1.5px solid rgba(255, 255, 255, 0.16);
    color: rgba(255, 255, 255, 0.78);
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 0.4px;
    z-index: 8;
    pointer-events: none;
  }
  .brand-watermark-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #e11d2e;
    box-shadow: 0 0 8px rgba(225, 29, 46, 0.9);
  }

  /* Upgrade #2: 3-second animated 3D/Studio zoom-in Hook scene (safe margin, zero text clip) */
  .hook-visual-wrap {
    position: relative;
    flex: 1;
    width: 100%;
    overflow: hidden;
    background: #07080c;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 12px 14px;
  }
  .hook-visual-img {
    width: 100%;
    height: 100%;
    object-fit: contain;
    transform-origin: center center;
    border-radius: 24px;
  }
  .hook-visual-card {
    position: absolute;
    left: 28px;
    right: 28px;
    bottom: 44px;
    background: rgba(11, 13, 18, 0.88);
    border: 3px solid #e11d2e;
    border-radius: 26px;
    padding: 22px 24px;
    box-shadow: 0 18px 46px rgba(225, 29, 46, 0.35);
    text-align: center;
  }
  .hook-visual-kicker {
    display: inline-block;
    background: #e11d2e;
    color: #ffffff;
    font-size: 21px;
    font-weight: 800;
    padding: 6px 18px;
    border-radius: 999px;
    letter-spacing: 0.8px;
    margin-bottom: 12px;
    text-transform: uppercase;
  }
  .hook-visual-title {
    font-size: 36px;
    font-weight: 900;
    color: #ffffff;
    line-height: 1.22;
  }
  .hook-visual-sub {
    font-size: 23px;
    color: #e2e8f0;
    margin-top: 8px;
    line-height: 1.35;
  }

  /* Upgrade #3: Split Compare Component (fills 75-85% of phone screen with large legible cards) */
  .split-compare-body {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 32px;
    padding: 36px 28px 48px 28px;
  }
  .compare-card {
    border-radius: 30px;
    padding: 32px 28px;
    background: rgba(255, 255, 255, 0.06);
    border: 3.5px solid rgba(255, 255, 255, 0.16);
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .compare-card.bad {
    background: rgba(225, 29, 46, 0.15);
    border-color: #e11d2e;
    box-shadow: 0 14px 36px rgba(225, 29, 46, 0.28);
  }
  .compare-card.good {
    background: rgba(34, 197, 94, 0.14);
    border-color: #22c55e;
    box-shadow: 0 14px 36px rgba(34, 197, 94, 0.24);
  }
  .compare-card.info {
    background: rgba(59, 130, 246, 0.14);
    border-color: #3b82f6;
    box-shadow: 0 14px 36px rgba(59, 130, 246, 0.24);
  }
  .compare-head {
    display: flex;
    align-items: center;
    gap: 16px;
    font-size: 34px;
    font-weight: 900;
    color: #ffffff;
    line-height: 1.22;
  }
  .compare-badge {
    width: 56px;
    height: 56px;
    border-radius: 18px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 28px;
    font-weight: 900;
    color: #ffffff;
    flex-shrink: 0;
  }
  .compare-point {
    font-size: 26px;
    color: #f8fafc;
    line-height: 1.45;
    padding-left: 6px;
    font-weight: 600;
  }

  /* Lesson L003: Full-bleed 9:16 Cinematic B-Roll Scene (no phone chassis) */
  .full-broll-bg {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    transform-origin: center center;
  }
  .full-broll-grad {
    position: absolute;
    inset: 0;
    background: linear-gradient(
      180deg,
      rgba(9, 10, 15, 0.72) 0%,
      rgba(9, 10, 15, 0.14) 24%,
      rgba(9, 10, 15, 0.08) 70%,
      rgba(9, 10, 15, 0.88) 100%
    );
    pointer-events: none;
  }
  .full-broll-tag {
    position: absolute;
    bottom: 138px;
    left: 50%;
    transform: translateX(-50%);
    max-width: 90%;
    background: rgba(11, 13, 18, 0.84);
    border: 2.5px solid #e11d2e;
    border-radius: 24px;
    padding: 18px 34px;
    color: #ffffff;
    font-size: 30px;
    font-weight: 800;
    text-align: center;
    box-shadow: 0 14px 40px rgba(0, 0, 0, 0.65);
    z-index: 6;
  }

  /* Lesson L003: Realistic Safari icloud.com/find interactive screen */
  .safari-bar {
    margin: 6px 24px 12px 24px;
    background: #e5e7eb;
    border-radius: 18px;
    padding: 14px 20px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    font-size: 26px;
    font-weight: 700;
    color: #111827;
  }
  .icloud-map {
    position: relative;
    flex: 1;
    background:
      linear-gradient(rgba(15, 23, 42, 0.08) 1.5px, transparent 1.5px),
      linear-gradient(90deg, rgba(15, 23, 42, 0.08) 1.5px, transparent 1.5px),
      radial-gradient(circle at 50% 48%, #dbeafe 0%, #e2e8f0 65%, #cbd5e1 100%);
    background-size: 56px 56px, 56px 56px, 100% 100%;
    overflow: hidden;
  }
  .icloud-road-h {
    position: absolute; left: 0; right: 0; height: 22px; background: rgba(255,255,255,0.85);
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
  }
  .icloud-road-v {
    position: absolute; top: 0; bottom: 0; width: 22px; background: rgba(255,255,255,0.85);
    box-shadow: 2px 0 6px rgba(0,0,0,0.08);
  }
  .icloud-pin-pulse {
    position: absolute;
    top: 46%; left: 50%;
    border-radius: 50%;
    border: 5px solid #e11d2e;
    background: rgba(225, 29, 46, 0.18);
    transform: translate(-50%, -50%);
  }
  .icloud-pin-dot {
    position: absolute;
    top: 46%; left: 50%;
    width: 68px; height: 68px;
    border-radius: 50%;
    background: #e11d2e;
    border: 6px solid #ffffff;
    box-shadow: 0 10px 26px rgba(225, 29, 46, 0.55);
    transform: translate(-50%, -50%);
    display: flex; align-items: center; justify-content: center;
    font-size: 32px; color: #fff;
  }
  .icloud-sheet {
    background: #ffffff;
    border-top-left-radius: 34px;
    border-top-right-radius: 34px;
    padding: 28px 26px 34px 26px;
    box-shadow: 0 -14px 40px rgba(0, 0, 0, 0.18);
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .icloud-btn {
    position: relative;
    border-radius: 22px;
    padding: 24px 22px;
    text-align: center;
    font-size: 30px;
    font-weight: 800;
    transition: transform 0.1s;
  }
  .icloud-btn.lost-red { background: #e11d2e; color: #ffffff; box-shadow: 0 10px 24px rgba(225, 29, 46, 0.35); }
  .icloud-btn.lost-green { background: #16a34a; color: #ffffff; box-shadow: 0 10px 24px rgba(22, 163, 74, 0.35); }
  .icloud-btn.erase-gray { background: #f3f4f6; color: #374151; border: 2px solid #d1d5db; }
  .icloud-btn.erase-forbid { background: rgba(225, 29, 46, 0.12); color: #991b1b; border: 5px solid #e11d2e; }
  .forbid-badge {
    margin-top: 8px;
    font-size: 21px;
    font-weight: 800;
    color: #e11d2e;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  /* Lesson L003: Face ID blocked modal overlay */
  .faceid-backdrop {
    position: absolute;
    inset: 0;
    background: rgba(9, 10, 15, 0.55);
    backdrop-filter: blur(6px);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 32px;
    z-index: 25;
  }
  .faceid-modal {
    width: 100%;
    background: #ffffff;
    border-radius: 34px;
    padding: 38px 30px;
    text-align: center;
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.42);
    border: 4px solid #e11d2e;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;
  }
  .faceid-icon-box {
    width: 104px;
    height: 104px;
    border-radius: 26px;
    border: 6px solid #e11d2e;
    background: rgba(225, 29, 46, 0.10);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 56px;
    font-weight: 900;
    color: #e11d2e;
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
    background: linear-gradient(145deg, #3f3f46 0%, #18181b 45%, #27272a 100%);
    box-shadow:
      0 36px 90px rgba(0, 0, 0, 0.78),
      inset 0 2px 3px rgba(255, 255, 255, 0.35),
      inset 0 -2px 4px rgba(0, 0, 0, 0.6);
  }

  .side-btn {
    position: absolute;
    background: #52525b;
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
    background: #f2f2f7;
    color: #09090b;
    display: flex;
    flex-direction: column;
  }

  .phone-screen.dark-ui {
    background: linear-gradient(180deg, #0b0d12 0%, #141720 100%);
    color: #ffffff;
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
    background: #000000;
    border-radius: 24px;
  }
  .punch-android {
    position: absolute;
    top: 22px;
    left: 50%;
    transform: translateX(-50%);
    width: 28px;
    height: 28px;
    background: #050507;
    border-radius: 50%;
    box-shadow: inset 0 0 0 3px #27272a;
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
    color: #007aff;
    line-height: 1;
  }
  .nav-title {
    font-size: 40px;
    font-weight: 800;
    letter-spacing: -0.5px;
    color: #09090b;
  }
  .nav-sub {
    padding: 0 34px 14px 34px;
    font-size: 23px;
    color: #6b7280;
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
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.06);
  }
  .settings-row {
    position: relative;
    display: flex;
    align-items: center;
    padding: 24px 26px;
    gap: 20px;
    border-bottom: 1.5px solid #eceef2;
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
    color: #09090b;
    line-height: 1.25;
  }
  .row-desc {
    font-size: 22px;
    color: #6b7280;
    margin-top: 4px;
    line-height: 1.3;
  }
  .row-chevron {
    font-size: 34px;
    color: #9ca3af;
    font-weight: 600;
  }

  /* Highlight box (Premium tech-red border) */
  .settings-row {
    transition: transform 0.08s, opacity 0.08s, background-color 0.08s;
  }
  .settings-row.highlighted {
    background: rgba(225, 29, 46, 0.09);
  }
  .settings-row.pressed {
    background: rgba(225, 29, 46, 0.18);
  }
  .settings-row.spotlight-focus {
    background: #ffffff;
    box-shadow: 0 14px 36px rgba(225, 29, 46, 0.24), 0 0 0 2px rgba(225, 29, 46, 0.35);
    border-radius: 22px;
    z-index: 12;
  }
  .highlight-ring {
    position: absolute;
    inset: 4px 8px;
    border: 6px solid #e11d2e;
    border-radius: 22px;
    box-shadow: 0 0 22px rgba(225, 29, 46, 0.55);
    pointer-events: none;
  }
  .svg-circle-overlay {
    position: absolute;
    inset: 2px 6px;
    width: calc(100% - 12px);
    height: calc(100% - 4px);
    pointer-events: none;
    z-index: 15;
    overflow: visible;
  }

  /* Toggle switch */
  .toggle-track {
    width: 102px;
    height: 58px;
    border-radius: 999px;
    background: #d1d5db;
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

  /* Kiểu A: Glowing touch dot + expanding ripple */
  .tap-ripple {
    position: absolute;
    width: 86px;
    height: 86px;
    border-radius: 50%;
    border: 6px solid #e11d2e;
    background: rgba(225, 29, 46, 0.22);
    pointer-events: none;
    z-index: 20;
    transform: translate(-50%, -50%);
  }
  .touch-dot {
    position: absolute;
    width: 30px;
    height: 30px;
    border-radius: 50%;
    background: #e11d2e;
    border: 4px solid #ffffff;
    box-shadow: 0 0 20px rgba(225, 29, 46, 0.95), 0 4px 12px rgba(0, 0, 0, 0.4);
    pointer-events: none;
    z-index: 24;
    transform: translate(-50%, -50%);
  }

  /* Lock screen & Quick Settings */
  .lock-screen {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 46px 34px 36px 34px;
    background: linear-gradient(175deg, #111318 0%, #1c1014 52%, #0b0c10 100%);
    color: #fff;
  }
  .lock-date { font-size: 28px; opacity: 0.9; font-weight: 600; margin-top: 12px; }
  .lock-time { font-size: 138px; font-weight: 800; line-height: 1.02; letter-spacing: -3px; margin-top: 8px; }
  .alert-banner {
    margin-top: 40px;
    width: 100%;
    background: rgba(225, 29, 46, 0.22);
    border: 3px solid rgba(255, 77, 87, 0.88);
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
    background: rgba(255, 255, 255, 0.11);
    border-radius: 28px;
    padding: 26px 14px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    text-align: center;
  }
  .qs-tile.active-orange { background: #e11d2e; color: #fff; }
  .qs-tile.active-blue { background: #007aff; color: #fff; }
  .qs-tile.locked { background: rgba(11, 13, 18, 0.78); border: 2px solid rgba(255,255,255,0.28); }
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
    background: linear-gradient(180deg, #0b0c10 0%, #190d11 100%);
  }
  .pin-title { font-size: 34px; font-weight: 800; color: #ffffff; text-align: center; }
  .pin-dots { display: flex; gap: 20px; }
  .pin-dot { width: 22px; height: 22px; border-radius: 50%; border: 3px solid #9ca3af; }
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
    border: 7px solid #e11d2e;
    background: rgba(225, 29, 46, 0.22);
    pointer-events: none;
    z-index: 30;
    transform: translate(-50%, -50%);
  }

  /* Radar offline tracking scene */
  .radar-screen {
    flex: 1;
    position: relative;
    background:
      radial-gradient(circle at 50% 48%, #261016 0%, #12131a 65%, #090a0f 100%);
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
      linear-gradient(rgba(255, 255, 255, 0.08) 2px, transparent 2px),
      linear-gradient(90deg, rgba(255, 255, 255, 0.08) 2px, transparent 2px);
    background-size: 72px 72px;
  }
  .radar-ring {
    position: absolute;
    top: 46%;
    left: 50%;
    border-radius: 50%;
    border: 5px solid rgba(255, 77, 87, 0.85);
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
    background: linear-gradient(135deg, #e11d2e, #b91c1c);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 74px;
    box-shadow: 0 18px 44px rgba(225, 29, 46, 0.55);
  }
  .radar-card {
    position: relative;
    z-index: 6;
    margin-top: 38px;
    width: 100%;
    background: rgba(11, 13, 18, 0.90);
    border: 2px solid rgba(225, 29, 46, 0.70);
    border-radius: 26px;
    padding: 26px 28px;
    text-align: center;
  }
  .radar-card-title { font-size: 34px; font-weight: 800; color: #ff4d57; }
  .radar-card-desc { font-size: 25px; color: #f3f4f6; margin-top: 10px; line-height: 1.4; }

  /* Summary / CTA scene */
  .summary-screen {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 40px 34px;
    gap: 24px;
    background: linear-gradient(175deg, #111318 0%, #1c0f13 55%, #090a0f 100%);
    color: #fff;
  }
  .check-circle {
    width: 140px;
    height: 140px;
    border-radius: 50%;
    background: linear-gradient(135deg, #e11d2e, #b91c1c);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 72px;
    box-shadow: 0 14px 40px rgba(225, 29, 46, 0.48);
  }
  .summary-heading { font-size: 40px; font-weight: 800; text-align: center; line-height: 1.25; }
  .summary-list { width: 100%; display: flex; flex-direction: column; gap: 16px; margin-top: 8px; }
  .summary-item {
    background: rgba(255,255,255,0.08);
    border: 2px solid rgba(255, 255, 255, 0.22);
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
    background: linear-gradient(90deg, #e11d2e, #b91c1c);
    color: #fff;
    font-size: 29px;
    font-weight: 800;
    padding: 20px 34px;
    border-radius: 999px;
    box-shadow: 0 12px 30px rgba(225, 29, 46, 0.50);
    text-align: center;
  }

  /* Technical footnote bar (same style as @tombietne bottom disclaimer) */
  .footnote-bar {
    position: absolute;
    bottom: 84px;
    left: 50%;
    transform: translateX(-50%);
    width: 920px;
    background: rgba(8, 10, 14, 0.90);
    border: 2px solid rgba(225, 29, 46, 0.55);
    border-radius: 22px;
    padding: 18px 28px;
    text-align: center;
    font-size: 26px;
    font-weight: 600;
    line-height: 1.38;
    color: #f8fafc;
    z-index: 40;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.65);
  }

  /* Realistic iOS Home / App Grid */
  .ios-home {
    flex: 1;
    background: linear-gradient(160deg, #171923 0%, #241218 52%, #0d0f15 100%);
    padding: 36px 34px 28px 34px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .ios-search-pill {
    background: rgba(255,255,255,0.14);
    border-radius: 24px;
    padding: 16px 26px;
    font-size: 25px;
    color: rgba(255,255,255,0.82);
    text-align: center;
    font-weight: 600;
  }
  .app-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 28px 18px;
    margin-top: 26px;
  }
  .app-item {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    padding: 10px 4px;
    border-radius: 24px;
  }
  .app-icon {
    width: 112px;
    height: 112px;
    border-radius: 26px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 46px;
    font-weight: 900;
    color: #fff;
    box-shadow: 0 10px 24px rgba(0,0,0,0.4);
  }
  .app-name { font-size: 22px; color: #f8fafc; font-weight: 600; text-align: center; }
  .ios-dock {
    background: rgba(255,255,255,0.14);
    border-radius: 40px;
    padding: 20px 24px;
    display: flex;
    justify-content: space-around;
  }
  .dock-icon {
    width: 96px; height: 96px; border-radius: 24px;
    display: flex; align-items: center; justify-content: center;
    font-size: 42px; color: #fff; font-weight: 800;
  }

  /* Realistic TikTok Player + Share Sheet + Native iOS Alert */
  .tt-player {
    flex: 1;
    position: relative;
    background: linear-gradient(180deg, #16181f 0%, #242733 48%, #0e1015 100%);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .tt-top-tabs {
    display: flex;
    justify-content: center;
    gap: 32px;
    padding: 18px 0;
    font-size: 26px;
    font-weight: 700;
    color: rgba(255,255,255,0.65);
  }
  .tt-top-tabs .active { color: #fff; border-bottom: 4px solid #fff; padding-bottom: 6px; }
  .tt-sidebar {
    position: absolute;
    right: 22px;
    bottom: 240px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 26px;
    z-index: 4;
  }
  .tt-action {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    font-size: 20px;
    font-weight: 700;
    color: #fff;
    padding: 8px;
    border-radius: 18px;
  }
  .tt-action-icon {
    width: 66px; height: 66px; border-radius: 50%;
    background: rgba(255,255,255,0.14);
    display: flex; align-items: center; justify-content: center;
    font-size: 32px;
  }
  .tt-video-card {
    margin: 24px 36px auto 36px;
    background: rgba(255,255,255,0.06);
    border: 1.5px solid rgba(255,255,255,0.12);
    border-radius: 28px;
    padding: 36px 28px;
    text-align: center;
  }
  .tt-share-sheet {
    position: absolute;
    left: 0; right: 0; bottom: 0;
    background: #ffffff;
    color: #111827;
    border-radius: 34px 34px 0 0;
    padding: 24px 26px 38px 26px;
    box-shadow: 0 -16px 50px rgba(0,0,0,0.55);
    z-index: 12;
  }
  .sheet-title { text-align: center; font-size: 27px; font-weight: 800; color: #111827; margin-bottom: 22px; }
  .sheet-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
  .sheet-app {
    position: relative;
    display: flex; flex-direction: column; align-items: center; gap: 10px;
    padding: 10px 4px; border-radius: 20px;
  }
  .sheet-circle {
    width: 86px; height: 86px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 38px; font-weight: 900; color: #fff;
  }
  .sheet-name { font-size: 20px; font-weight: 700; color: #1f2937; text-align: center; }

  /* Native iOS System Alert Dialog */
  .ios-alert-backdrop {
    position: absolute;
    inset: 0;
    background: rgba(0,0,0,0.55);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 25;
  }
  .ios-alert-box {
    width: 540px;
    background: rgba(248, 249, 252, 0.97);
    color: #09090b;
    border-radius: 30px;
    overflow: hidden;
    box-shadow: 0 24px 60px rgba(0,0,0,0.55);
  }
  .ios-alert-body {
    padding: 36px 28px 30px 28px;
    text-align: center;
    font-size: 30px;
    font-weight: 700;
    line-height: 1.35;
  }
  .ios-alert-btns {
    display: grid;
    grid-template-columns: 1fr 1fr;
    border-top: 1.5px solid #d1d5db;
  }
  .ios-alert-btn {
    position: relative;
    padding: 24px 12px;
    text-align: center;
    font-size: 30px;
    font-weight: 600;
    color: #007aff;
  }
  .ios-alert-btn:first-child { border-right: 1.5px solid #d1d5db; }
  .ios-alert-btn.primary { font-weight: 800; }

  /* Realistic Facebook App Switch & Performance Evaluation */
  .fb-screen {
    flex: 1;
    background: #f0f2f5;
    color: #050505;
    display: flex;
    flex-direction: column;
  }
  .fb-topbar {
    background: #ffffff;
    padding: 18px 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1.5px solid #e4e6eb;
  }
  .fb-logo { font-size: 44px; font-weight: 900; color: #1877f2; letter-spacing: -1.2px; }
  .fb-composer {
    background: #ffffff;
    margin-top: 12px;
    padding: 20px 26px;
    display: flex;
    align-items: center;
    gap: 16px;
    font-size: 24px;
    color: #65676b;
  }
  .fb-avatar-dot { width: 58px; height: 58px; border-radius: 50%; background: #e4e6eb; }
  .eval-stack {
    padding: 26px;
    display: flex;
    flex-direction: column;
    gap: 20px;
    margin-top: 10px;
  }
  .eval-card {
    background: #ffffff;
    border-radius: 26px;
    padding: 26px;
    border-left: 10px solid #22c55e;
    box-shadow: 0 8px 24px rgba(0,0,0,0.08);
  }
  .eval-card.bad { border-left-color: #e11d2e; }
  .eval-head { font-size: 31px; font-weight: 800; color: #09090b; margin-bottom: 8px; }
  .eval-body { font-size: 24px; color: #374151; line-height: 1.38; }

  /* Authentic iOS Software Update Screen */
  .ios-update-card {
    background: #ffffff;
    border-radius: 28px;
    padding: 28px;
    box-shadow: 0 4px 18px rgba(0,0,0,0.06);
  }
  .ios-ver-head { display: flex; align-items: center; gap: 20px; margin-bottom: 18px; }
  .ios-ver-badge {
    width: 82px; height: 82px; border-radius: 20px;
    background: linear-gradient(135deg, #111827, #374151);
    color: #fff; font-size: 28px; font-weight: 900;
    display: flex; align-items: center; justify-content: center;
  }
  .ios-btn-primary {
    margin-top: 22px;
    background: #007aff;
    color: #ffffff;
    font-size: 28px;
    font-weight: 700;
    text-align: center;
    padding: 20px;
    border-radius: 18px;
  }
  .ios-teaser-banner {
    margin-top: 20px;
    background: rgba(225, 29, 46, 0.10);
    border: 2.5px solid #e11d2e;
    border-radius: 22px;
    padding: 20px 24px;
    color: #991b1b;
    font-size: 25px;
    font-weight: 800;
    text-align: center;
    line-height: 1.35;
  }

  /* Real channel avatar in summary CTA */
  .channel-avatar-ring {
    width: 176px;
    height: 176px;
    border-radius: 50%;
    padding: 6px;
    background: linear-gradient(135deg, #e11d2e, #facc15);
    box-shadow: 0 16px 44px rgba(225, 29, 46, 0.52);
  }
  .channel-avatar-img {
    width: 100%;
    height: 100%;
    border-radius: 50%;
    object-fit: cover;
    display: block;
    background: #000;
  }
  .channel-handle {
    font-size: 27px;
    font-weight: 800;
    color: #ff4d57;
    letter-spacing: 0.5px;
  }

  /* ===== MOTION ACTION KIT 30FPS (L006) ===== */
  .clock-home-wrap {
    position: relative;
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 36px 28px 44px;
    background: radial-gradient(circle at 50% 42%, #1e293b 0%, #090d16 74%);
    overflow: hidden;
  }
  .clock-bg-grid {
    position: absolute;
    inset: 28px 28px auto 28px;
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 24px;
    opacity: 0.24;
    filter: blur(2px);
    pointer-events: none;
  }
  .clock-bg-app {
    height: 112px;
    border-radius: 26px;
    background: linear-gradient(145deg, rgba(255,255,255,0.22), rgba(255,255,255,0.06));
    border: 1px solid rgba(255,255,255,0.12);
  }
  .clock-hero-box {
    position: relative;
    z-index: 2;
    width: 390px;
    height: 390px;
    border-radius: 86px;
    background: #111318;
    padding: 24px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.72), 0 0 0 4px rgba(255,255,255,0.14);
  }
  .clock-hero-box.running {
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.72), 0 0 0 6px #22c55e, 0 0 44px rgba(34, 197, 94, 0.50);
  }
  .clock-hero-box.frozen {
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.72), 0 0 0 6px #e11d2e, 0 0 48px rgba(225, 29, 46, 0.65);
  }
  .clock-app-label {
    position: relative;
    z-index: 2;
    margin-top: 22px;
    font-size: 36px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: 0.4px;
  }
  .clock-status-pill {
    position: relative;
    z-index: 2;
    margin-top: 26px;
    padding: 16px 32px;
    border-radius: 999px;
    font-size: 26px;
    font-weight: 900;
    letter-spacing: 0.4px;
    display: inline-flex;
    align-items: center;
    gap: 12px;
  }
  .clock-status-pill.ok {
    background: rgba(22, 163, 74, 0.22);
    border: 2.5px solid #22c55e;
    color: #bbf7d0;
  }
  .clock-status-pill.bad {
    background: rgba(225, 29, 46, 0.26);
    border: 2.5px solid #ff4d57;
    color: #fecaca;
  }

  /* Double-tap heart + Taptic Engine vibration */
  .dtap-stage {
    position: relative;
    flex: 1;
    overflow: hidden;
    background: linear-gradient(160deg, #1e1b4b 0%, #312e81 36%, #7f1d1d 72%, #09090b 100%);
  }
  .dtap-bg-img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    filter: brightness(0.85);
  }
  .dtap-right-col {
    position: absolute;
    right: 22px;
    bottom: 180px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 26px;
    z-index: 5;
  }
  .dtap-side-btn {
    width: 72px;
    height: 72px;
    border-radius: 50%;
    background: rgba(0,0,0,0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 36px;
    color: #fff;
    border: 1.5px solid rgba(255,255,255,0.22);
  }
  .dtap-side-btn.liked {
    background: rgba(225, 29, 46, 0.28);
    border-color: #ff4d57;
    color: #ff2e4c;
    box-shadow: 0 0 26px rgba(225, 29, 46, 0.72);
  }
  .dtap-bottom-meta {
    position: absolute;
    left: 24px;
    right: 112px;
    bottom: 34px;
    z-index: 5;
  }
  .dtap-haptic-pill {
    position: absolute;
    left: 50%;
    top: 84px;
    transform: translateX(-50%);
    z-index: 12;
    padding: 14px 28px;
    border-radius: 999px;
    background: rgba(11, 13, 18, 0.88);
    border: 2.5px solid #22c55e;
    color: #bbf7d0;
    font-size: 25px;
    font-weight: 900;
    white-space: nowrap;
    box-shadow: 0 12px 34px rgba(0,0,0,0.55);
  }
  .taptic-arc {
    position: absolute;
    top: 50%;
    width: 56px;
    height: 360px;
    pointer-events: none;
    z-index: 25;
  }

  /* Dialer Keypad + IMEI Barcode Modal */
  .dialer-wrap {
    position: relative;
    flex: 1;
    display: flex;
    flex-direction: column;
    background: #ffffff;
    color: #09090b;
    padding: 26px 36px 34px;
    overflow: hidden;
  }
  .dialer-display {
    height: 150px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 68px;
    font-weight: 700;
    letter-spacing: 5px;
    color: #09090b;
    font-variant-numeric: tabular-nums;
  }
  .dialer-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 24px 36px;
    justify-items: center;
    margin-top: 12px;
  }
  .dialer-key {
    position: relative;
    width: 154px;
    height: 154px;
    border-radius: 50%;
    background: #e5e7eb;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    transition: none;
  }
  .dialer-key.pressed {
    background: #fca5a5;
    box-shadow: 0 0 0 6px #e11d2e, 0 0 34px rgba(225, 29, 46, 0.55);
    transform: scale(0.91);
  }
  .dialer-key-num {
    font-size: 56px;
    font-weight: 600;
    color: #09090b;
    line-height: 1;
  }
  .dialer-key-sub {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 2px;
    color: #4b5563;
    margin-top: 4px;
  }
  .dialer-call-btn {
    margin: 30px auto 0;
    width: 154px;
    height: 154px;
    border-radius: 50%;
    background: #22c55e;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 62px;
    color: #ffffff;
    box-shadow: 0 12px 28px rgba(34, 197, 94, 0.35);
  }
  .imei-modal-sheet {
    position: absolute;
    inset: 0;
    background: #f8fafc;
    z-index: 20;
    display: flex;
    flex-direction: column;
    padding: 24px 30px 32px;
  }
  .imei-modal-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 18px;
    border-bottom: 2px solid #e2e8f0;
  }
  .imei-barcode-card {
    margin-top: 24px;
    background: #ffffff;
    border-radius: 24px;
    border: 3px solid #e11d2e;
    padding: 22px 24px;
    box-shadow: 0 12px 30px rgba(225, 29, 46, 0.14);
  }

  /* Gesture Swipe Multi-Mode */
  .gesture-wrap {
    position: relative;
    flex: 1;
    overflow: hidden;
    background: linear-gradient(160deg, #0f172a 0%, #090d16 100%);
    color: #ffffff;
  }
  .gesture-finger {
    position: absolute;
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: radial-gradient(circle, #ffffff 18%, #ff4d57 58%, rgba(225, 29, 46, 0.25) 100%);
    box-shadow: 0 0 0 10px rgba(225, 29, 46, 0.32), 0 0 34px rgba(225, 29, 46, 0.85);
    transform: translate(-50%, -50%);
    z-index: 30;
  }
  .power-slider-track {
    position: relative;
    width: 580px;
    height: 112px;
    border-radius: 999px;
    background: rgba(255,255,255,0.14);
    border: 2px solid rgba(255,255,255,0.22);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }
  .power-slider-knob {
    position: absolute;
    left: 10px;
    top: 10px;
    width: 92px;
    height: 92px;
    border-radius: 50%;
    background: #ffffff;
    color: #e11d2e;
    font-size: 46px;
    font-weight: 900;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 8px 24px rgba(0,0,0,0.45);
  }
  .stage-overlay-only {
    position: relative;
    width: 1080px;
    height: 1920px;
    background: transparent !important;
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

function mixHexColor(hexA, hexB, t) {
  const k = Math.max(0, Math.min(1, t));
  const a = [parseInt(hexA.slice(1, 3), 16), parseInt(hexA.slice(3, 5), 16), parseInt(hexA.slice(5, 7), 16)];
  const b = [parseInt(hexB.slice(1, 3), 16), parseInt(hexB.slice(3, 5), 16), parseInt(hexB.slice(5, 7), 16)];
  const r = Math.round(a[0] + (b[0] - a[0]) * k);
  const g = Math.round(a[1] + (b[1] - a[1]) * k);
  const bl = Math.round(a[2] + (b[2] - a[2]) * k);
  return `rgb(${r},${g},${bl})`;
}

function renderSvgCircleStroke(drawProgress) {
  const d = Math.max(0, Math.min(1, drawProgress));
  if (d <= 0.01) return "";
  // Perimeter of 1000x160 rounded rect (rx=26) ~ 2280
  const perim = 2280;
  const dashOffset = (perim * (1 - d)).toFixed(1);
  return `
    <svg class="svg-circle-overlay" viewBox="0 0 1000 160" preserveAspectRatio="none">
      <rect x="4" y="4" width="992" height="152" rx="28" ry="28"
            fill="none" stroke="#e11d2e" stroke-width="11"
            stroke-linecap="round"
            stroke-dasharray="${perim}" stroke-dashoffset="${dashOffset}"
            style="filter:drop-shadow(0 0 10px rgba(225,29,46,0.75))" />
    </svg>
  `;
}

function renderSettingsScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 4.0;
  const enterDur = 0.26;
  const enter = easeOutCubic(t / enterDur);
  const actions = Array.isArray(scene.actions) ? scene.actions : [];

  // Fallback highlight index supports both scene.highlight_index and row.highlight === true
  const fallbackHiIdx = typeof scene.highlight_index === "number"
    ? scene.highlight_index
    : (scene.rows || []).findIndex(r => !!r.highlight);

  // Compute smooth scroll offset from any scroll_to actions
  let scrollY = 0;
  for (const act of actions) {
    if (act.type === "scroll_to") {
      const aDur = act.duration || 0.48;
      const sp = easeOutCubic((t - act.at) / aDur);
      scrollY += lerp(0, act.offset || 180, sp);
    }
  }

  // Determine active spotlight row (if any spotlight action has started)
  let spotlightRow = -1;
  let spotlightStrength = 0;
  for (const act of actions) {
    if (act.type === "spotlight" && t >= act.at) {
      spotlightRow = act.row;
      spotlightStrength = Math.max(spotlightStrength, easeOutCubic((t - act.at) / (act.duration || 0.35)));
    }
  }

  const rowsHtml = (scene.rows || []).map((row, idx) => {
    const bgColor = row.bg || ICON_COLORS[row.color || "blue"] || ICON_COLORS.blue;

    // 1. Circle / Highlight state (action-driven OR legacy fallback)
    let circleDraw = 0;
    let isCircled = false;
    const circleActs = actions.filter(a => a.type === "circle" && a.row === idx);
    if (circleActs.length > 0) {
      for (const ca of circleActs) {
        if (t >= ca.at) {
          isCircled = true;
          circleDraw = Math.max(circleDraw, easeOutCubic((t - ca.at) / (ca.duration || 0.38)));
        }
      }
    } else if (actions.length === 0 && idx === fallbackHiIdx && p >= 0.14) {
      isCircled = true;
      circleDraw = easeOutCubic((p - 0.14) / 0.20);
    }

    // 2. Tap press-down + Kiểu A glowing touch dot + expanding ripple
    let tapP = -1;
    let isPressed = false;
    let tapIsToggle = false;
    let hasTapped = false;
    const tapActs = actions.filter(a => (a.type === "tap" || a.type === "toggle") && a.row === idx);
    for (const ta of tapActs) {
      const aDur = ta.duration || 0.44;
      if (ta.type === "tap" && t >= ta.at + 0.05) {
        hasTapped = true;
      }
      if (t >= ta.at && t <= ta.at + aDur) {
        tapP = (t - ta.at) / aDur;
        isPressed = tapP < 0.42;
        if (ta.type === "toggle") tapIsToggle = true;
      }
    }
    if (actions.length === 0 && idx === fallbackHiIdx && p >= 0.36 && p <= 0.62) {
      tapP = (p - 0.36) / 0.26;
      isPressed = tapP < 0.38;
    }

    // 3. Toggle switch (supports both kind:"toggle" and boolean row.toggle, animated by toggle actions)
    const isToggleRow = row.kind === "toggle" || typeof row.toggle === "boolean";
    let rightHtml = row.chevron === false ? "" : '<span class="row-chevron">›</span>';
    if (isToggleRow) {
      let stateVal = (row.from_on !== undefined ? !!row.from_on : !!row.toggle) ? 1 : 0;
      const togActs = actions.filter(a => a.type === "toggle" && a.row === idx);
      if (togActs.length > 0) {
        for (const tg of togActs) {
          const fromV = (tg.from !== undefined ? !!tg.from : stateVal > 0.5) ? 1 : 0;
          const toV = (tg.to !== undefined ? !!tg.to : !fromV) ? 1 : 0;
          if (t >= tg.at) {
            const tp = easeOutCubic((t - tg.at) / (tg.duration || 0.34));
            stateVal = lerp(fromV, toV, tp);
          } else {
            stateVal = fromV;
          }
        }
      } else if (actions.length === 0 && idx === fallbackHiIdx && row.to_on !== undefined) {
        const fromV = row.from_on ? 1 : 0;
        const toV = row.to_on ? 1 : 0;
        stateVal = lerp(fromV, toV, easeOutCubic((p - 0.42) / 0.26));
      }
      const knobX = lerp(5, 49, stateVal);
      const onHex = scene.platform === "ios" ? "#22c55e" : "#2563eb";
      const trackBg = mixHexColor("#cbd5e1", onHex, stateVal);
      rightHtml = `
        <div class="toggle-track" style="background:${trackBg}">
          <div class="toggle-knob" style="left:${knobX.toFixed(1)}px"></div>
        </div>
      `;
    } else if (hasTapped && row.value_after_tap) {
      const chev = row.chevron === false ? "" : '<span class="row-chevron">›</span>';
      rightHtml = `<span style="font-size:25px;color:#16a34a;font-weight:800;margin-right:8px">${row.value_after_tap}</span>${chev}`;
    } else if (row.value) {
      const valColor = (isCircled || spotlightRow === idx) ? "#e11d2e" : "#64748b";
      const chev = row.chevron === false ? "" : '<span class="row-chevron">›</span>';
      rightHtml = `<span style="font-size:25px;color:${valColor};font-weight:700;margin-right:8px">${row.value}</span>${chev}`;
    }

    // 4. Spotlight & press transforms
    let rowOpacity = 1;
    let rowScale = 1;
    let extraClass = isCircled ? "highlighted" : "";
    if (spotlightRow >= 0 && spotlightStrength > 0) {
      if (spotlightRow === idx) {
        rowScale = lerp(1.0, 1.035, spotlightStrength);
        extraClass += " spotlight-focus";
      } else {
        rowOpacity = lerp(1.0, 0.38, spotlightStrength);
      }
    }
    if (isPressed) {
      rowScale *= 0.972;
      extraClass += " pressed";
    }

    const svgCircle = circleDraw > 0.01 ? renderSvgCircleStroke(circleDraw) : "";
    let touchEffects = "";
    if (tapP >= 0) {
      const posRight = (isToggleRow || tapIsToggle) ? "76px" : "120px";
      const rippleScale = lerp(0.5, 1.75, tapP).toFixed(2);
      const rippleOp = Math.max(0, 1 - tapP).toFixed(2);
      const dotScale = tapP < 0.35 ? lerp(1.15, 0.82, tapP / 0.35) : lerp(0.82, 1.0, (tapP - 0.35) / 0.65);
      const dotOp = tapP > 0.72 ? Math.max(0, 1 - (tapP - 0.72) / 0.28) : 1;
      touchEffects = `
        <div class="tap-ripple" style="right:${posRight};top:50%;transform:translate(50%,-50%) scale(${rippleScale});opacity:${rippleOp}"></div>
        <div class="touch-dot" style="right:${posRight};top:50%;transform:translate(50%,-50%) scale(${dotScale.toFixed(2)});opacity:${dotOp.toFixed(2)}"></div>
      `;
    }

    return `
      <div class="settings-row ${extraClass}" style="opacity:${rowOpacity.toFixed(2)};transform:scale(${rowScale.toFixed(3)})">
        <div class="row-icon" style="background:${bgColor}">${row.icon || '⚙'}</div>
        <div class="row-text">
          <div class="row-title">${row.title}</div>
          ${row.desc ? `<div class="row-desc">${row.desc}</div>` : ''}
        </div>
        ${rightHtml}
        ${svgCircle}
        ${touchEffects}
      </div>
    `;
  }).join("");

  // Authentic iOS/Android page transition (push from right, pop from left, or subtle slide-up)
  const trans = scene.transition || "push";
  let enterTransform = `translateY(${lerp(36, 0, enter).toFixed(1)}px)`;
  if (trans === "push") enterTransform = `translateX(${lerp(130, 0, enter).toFixed(1)}px)`;
  else if (trans === "pop") enterTransform = `translateX(${lerp(-100, 0, enter).toFixed(1)}px)`;

  return `
    ${renderStatusBar(scene.platform || "android", false)}
    <div style="transform:${enterTransform};opacity:${enter.toFixed(2)};display:flex;flex-direction:column;flex:1;overflow:hidden">
      <div class="nav-header">
        ${scene.show_back !== false ? '<span class="nav-back">‹</span>' : ''}
        <div class="nav-title">${scene.header || "Cài đặt"}</div>
      </div>
      ${scene.section_label ? `<div class="nav-sub">${scene.section_label}</div>` : ''}
      <div class="settings-body" style="overflow:hidden">
        <div class="settings-card" style="transform:translateY(${(-scrollY).toFixed(1)}px)">${rowsHtml}</div>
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

function renderAppHomeScene(scene, p) {
  const enter = easeOutCubic(p / 0.24);
  const rippleP = (p >= 0.42 && p <= 0.72) ? (p - 0.42) / 0.30 : -1;
  const apps = scene.apps || [
    { name: "Cài đặt", icon: "⚙", bg: "linear-gradient(135deg,#6b7280,#374151)" },
    { name: "Ảnh", icon: "🖼", bg: "linear-gradient(135deg,#f59e0b,#ef4444)" },
    { name: "Zalo", icon: "Z", bg: "linear-gradient(135deg,#0068ff,#0052cc)" },
    { name: "Facebook", icon: "f", bg: "linear-gradient(135deg,#1877f2,#0d5bd9)" },
    { name: "TikTok", icon: "♪", bg: "linear-gradient(135deg,#09090b,#18181b)" },
    { name: "YouTube", icon: "▶", bg: "linear-gradient(135deg,#ef4444,#b91c1c)" },
    { name: "Safari", icon: "🧭", bg: "linear-gradient(135deg,#38bdf8,#2563eb)" },
    { name: "App Store", icon: "A", bg: "linear-gradient(135deg,#0ea5e9,#1d4ed8)" },
  ];
  const gridHtml = apps.map((app, idx) => {
    const isHi = idx === (scene.highlight_index ?? 4);
    const ring = (isHi && p >= 0.18)
      ? `<div class="highlight-ring" style="inset:-2px;border-radius:26px;opacity:${easeOutCubic((p - 0.18) / 0.2).toFixed(2)}"></div>`
      : "";
    const ripple = (isHi && rippleP >= 0)
      ? `<div class="tap-ripple" style="left:50%;top:42%;transform:translate(-50%,-50%) scale(${lerp(0.55, 1.55, rippleP).toFixed(2)});opacity:${(1 - rippleP).toFixed(2)}"></div>`
      : "";
    return `
      <div class="app-item">
        <div class="app-icon" style="background:${app.bg}">${app.icon}</div>
        <div class="app-name">${app.name}</div>
        ${ring}
        ${ripple}
      </div>
    `;
  }).join("");

  return `
    ${renderStatusBar(scene.platform || "ios", true)}
    <div class="ios-home" style="opacity:${enter.toFixed(2)}">
      <div>
        <div class="ios-search-pill">🔍 Thư viện ứng dụng</div>
        <div class="app-grid">${gridHtml}</div>
      </div>
      <div class="ios-dock">
        <div class="dock-icon" style="background:#22c55e">📞</div>
        <div class="dock-icon" style="background:#38bdf8">🧭</div>
        <div class="dock-icon" style="background:#10b981">💬</div>
        <div class="dock-icon" style="background:#e11d2e">🎵</div>
      </div>
    </div>
  `;
}

function renderTikTokSharePopupScene(scene, p) {
  const stage = scene.stage || "share_sheet"; // "share_sheet" | "ios_alert"
  const sheetY = stage === "share_sheet" ? lerp(420, 0, easeOutCubic(p / 0.30)) : 0;
  const rippleP = (p >= 0.45 && p <= 0.78) ? (p - 0.45) / 0.33 : -1;

  const shareApps = [
    { name: "Đăng lại", icon: "↻", bg: "#facc15" },
    { name: "Sao chép", icon: "🔗", bg: "#3b82f6" },
    { name: "Zalo", icon: "Z", bg: "#0068ff" },
    { name: "Facebook", icon: "f", bg: "#1877f2" },
    { name: "Messenger", icon: "⚡", bg: "#8b5cf6" },
  ];
  const sheetHtml = shareApps.map((a, idx) => {
    const isHi = stage === "share_sheet" && idx === 3;
    const ring = (isHi && p >= 0.25)
      ? `<div class="highlight-ring" style="inset:-2px;border-radius:22px;opacity:${easeOutCubic((p - 0.25) / 0.2).toFixed(2)}"></div>`
      : "";
    const ripple = (isHi && rippleP >= 0)
      ? `<div class="tap-ripple" style="left:50%;top:42%;transform:translate(-50%,-50%) scale(${lerp(0.55, 1.55, rippleP).toFixed(2)});opacity:${(1 - rippleP).toFixed(2)}"></div>`
      : "";
    return `
      <div class="sheet-app">
        <div class="sheet-circle" style="background:${a.bg}">${a.icon}</div>
        <div class="sheet-name">${a.name}</div>
        ${ring}
        ${ripple}
      </div>
    `;
  }).join("");

  const alertHtml = stage === "ios_alert" ? `
    <div class="ios-alert-backdrop" style="opacity:${easeOutCubic(p / 0.25).toFixed(2)}">
      <div class="ios-alert-box">
        <div class="ios-alert-body">"TikTok" muốn mở<br/>"Facebook"</div>
        <div class="ios-alert-btns">
          <div class="ios-alert-btn">Hủy</div>
          <div class="ios-alert-btn primary">
            Mở
            <div class="highlight-ring" style="inset:4px;border-radius:16px"></div>
            ${rippleP >= 0 ? `<div class="tap-ripple" style="left:50%;top:50%;transform:translate(-50%,-50%) scale(${lerp(0.55, 1.55, rippleP).toFixed(2)});opacity:${(1 - rippleP).toFixed(2)}"></div>` : ''}
          </div>
        </div>
      </div>
    </div>
  ` : "";

  return `
    ${renderStatusBar(scene.platform || "ios", true)}
    <div class="tt-player">
      <div class="tt-top-tabs">
        <span>Đang follow</span>
        <span class="active">Dành cho bạn</span>
      </div>
      <div class="tt-video-card">
        <div style="font-size:62px;margin-bottom:16px">🎬</div>
        <div style="font-size:32px;font-weight:800;color:#fff">Video TikTok bất kỳ</div>
        <div style="font-size:24px;color:#d1d5db;margin-top:10px">Nhấn nút Chia sẻ để test độ mượt chuyển ứng dụng trên iOS</div>
      </div>
      <div class="tt-sidebar">
        <div class="tt-action"><div class="tt-action-icon">♥</div><span>24.5K</span></div>
        <div class="tt-action"><div class="tt-action-icon">💬</div><span>412</span></div>
        <div class="tt-action">
          <div class="tt-action-icon" style="background:#e11d2e">↗</div>
          <span>Chia sẻ</span>
          ${stage === "share_sheet" ? '<div class="highlight-ring" style="inset:-2px;border-radius:18px"></div>' : ''}
        </div>
      </div>
      <div class="tt-share-sheet" style="transform:translateY(${sheetY.toFixed(1)}px)">
        <div class="sheet-title">Gửi đến</div>
        <div class="sheet-row">${sheetHtml}</div>
      </div>
      ${alertHtml}
    </div>
  `;
}

function renderAppSwitchCompareScene(scene, p) {
  const slideX = lerp(380, 0, easeOutCubic(p / 0.28));
  const card2Op = easeOutCubic((p - 0.35) / 0.25);
  return `
    ${renderStatusBar(scene.platform || "ios", false)}
    <div class="fb-screen" style="transform:translateX(${slideX.toFixed(1)}px)">
      <div class="fb-topbar">
        <div class="fb-logo">facebook</div>
        <div style="display:flex;gap:14px;font-size:30px"><span>🔍</span><span>💬</span></div>
      </div>
      <div class="fb-composer">
        <div class="fb-avatar-dot"></div>
        <span>Bạn đang nghĩ gì?</span>
      </div>
      <div class="eval-stack">
        <div class="eval-card">
          <div class="eval-head" style="color:#15803d">✔ Chuyển app mượt ngay lập tức</div>
          <div class="eval-body">${scene.good_desc || "Bản iOS hiện tại đang chạy ổn định, phản hồi RAM tốt và phù hợp với máy."}</div>
        </div>
        <div class="eval-card bad" style="opacity:${card2Op.toFixed(2)};transform:translateY(${lerp(24, 0, card2Op).toFixed(1)}px)">
          <div class="eval-head" style="color:#e11d2e">✖ Bị khựng, giật hoặc không mở qua</div>
          <div class="eval-body">${scene.bad_desc || "Bản iOS hiện tại chưa thật sự tối ưu cho chiếc iPhone của bạn."}</div>
        </div>
      </div>
    </div>
  `;
}

function renderIosUpdateScene(scene, p) {
  const enter = easeOutCubic(p / 0.24);
  return `
    ${renderStatusBar("ios", false)}
    <div style="opacity:${enter.toFixed(2)};transform:translateY(${lerp(36, 0, enter).toFixed(1)}px);display:flex;flex-direction:column;flex:1">
      <div class="nav-header">
        <span class="nav-back">‹</span>
        <div class="nav-title">Cập nhật phần mềm</div>
      </div>
      <div class="settings-body">
        <div class="settings-card">
          <div class="settings-row">
            <div class="row-text"><div class="row-title">Tự động cập nhật</div></div>
            <span style="font-size:25px;color:#6b7280;font-weight:600;margin-right:8px">Bật</span>
            <span class="row-chevron">›</span>
          </div>
        </div>
        <div class="ios-update-card">
          <div class="ios-ver-head">
            <div class="ios-ver-badge">iOS</div>
            <div>
              <div style="font-size:34px;font-weight:800;color:#09090b">${scene.ios_version || "iOS Mới Nhất"}</div>
              <div style="font-size:22px;color:#6b7280">Apple Inc. • Đã xác minh</div>
            </div>
          </div>
          <div style="font-size:23px;color:#374151;line-height:1.4">
            Bản cập nhật mang lại các cải tiến hiệu năng, sửa lỗi và bản vá bảo mật quan trọng cho iPhone.
          </div>
          <div class="ios-btn-primary">Cập nhật bây giờ</div>
          <div class="ios-teaser-banner">
            ${scene.teaser_text || "⚠ Đừng vội bấm! Kiểm tra đủ 3 tiêu chí vàng trước khi lên iOS mới (xem clip sau)."}
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderSummaryScene(scene, p) {
  const enter = easeOutCubic(p / 0.28);
  const items = (scene.items || []).map(it => `
    <div class="summary-item"><span style="color:#ff4d57;font-size:34px">✔</span><span>${it}</span></div>
  `).join("");
  const badgeHtml = scene.avatar_data_uri
    ? `<div class="channel-avatar-ring"><img class="channel-avatar-img" src="${scene.avatar_data_uri}" /></div>`
    : `<div class="check-circle">✓</div>`;
  return `
    ${renderStatusBar(scene.platform || "android", true)}
    <div class="summary-screen" style="opacity:${enter.toFixed(2)};transform:translateY(${lerp(28, 0, enter).toFixed(1)}px)">
      ${badgeHtml}
      ${scene.channel_handle ? `<div class="channel-handle">${scene.channel_handle}</div>` : ''}
      <div class="summary-heading">${scene.heading || "Hoàn tất!"}</div>
      <div class="summary-list">${items}</div>
      ${scene.cta_text ? `<div class="cta-pill">${scene.cta_text}</div>` : ''}
    </div>
  `;
}

function renderHookVisualScene(scene, p) {
  const enter = easeOutCubic(p / 0.22);
  // Safe gentle zoom (Lesson L002) so text inside 9:16 hook artwork is never clipped at edges
  const zoom = lerp(0.98, 1.03, p);
  const imgHtml = scene.image_data_uri
    ? `<img class="hook-visual-img" src="${scene.image_data_uri}" style="transform:scale(${zoom.toFixed(4)})" />`
    : `<div class="hook-visual-img" style="background:radial-gradient(circle at 50% 35%, rgba(225,29,46,0.45), #0b0d12 72%);transform:scale(${zoom.toFixed(4)})"></div>`;
  const cardHtml = scene.hide_card
    ? ""
    : `
      <div class="hook-visual-card" style="opacity:${enter.toFixed(2)};transform:translateY(${lerp(28, 0, enter).toFixed(1)}px)">
        ${scene.kicker ? `<div class="hook-visual-kicker">${scene.kicker}</div>` : ''}
        <div class="hook-visual-title">${scene.headline || scene.banner_title || "MẸO CÔNG NGHỆ"}</div>
        ${scene.subline ? `<div class="hook-visual-sub">${scene.subline}</div>` : ''}
      </div>
    `;
  return `
    ${renderStatusBar(scene.platform || "ios", true)}
    <div class="hook-visual-wrap">
      ${imgHtml}
      ${cardHtml}
    </div>
  `;
}

function renderSplitCompareScene(scene, p) {
  const enter1 = easeOutCubic(p / 0.24);
  const enter2 = easeOutCubic((p - 0.14) / 0.26);
  const topStyle = scene.top_style || "bad";
  const bottomStyle = scene.bottom_style || "good";
  const topBadge = scene.top_badge || (topStyle === "good" ? "✓" : (topStyle === "info" ? "★" : "✗"));
  const bottomBadge = scene.bottom_badge || (bottomStyle === "bad" ? "✗" : (bottomStyle === "info" ? "★" : "✓"));
  const topBg = topStyle === "good" ? "#22c55e" : (topStyle === "info" ? "#3b82f6" : "#e11d2e");
  const bottomBg = bottomStyle === "bad" ? "#e11d2e" : (bottomStyle === "info" ? "#3b82f6" : "#22c55e");

  const badPts = (scene.bad_points || []).map(pt => `<div class="compare-point">• ${pt}</div>`).join("");
  const goodPts = (scene.good_points || []).map(pt => `<div class="compare-point">• ${pt}</div>`).join("");
  return `
    ${renderStatusBar(scene.platform || "ios", true)}
    <div class="split-compare-body">
      <div class="compare-card ${topStyle}" style="opacity:${enter1.toFixed(2)};transform:translateX(${lerp(-36, 0, enter1).toFixed(1)}px)">
        <div class="compare-head">
          <div class="compare-badge" style="background:${topBg}">${topBadge}</div>
          <div>${scene.bad_title || "TRÁNH / CŨ"}</div>
        </div>
        ${badPts}
      </div>
      <div class="compare-card ${bottomStyle}" style="opacity:${enter2.toFixed(2)};transform:translateX(${lerp(36, 0, enter2).toFixed(1)}px)">
        <div class="compare-head">
          <div class="compare-badge" style="background:${bottomBg}">${bottomBadge}</div>
          <div>${scene.good_title || "CHUẨN / MỚI"}</div>
        </div>
        ${goodPts}
      </div>
    </div>
  `;
}

function renderICloudFindScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 10.0;
  const markAt = typeof scene.mark_lost_at === "number" ? scene.mark_lost_at : 2.8;
  const forbidAt = typeof scene.forbid_erase_at === "number" ? scene.forbid_erase_at : 6.2;
  const isMarked = t >= (markAt + 0.25);
  const isTapMark = t >= markAt && t <= (markAt + 0.45);
  const isForbid = t >= forbidAt;
  const pulse = (t * 0.9) % 1;
  const ringSize = lerp(90, 270, pulse);
  const ringOp = Math.max(0, 1 - pulse);

  const tapHtml = isTapMark
    ? `<div class="touch-dot" style="right:90px;top:50%;transform:translate(50%,-50%)"></div>`
    : "";
  const crossSvg = isForbid
    ? `<svg style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none" viewBox="0 0 400 100" preserveAspectRatio="none">
         <line x1="24" y1="14" x2="376" y2="86" stroke="#e11d2e" stroke-width="10" stroke-linecap="round" opacity="0.92"/>
         <line x1="376" y1="14" x2="24" y2="86" stroke="#e11d2e" stroke-width="10" stroke-linecap="round" opacity="0.92"/>
       </svg>`
    : "";

  return `
    ${renderStatusBar(scene.platform || "ios", false)}
    <div class="safari-bar"><span>🔒</span><span>${scene.url_label || "icloud.com/find"}</span></div>
    <div class="icloud-map">
      <div class="icloud-road-h" style="top:30%"></div>
      <div class="icloud-road-h" style="top:64%"></div>
      <div class="icloud-road-v" style="left:28%"></div>
      <div class="icloud-road-v" style="left:70%"></div>
      <div class="icloud-pin-pulse" style="width:${ringSize.toFixed(0)}px;height:${ringSize.toFixed(0)}px;opacity:${ringOp.toFixed(2)}"></div>
      <div class="icloud-pin-dot">📍</div>
    </div>
    <div class="icloud-sheet">
      <div style="display:flex;align-items:center;justify-content:space-between">
        <div>
          <div style="font-size:32px;font-weight:900;color:#09090b">${scene.device_name || "iPhone của bạn"}</div>
          <div style="font-size:22px;color:${isMarked ? '#16a34a' : '#e11d2e'};font-weight:700;margin-top:2px">
            ${isMarked ? "✓ Đã khóa & bật Chế độ mất" : "Ngoại tuyến • Phát tín hiệu Mạng Tìm"}
          </div>
        </div>
        <div style="font-size:36px">📱</div>
      </div>
      <div class="icloud-btn ${isMarked ? 'lost-green' : 'lost-red'}" style="transform:scale(${isTapMark ? '0.97' : '1'})">
        ${isMarked ? "✓ Đã bật Chế độ mất" : "Đánh dấu là bị mất"}
        ${tapHtml}
      </div>
      <div class="icloud-btn ${isForbid ? 'erase-forbid' : 'erase-gray'}">
        Xóa khỏi tài khoản
        ${crossSvg}
        ${isForbid ? '<div class="forbid-badge">✗ CẤM BẤM — XÓA LÀ MỞ KHÓA GIÙM KẺ GIAN!</div>' : ''}
      </div>
    </div>
  `;
}

function renderFaceIdBlockedScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 3.0;
  const enter = easeOutCubic(t / 0.28);
  const bgSettings = renderSettingsScene({
    platform: scene.platform || "ios",
    header: "Đăng nhập & Bảo mật",
    section_label: "TÀI KHOẢN APPLE",
    rows: [
      { icon: "🔑", bg: "#e11d2e", title: "Đổi mật khẩu", chevron: true },
      { icon: "📱", bg: "#2563eb", title: "Số điện thoại tin cậy", chevron: true },
      { icon: "💻", bg: "#6b7280", title: "Thiết bị tin cậy", chevron: true }
    ],
    actions: []
  }, 1.0, 2.0);
  return `
    ${bgSettings}
    <div class="faceid-backdrop" style="opacity:${enter.toFixed(2)}">
      <div class="faceid-modal" style="transform:scale(${lerp(0.86, 1.0, enter).toFixed(3)})">
        <div class="faceid-icon-box">✕</div>
        <div style="font-size:34px;font-weight:900;color:#09090b">${scene.modal_title || "Không khớp khuôn mặt"}</div>
        <div style="font-size:24px;color:#4b5563;line-height:1.4;font-weight:600">
          ${scene.modal_body || "Yêu cầu Face ID bắt buộc — Mật mã mở máy KHÔNG thể thay thế để đổi mật khẩu Apple!"}
        </div>
        <div style="margin-top:6px;background:#e11d2e;color:#fff;font-size:24px;font-weight:800;padding:12px 34px;border-radius:999px">
          ĐÃ CHẶN KẺ GIAN ✓
        </div>
      </div>
    </div>
  `;
}

function renderIosClockLiveScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 3.0;
  const running = scene.running !== false;
  const startDeg = typeof scene.start_angle === "number" ? scene.start_angle : 30;
  const speed = typeof scene.speed_deg_per_sec === "number" ? scene.speed_deg_per_sec : 42;
  const secAngle = running ? (startDeg + t * speed) : (typeof scene.frozen_angle === "number" ? scene.frozen_angle : 215);
  const minAngle = running ? (62 + t * 1.4) : 62;
  const hrAngle = 305;
  const pulse = 0.5 + 0.5 * Math.sin(t * 7.0);
  const bgCells = Array.from({ length: 16 }, () => `<div class="clock-bg-app"></div>`).join("");

  let ticks = "";
  for (let i = 0; i < 60; i++) {
    const deg = i * 6;
    const isHour = i % 5 === 0;
    const len = isHour ? 18 : 8;
    const w = isHour ? 5 : 2;
    const col = isHour ? "#111827" : "#9ca3af";
    ticks += `<line x1="170" y1="16" x2="170" y2="${16 + len}" stroke="${col}" stroke-width="${w}" stroke-linecap="round" transform="rotate(${deg} 170 170)"/>`;
  }

  const badgeText = scene.status_text || (running ? "● KIM GIÂY ĐANG CHẠY THẬT ✓" : "✕ KIM ĐỨNG IM — COI LẠI NGAY!");
  const subText = scene.sub_text || (running ? "Biểu tượng Đồng hồ trên iOS chính hãng luôn chạy theo giờ thực" : "Máy giả / nhái giao diện thường chỉ là icon tĩnh không chạy!");

  return `
    ${renderStatusBar(scene.platform || "ios", true)}
    <div class="clock-home-wrap">
      <div class="clock-bg-grid">${bgCells}</div>
      <div class="clock-hero-box ${running ? 'running' : 'frozen'}" style="transform:scale(${running ? lerp(0.98, 1.03, p).toFixed(4) : '1'})">
        <svg width="340" height="340" viewBox="0 0 340 340">
          <circle cx="170" cy="170" r="162" fill="#ffffff"/>
          ${ticks}
          <text x="170" y="64" text-anchor="middle" font-size="30" font-weight="800" fill="#09090b">12</text>
          <text x="284" y="180" text-anchor="middle" font-size="30" font-weight="800" fill="#09090b">3</text>
          <text x="170" y="294" text-anchor="middle" font-size="30" font-weight="800" fill="#09090b">6</text>
          <text x="56" y="180" text-anchor="middle" font-size="30" font-weight="800" fill="#09090b">9</text>
          <line x1="170" y1="170" x2="170" y2="96" stroke="#09090b" stroke-width="11" stroke-linecap="round" transform="rotate(${hrAngle} 170 170)"/>
          <line x1="170" y1="170" x2="170" y2="54" stroke="#09090b" stroke-width="8" stroke-linecap="round" transform="rotate(${minAngle.toFixed(2)} 170 170)"/>
          <g transform="rotate(${secAngle.toFixed(2)} 170 170)">
            <line x1="170" y1="204" x2="170" y2="34" stroke="#ff5a1f" stroke-width="5" stroke-linecap="round"/>
            <circle cx="170" cy="170" r="10" fill="#ff5a1f"/>
            <circle cx="170" cy="170" r="4" fill="#ffffff"/>
          </g>
        </svg>
        ${!running ? `<div style="position:absolute;top:-18px;right:-18px;width:78px;height:78px;border-radius:50%;background:#e11d2e;color:#fff;font-size:44px;font-weight:900;display:flex;align-items:center;justify-content:center;box-shadow:0 8px 24px rgba(225,29,46,0.65);opacity:${(0.7 + 0.3 * pulse).toFixed(2)}">✕</div>` : ''}
      </div>
      <div class="clock-app-label">Đồng hồ</div>
      <div class="clock-status-pill ${running ? 'ok' : 'bad'}">${badgeText}</div>
      <div style="position:relative;z-index:2;margin-top:18px;max-width:600px;text-align:center;font-size:24px;font-weight:600;color:#cbd5e1;line-height:1.4">${subText}</div>
    </div>
  `;
}

function renderDoubleTapHapticScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 3.0;
  const tap1At = typeof scene.tap1_at === "number" ? scene.tap1_at : 1.0;
  const tap2At = typeof scene.tap2_at === "number" ? scene.tap2_at : 1.28;
  const hapticAt = typeof scene.haptic_at === "number" ? scene.haptic_at : tap2At;

  const isTap1 = t >= tap1At && t <= (tap1At + 0.24);
  const isTap2 = t >= tap2At && t <= (tap2At + 0.30);
  const liked = t >= tap2At;
  const heartAge = liked ? (t - tap2At) : -1;
  const heartScale = liked
    ? (heartAge < 0.16 ? lerp(0.15, 1.32, easeOutCubic(heartAge / 0.16)) : lerp(1.32, 1.04, Math.min(1, (heartAge - 0.16) / 0.22)))
    : 0;
  const heartRise = liked ? lerp(0, -48, Math.min(1, heartAge / 0.85)) : 0;
  const heartRot = liked ? Math.sin(heartAge * 6.0) * 6 : 0;
  const hapticActive = t >= hapticAt;
  const hapticAge = hapticActive ? (t - hapticAt) : -1;

  let tapRippleHtml = "";
  if (isTap1 || isTap2) {
    const localAge = isTap2 ? (t - tap2At) : (t - tap1At);
    const rp = Math.min(1, localAge / 0.26);
    const rSize = lerp(42, 190, rp);
    const rOp = Math.max(0, 1 - rp);
    tapRippleHtml = `
      <div style="position:absolute;left:50%;top:48%;width:${rSize.toFixed(0)}px;height:${rSize.toFixed(0)}px;border-radius:50%;border:6px solid #ff4d57;transform:translate(-50%,-50%);opacity:${rOp.toFixed(2)};z-index:16"></div>
      <div class="gesture-finger" style="left:50%;top:48%;transform:translate(-50%,-50%) scale(${isTap2 ? '0.88' : '0.94'})"></div>
    `;
  }

  let heartHtml = "";
  if (liked) {
    const ringP = (heartAge * 1.4) % 1;
    const ringSz = lerp(120, 340, ringP);
    const ringOp = Math.max(0, 0.72 * (1 - ringP));
    heartHtml = `
      <div style="position:absolute;left:50%;top:46%;width:${ringSz.toFixed(0)}px;height:${ringSz.toFixed(0)}px;border-radius:50%;border:4px solid rgba(255,77,87,0.85);transform:translate(-50%,-50%);opacity:${ringOp.toFixed(2)};z-index:14"></div>
      <div style="position:absolute;left:50%;top:46%;transform:translate(-50%,calc(-50% + ${heartRise.toFixed(1)}px)) scale(${heartScale.toFixed(3)}) rotate(${heartRot.toFixed(1)}deg);z-index:15;filter:drop-shadow(0 18px 34px rgba(225,29,46,0.78))">
        <svg width="210" height="190" viewBox="0 0 210 190">
          <defs>
            <linearGradient id="hg" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#ff6b7a"/>
              <stop offset="55%" stop-color="#e11d2e"/>
              <stop offset="100%" stop-color="#991b1b"/>
            </linearGradient>
          </defs>
          <path d="M105 174 C105 174 18 120 18 58 C18 28 42 10 68 10 C86 10 98 20 105 33 C112 20 124 10 142 10 C168 10 192 28 192 58 C192 120 105 174 105 174 Z" fill="url(#hg)" stroke="#ffffff" stroke-width="5"/>
        </svg>
      </div>
    `;
  }

  const bgHtml = scene.image_data_uri
    ? `<img class="dtap-bg-img" src="${scene.image_data_uri}" style="transform:scale(${lerp(1.0, 1.06, p).toFixed(4)})"/>`
    : `<div style="position:absolute;inset:0;background:radial-gradient(circle at 35% 30%, rgba(225,29,46,0.45), transparent 55%), linear-gradient(165deg, #111827 0%, #1f2937 45%, #090d16 100%)"></div>`;

  return `
    ${renderStatusBar(scene.platform || "ios", true)}
    <div class="dtap-stage">
      ${bgHtml}
      <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(0,0,0,0.45) 0%, transparent 28%, transparent 62%, rgba(0,0,0,0.78) 100%);z-index:2"></div>
      ${hapticActive ? `<div class="dtap-haptic-pill" style="opacity:${Math.min(1, hapticAge / 0.18).toFixed(2)}">${scene.haptic_label || "📳 RUNG NHẸ TAPTIC ENGINE ✓"}</div>` : ''}
      ${heartHtml}
      ${tapRippleHtml}
      <div class="dtap-right-col">
        <div class="dtap-side-btn ${liked ? 'liked' : ''}">♥</div>
        <div style="font-size:20px;font-weight:800;margin-top:-18px">${liked ? '12.5K' : '12.4K'}</div>
        <div class="dtap-side-btn">💬</div>
        <div class="dtap-side-btn">🔖</div>
        <div class="dtap-side-btn">↗</div>
      </div>
      <div class="dtap-bottom-meta">
        <div style="font-size:26px;font-weight:900;color:#ffffff">@bambuamahay</div>
        <div style="font-size:22px;font-weight:600;color:#e2e8f0;margin-top:6px;line-height:1.35">${scene.video_caption || "Chạm 2 lần vào video để test rung Taptic Engine!"}</div>
      </div>
    </div>
  `;
}

function renderSvgBarcode(seedOffset) {
  const widths = [6, 3, 9, 3, 4, 8, 3, 6, 4, 3, 10, 4, 3, 6, 8, 3, 4, 7, 3, 9, 4, 3, 6, 3, 8, 4, 6, 3, 9, 3, 5];
  let x = 12;
  let bars = "";
  for (let i = 0; i < widths.length; i++) {
    const w = widths[(i + seedOffset) % widths.length];
    if (i % 2 === 0) {
      bars += `<rect x="${x}" y="8" width="${w}" height="96" fill="#09090b"/>`;
    }
    x += w + 3;
  }
  return `<svg width="100%" height="112" viewBox="0 0 ${Math.max(360, x + 12)} 112" preserveAspectRatio="none">${bars}</svg>`;
}

function renderDialerKeypadScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 4.0;
  const keyEvents = Array.isArray(scene.keys) ? scene.keys : [];
  let typed = scene.initial_digits || "";
  let activeKey = "";
  let activeKeyAge = 99;
  for (const ke of keyEvents) {
    const kat = Number(ke.at || 0);
    if (t >= kat) {
      typed += String(ke.key || "");
      const age = t - kat;
      if (age >= 0 && age <= 0.30) {
        activeKey = String(ke.key || "");
        activeKeyAge = age;
      }
    }
  }

  const keypadLayout = [
    ["1", ""], ["2", "ABC"], ["3", "DEF"],
    ["4", "GHI"], ["5", "JKL"], ["6", "MNO"],
    ["7", "PQRS"], ["8", "TUV"], ["9", "WXYZ"],
    ["*", ""], ["0", "+"], ["#", ""],
  ];

  const keysHtml = keypadLayout.map(([num, sub]) => {
    const pressed = activeKey === num;
    const ripple = pressed
      ? `<div class="gesture-finger" style="left:50%;top:50%;width:52px;height:52px;opacity:${Math.max(0.25, 1 - activeKeyAge / 0.30).toFixed(2)}"></div>`
      : "";
    return `
      <div class="dialer-key ${pressed ? 'pressed' : ''}">
        <div class="dialer-key-num">${num}</div>
        ${sub ? `<div class="dialer-key-sub">${sub}</div>` : ''}
        ${ripple}
      </div>
    `;
  }).join("");

  const showImeiAt = typeof scene.show_imei_at === "number" ? scene.show_imei_at : 9999;
  let imeiModalHtml = "";
  if (t >= showImeiAt) {
    const mProg = easeOutCubic((t - showImeiAt) / 0.35);
    const ty = lerp(100, 0, mProg);
    imeiModalHtml = `
      <div class="imei-modal-sheet" style="transform:translateY(${ty.toFixed(1)}%)">
        <div class="imei-modal-head">
          <div style="font-size:30px;font-weight:900;color:#09090b">Thông tin mã định danh</div>
          <div style="font-size:26px;font-weight:700;color:#007aff">Xong</div>
        </div>
        <div style="margin-top:14px;font-size:22px;color:#475569;font-weight:600">
          Hai dòng IMEI dùng để đối chiếu trong Cài đặt → Giới thiệu:
        </div>
        <div class="imei-barcode-card">
          <div style="font-size:22px;font-weight:900;color:#e11d2e;letter-spacing:0.6px">IMEI 1</div>
          <div style="font-size:30px;font-weight:800;color:#09090b;margin:4px 0 10px;font-variant-numeric:tabular-nums">${scene.imei1 || "35 849102 441802"}</div>
          ${renderSvgBarcode(0)}
        </div>
        <div class="imei-barcode-card">
          <div style="font-size:22px;font-weight:900;color:#e11d2e;letter-spacing:0.6px">IMEI 2</div>
          <div style="font-size:30px;font-weight:800;color:#09090b;margin:4px 0 10px;font-variant-numeric:tabular-nums">${scene.imei2 || "35 849108 992104"}</div>
          ${renderSvgBarcode(7)}
        </div>
      </div>
    `;
  }

  return `
    ${renderStatusBar(scene.platform || "ios", false)}
    <div class="dialer-wrap">
      <div class="dialer-display">${typed || '<span style="color:#cbd5e1;font-size:36px">Nhập *#06#</span>'}</div>
      <div class="dialer-grid">${keysHtml}</div>
      <div class="dialer-call-btn">📞</div>
      ${imeiModalHtml}
    </div>
  `;
}

function renderGestureSwipeScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 3.0;
  const mode = scene.mode || "control_center";
  const startAt = typeof scene.start_at === "number" ? scene.start_at : 0.25;
  const dur = typeof scene.gesture_dur === "number" ? scene.gesture_dur : 1.15;
  const g = easeOutCubic((t - startAt) / Math.max(0.2, dur));

  if (mode === "power_off") {
    const knobX = lerp(10, 476, g);
    const dim = lerp(0.15, 0.72, g);
    return `
      ${renderStatusBar(scene.platform || "ios", true)}
      <div class="gesture-wrap" style="display:flex;flex-direction:column;align-items:center;justify-content:center;gap:48px;background:rgba(5,7,12,${(0.85 + dim * 0.15).toFixed(2)})">
        <div style="font-size:34px;font-weight:800;color:#f8fafc">${scene.title || "Vuốt tắt nguồn iPhone"}</div>
        <div class="power-slider-track">
          <div style="font-size:28px;font-weight:700;color:rgba(255,255,255,${(1 - g * 0.8).toFixed(2)});padding-left:64px">trượt để tắt nguồn</div>
          <div class="power-slider-knob" style="left:${knobX.toFixed(1)}px">⏻</div>
          <div class="gesture-finger" style="left:${(knobX + 46).toFixed(1)}px;top:56px;opacity:${(g > 0.02 && g < 0.98) ? '0.95' : '0.35'}"></div>
        </div>
        <div style="font-size:24px;color:#94a3b8;font-weight:600">${scene.sub_text || "Minh họa thao tác trượt tắt nguồn thực tế"}</div>
      </div>
    `;
  }

  if (mode === "scroll_compare") {
    const smoothY = -((t * 240) % 260);
    const lagStep = Math.floor(t * 3.5) / 3.5;
    const lagY = -((lagStep * 240) % 260);
    const cards = (col) => [1,2,3,4,5,6].map((n) => `
      <div style="height:110px;border-radius:20px;background:rgba(255,255,255,0.08);border:2px solid ${col};margin-bottom:18px;padding:18px;display:flex;align-items:center;gap:14px">
        <div style="width:48px;height:48px;border-radius:14px;background:${col}"></div>
        <div style="flex:1"><div style="height:16px;width:72%;border-radius:8px;background:rgba(255,255,255,0.75)"></div><div style="height:12px;width:48%;border-radius:6px;background:rgba(255,255,255,0.32);margin-top:10px"></div></div>
      </div>`).join("");
    return `
      ${renderStatusBar(scene.platform || "ios", true)}
      <div class="gesture-wrap" style="display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:24px">
        <div style="overflow:hidden;border-radius:26px;border:3px solid #22c55e;background:#0b1324;padding:16px;position:relative">
          <div style="font-size:24px;font-weight:900;color:#4ade80;text-align:center;margin-bottom:14px">✓ 120Hz MƯỢT</div>
          <div style="transform:translateY(${smoothY.toFixed(1)}px)">${cards("#22c55e")}</div>
        </div>
        <div style="overflow:hidden;border-radius:26px;border:3px solid #e11d2e;background:#1a0c12;padding:16px;position:relative">
          <div style="font-size:24px;font-weight:900;color:#ff4d57;text-align:center;margin-bottom:14px">✗ KHỰNG GIẬT</div>
          <div style="transform:translateY(${lagY.toFixed(1)}px)">${cards("#e11d2e")}</div>
        </div>
      </div>
    `;
  }

  // Default: "control_center" swipe down from top-right pulling panel into view
  const panelY = lerp(-760, 0, g);
  const fingerY = lerp(80, 520, g);
  return `
    ${renderStatusBar(scene.platform || "ios", true)}
    <div class="gesture-wrap" style="padding:32px">
      <div style="transform:translateY(${panelY.toFixed(1)}px);background:rgba(15,23,42,0.92);border:2px solid rgba(255,255,255,0.16);border-radius:36px;padding:32px;display:grid;grid-template-columns:1fr 1fr;gap:22px">
        <div style="background:#f97316;border-radius:26px;padding:26px;text-align:center;font-size:32px;font-weight:900">✈<div style="font-size:22px;margin-top:8px">Máy bay</div></div>
        <div style="background:#2563eb;border-radius:26px;padding:26px;text-align:center;font-size:32px;font-weight:900">📶<div style="font-size:22px;margin-top:8px">Wi-Fi</div></div>
        <div style="background:#22c55e;border-radius:26px;padding:26px;text-align:center;font-size:32px;font-weight:900">📡<div style="font-size:22px;margin-top:8px">5G</div></div>
        <div style="background:#e11d2e;border-radius:26px;padding:26px;text-align:center;font-size:32px;font-weight:900">🔒<div style="font-size:22px;margin-top:8px">Khóa xoay</div></div>
      </div>
      <div style="position:absolute;right:110px;top:76px;width:12px;height:${Math.max(10, fingerY - 76).toFixed(0)}px;border-radius:999px;background:linear-gradient(180deg, rgba(225,29,46,0), rgba(255,77,87,0.85))"></div>
      <div class="gesture-finger" style="right:82px;left:auto;top:${fingerY.toFixed(1)}px"></div>
    </div>
  `;
}

function renderFindMyShareFlowScene(scene, p, elapsedSec) {
  const t = typeof elapsedSec === "number" ? elapsedSec : p * 3.0;
  const mode = scene.mode || "live_map_result";
  const tapAt = typeof scene.tap_at === "number" ? scene.tap_at : 1.0;

  const findMySvgIcon = (sz) => `
    <svg width="${sz}" height="${sz}" viewBox="0 0 120 120">
      <rect width="120" height="120" rx="28" fill="#f1f5f9"/>
      <circle cx="60" cy="60" r="46" fill="#22c55e"/>
      <circle cx="60" cy="60" r="32" fill="#4ade80" opacity="0.65"/>
      <circle cx="60" cy="60" r="19" fill="#ffffff"/>
      <circle cx="60" cy="60" r="12" fill="#007aff"/>
      <path d="M60 60 L98 34 A46 46 0 0 1 98 86 Z" fill="#16a34a" opacity="0.35"/>
    </svg>
  `;

  if (mode === "live_map_result") {
    const pulse = (t * 1.1) % 1;
    const ringSz = lerp(96, 300, pulse);
    const ringOp = Math.max(0, 0.85 * (1 - pulse));
    const pinX = lerp(42, 56, p);
    const pinY = lerp(52, 44, p);
    return `
      ${renderStatusBar("ios", false)}
      <div style="position:relative;flex:1;display:flex;flex-direction:column;background:#eef2f7;overflow:hidden">
        <div style="position:relative;flex:1;background:radial-gradient(circle at 50% 45%, #dbeafe 0%, #cbd5e1 100%);overflow:hidden">
          <div style="position:absolute;left:0;right:0;top:28%;height:14px;background:#ffffff;opacity:0.9"></div>
          <div style="position:absolute;left:0;right:0;top:62%;height:18px;background:#ffffff;opacity:0.95"></div>
          <div style="position:absolute;top:0;bottom:0;left:26%;width:14px;background:#ffffff;opacity:0.9"></div>
          <div style="position:absolute;top:0;bottom:0;left:68%;width:16px;background:#ffffff;opacity:0.95"></div>
          <div style="position:absolute;top:18px;left:22px;right:22px;background:rgba(15,23,42,0.88);border:2px solid #22c55e;border-radius:20px;padding:12px 20px;display:flex;align-items:center;justify-content:space-between;color:#fff;z-index:8">
            <div style="display:flex;align-items:center;gap:12px">
              <div style="width:14px;height:14px;border-radius:50%;background:#22c55e;box-shadow:0 0 12px #22c55e"></div>
              <div style="font-size:23px;font-weight:800">Ứng dụng Tìm • Vị trí trực tiếp</div>
            </div>
            <div style="font-size:20px;font-weight:800;color:#4ade80">LIVE</div>
          </div>
          <div style="position:absolute;left:${pinX.toFixed(1)}%;top:${pinY.toFixed(1)}%;transform:translate(-50%,-50%)">
            <div style="position:absolute;left:50%;top:50%;width:${ringSz.toFixed(0)}px;height:${ringSz.toFixed(0)}px;border-radius:50%;background:rgba(0,122,255,0.22);border:4px solid #007aff;transform:translate(-50%,-50%);opacity:${ringOp.toFixed(2)}"></div>
            <div style="position:relative;width:86px;height:86px;border-radius:50%;background:#e11d2e;border:5px solid #ffffff;display:flex;align-items:center;justify-content:center;font-size:38px;color:#fff;font-weight:900;box-shadow:0 12px 28px rgba(0,0,0,0.35)">♥</div>
          </div>
        </div>
        <div style="background:#ffffff;padding:24px 28px 30px;border-top-left-radius:30px;border-top-right-radius:30px;box-shadow:0 -10px 30px rgba(0,0,0,0.12);color:#09090b">
          <div style="display:flex;align-items:center;justify-content:space-between">
            <div>
              <div style="font-size:32px;font-weight:900">${scene.contact_name || "Người thương ♥"}</div>
              <div style="font-size:22px;color:#16a34a;font-weight:700;margin-top:4px">${scene.location_label || "● Đang ở Đường Nguyễn Văn Linh • Bây giờ"}</div>
            </div>
            <div style="background:#dcfce7;color:#15803d;font-size:22px;font-weight:900;padding:10px 18px;border-radius:999px">0.3 km</div>
          </div>
          <div style="margin-top:18px;display:grid;grid-template-columns:1fr 1fr;gap:14px">
            <div style="background:#f1f5f9;border-radius:18px;padding:16px;text-align:center;font-size:23px;font-weight:800;color:#007aff">🧭 Chỉ đường</div>
            <div style="background:#f1f5f9;border-radius:18px;padding:16px;text-align:center;font-size:23px;font-weight:800;color:#09090b">🔔 Thông báo</div>
          </div>
        </div>
      </div>
    `;
  }

  if (mode === "home_tap_find") {
    const isCircle = t >= (tapAt - 0.35);
    const isTap = t >= tapAt && t <= (tapAt + 0.40);
    const apps = [
      { label: "Lịch", bg: "#ffffff", txt: "31", col: "#e11d2e" },
      { label: "Ảnh", bg: "#fef3c7", txt: "🌸", col: "#09090b" },
      { label: "Camera", bg: "#334155", txt: "📷", col: "#fff" },
      { label: "Cài đặt", bg: "#475569", txt: "⚙", col: "#fff" },
      { label: "Ghi chú", bg: "#fde047", txt: "📝", col: "#09090b" },
      { label: "Tìm", isFind: true },
      { label: "App Store", bg: "#007aff", txt: "A", col: "#fff" },
      { label: "Điện thoại", bg: "#22c55e", txt: "📞", col: "#fff" },
    ];
    const gridHtml = apps.map((a) => {
      if (a.isFind) {
        const ring = isCircle ? `box-shadow:0 0 0 8px #e11d2e, 0 0 38px rgba(225,29,46,0.85);` : "";
        const sc = isTap ? "transform:scale(0.88);" : "transform:scale(1.06);";
        return `
          <div style="display:flex;flex-direction:column;align-items:center;position:relative">
            <div style="border-radius:30px;padding:4px;${ring}${sc}">${findMySvgIcon(128)}</div>
            <div style="font-size:25px;font-weight:900;color:#ffffff;margin-top:10px">Tìm</div>
            ${isTap ? '<div class="gesture-finger" style="left:50%;top:42%"></div>' : ''}
          </div>
        `;
      }
      return `
        <div style="display:flex;flex-direction:column;align-items:center;opacity:0.55">
          <div style="width:128px;height:128px;border-radius:28px;background:${a.bg};color:${a.col};display:flex;align-items:center;justify-content:center;font-size:52px;font-weight:900">${a.txt}</div>
          <div style="font-size:22px;font-weight:600;color:#e2e8f0;margin-top:10px">${a.label}</div>
        </div>
      `;
    }).join("");
    return `
      ${renderStatusBar("ios", true)}
      <div style="flex:1;padding:86px 34px 40px;background:radial-gradient(circle at 50% 35%, #1e293b 0%, #090d16 78%);display:flex;flex-direction:column;justify-content:space-between">
        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:44px 20px">${gridHtml}</div>
        <div style="background:rgba(255,255,255,0.10);border:2px solid #22c55e;border-radius:24px;padding:20px 26px;text-align:center;font-size:25px;font-weight:800;color:#bbf7d0">
          ✓ Ứng dụng "Tìm" có sẵn 100% trên mọi iPhone — Không cần tải app!
        </div>
      </div>
    `;
  }

  if (mode === "people_start_share") {
    const isCircle = t >= (tapAt - 0.35);
    const isTap = t >= tapAt && t <= (tapAt + 0.40);
    const doneTap = t >= (tapAt + 0.15);
    return `
      ${renderStatusBar("ios", false)}
      <div style="flex:1;display:flex;flex-direction:column;background:#e2e8f0;color:#09090b">
        <div style="height:40%;background:radial-gradient(circle at 50% 50%, #dbeafe 0%, #cbd5e1 100%);position:relative">
          <div style="position:absolute;left:0;right:0;top:45%;height:12px;background:#fff;opacity:0.85"></div>
          <div style="position:absolute;top:0;bottom:0;left:50%;width:12px;background:#fff;opacity:0.85"></div>
          <div style="position:absolute;left:50%;top:45%;transform:translate(-50%,-50%);width:36px;height:36px;border-radius:50%;background:#007aff;border:6px solid #fff;box-shadow:0 0 24px rgba(0,122,255,0.65)"></div>
        </div>
        <div style="flex:1;background:#ffffff;border-top-left-radius:30px;border-top-right-radius:30px;padding:28px 30px;display:flex;flex-direction:column;justify-content:space-between">
          <div>
            <div style="font-size:40px;font-weight:900">Người</div>
            <div style="margin:26px auto 14px;display:flex;justify-content:center;gap:14px;font-size:52px">👤 👥 👤</div>
            <div style="text-align:center;font-size:24px;color:#64748b;font-weight:600">Chia sẻ vị trí an toàn với gia đình & người thương</div>
            <div style="position:relative;margin-top:34px;background:${doneTap ? '#16a34a' : '#007aff'};color:#ffffff;font-size:29px;font-weight:900;text-align:center;padding:24px;border-radius:20px;${isCircle ? 'box-shadow:0 0 0 6px #e11d2e, 0 0 32px rgba(225,29,46,0.65);' : ''}transform:scale(${isTap ? '0.96' : '1'})">
              ${doneTap ? '✓ Đang mở chọn liên hệ...' : 'Bắt đầu chia sẻ vị trí'}
              ${isTap ? '<div class="gesture-finger" style="left:50%;top:50%"></div>' : ''}
            </div>
          </div>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);border-top:2px solid #e2e8f0;padding-top:16px;text-align:center;font-size:20px;font-weight:700;color:#64748b">
            <div style="color:#007aff">👥<br/>Người</div>
            <div>📱<br/>Thiết bị</div>
            <div>🔑<br/>Vật dụng</div>
            <div>🙂<br/>Tôi</div>
          </div>
        </div>
      </div>
    `;
  }

  if (mode === "compose_send") {
    const fullName = scene.target_name || "Anh Yêu ♥ (0905 *** 888)";
    const typeStart = typeof scene.type_start === "number" ? scene.type_start : 0.25;
    const typeDur = typeof scene.type_dur === "number" ? scene.type_dur : 1.85;
    const sendAt = typeof scene.send_at === "number" ? scene.send_at : 2.60;
    const frac = Math.max(0, Math.min(1, (t - typeStart) / Math.max(0.2, typeDur)));
    const typed = fullName.slice(0, Math.round(fullName.length * frac));
    const isSendTap = t >= sendAt && t <= (sendAt + 0.42);
    const isSent = t >= (sendAt + 0.18);
    return `
      ${renderStatusBar("ios", false)}
      <div style="flex:1;background:#ffffff;color:#09090b;display:flex;flex-direction:column;justify-content:space-between">
        <div>
          <div style="display:flex;align-items:center;justify-content:space-between;padding:22px 28px;border-bottom:2px solid #e2e8f0">
            <div style="font-size:26px;color:#007aff;font-weight:600">Hủy</div>
            <div style="font-size:28px;font-weight:900">Chia sẻ vị trí của tôi</div>
            <div style="position:relative;font-size:27px;font-weight:900;color:${isSent ? '#16a34a' : '#007aff'};padding:8px 18px;border-radius:14px;${t >= (sendAt - 0.35) ? 'box-shadow:0 0 0 5px #e11d2e;background:#fee2e2;' : ''}">
              ${isSent ? 'Đã gửi ✓' : 'Gửi'}
              ${isSendTap ? '<div class="gesture-finger" style="left:50%;top:50%"></div>' : ''}
            </div>
          </div>
          <div style="padding:24px 28px;border-bottom:2px solid #e2e8f0;font-size:28px;display:flex;align-items:center;gap:14px">
            <span style="color:#64748b;font-weight:700">Đến:</span>
            <span style="background:#dbeafe;color:#1d4ed8;padding:8px 18px;border-radius:14px;font-weight:800">${typed || '|'}</span>
          </div>
          ${frac > 0.35 ? `
            <div style="margin:22px 28px;padding:20px 22px;border-radius:20px;background:#f8fafc;border:2px solid #cbd5e1;display:flex;align-items:center;gap:18px">
              <div style="width:68px;height:68px;border-radius:50%;background:#e11d2e;color:#fff;font-size:32px;font-weight:900;display:flex;align-items:center;justify-content:center">♥</div>
              <div>
                <div style="font-size:28px;font-weight:900">${fullName}</div>
                <div style="font-size:22px;color:#16a34a;font-weight:700">Liên hệ trong Danh bạ iPhone ✓</div>
              </div>
            </div>
          ` : ''}
        </div>
        <div style="background:#d1d5db;padding:22px 16px 32px;display:flex;flex-direction:column;gap:12px">
          ${["Q W E R T Y U I O P", "A S D F G H J K L", "Z X C V B N M"].map(row => `
            <div style="display:flex;justify-content:center;gap:10px">
              ${row.split(" ").map(k => `<div style="flex:1;max-width:62px;height:68px;border-radius:12px;background:#ffffff;display:flex;align-items:center;justify-content:center;font-size:28px;font-weight:700;box-shadow:0 2px 0 rgba(0,0,0,0.2)">${k}</div>`).join("")}
            </div>
          `).join("")}
        </div>
      </div>
    `;
  }

  // mode === "accept_popup" (partner's iPhone receives share request -> taps Chấp nhận -> chooses Vô hạn)
  const acceptAt = typeof scene.accept_at === "number" ? scene.accept_at : 1.55;
  const foreverAt = typeof scene.forever_at === "number" ? scene.forever_at : 2.95;
  const accepted = t >= acceptAt;
  const foreverChosen = t >= foreverAt;
  const isTapAccept = t >= (acceptAt - 0.10) && t <= (acceptAt + 0.32);
  const isTapForever = t >= (foreverAt - 0.10) && t <= (foreverAt + 0.35);

  return `
    ${renderStatusBar("ios", true)}
    <div style="flex:1;background:#0f172a;color:#ffffff;padding:30px 28px;display:flex;flex-direction:column;justify-content:space-between">
      <div>
        <div style="display:inline-flex;align-items:center;gap:10px;background:rgba(34,197,94,0.18);border:2px solid #22c55e;border-radius:999px;padding:10px 22px;font-size:22px;font-weight:800;color:#bbf7d0">
          📱 TRÊN iPHONE CỦA NGƯỜI THƯƠNG
        </div>
        <div style="margin-top:24px;background:#1e293b;border:2.5px solid rgba(255,255,255,0.18);border-radius:28px;padding:26px">
          <div style="font-size:28px;font-weight:900">Yêu cầu chia sẻ vị trí</div>
          <div style="font-size:23px;color:#cbd5e1;margin-top:8px;line-height:1.4">
            Người thương muốn chia sẻ vị trí với bạn trong ứng dụng Tìm.
          </div>
          <div style="margin-top:22px;display:grid;grid-template-columns:1fr 1fr;gap:14px">
            <div style="position:relative;background:${accepted ? '#16a34a' : '#007aff'};border-radius:18px;padding:18px;text-align:center;font-size:26px;font-weight:900;${!accepted && t >= (acceptAt - 0.45) ? 'box-shadow:0 0 0 5px #e11d2e;' : ''}">
              ${accepted ? '✓ Đã chấp nhận' : 'Chấp nhận'}
              ${isTapAccept ? '<div class="gesture-finger" style="left:50%;top:50%"></div>' : ''}
            </div>
            <div style="background:#334155;border-radius:18px;padding:18px;text-align:center;font-size:25px;font-weight:700;color:#94a3b8">Không chia sẻ</div>
          </div>
        </div>
        ${accepted ? `
          <div style="margin-top:24px;background:#1e293b;border:2.5px solid #22c55e;border-radius:28px;padding:24px">
            <div style="font-size:22px;font-weight:800;color:#94a3b8;margin-bottom:14px">CHỌN THỜI GIAN CHIA SẺ</div>
            <div style="padding:16px 20px;border-radius:16px;background:rgba(255,255,255,0.06);font-size:25px;font-weight:700;margin-bottom:12px">🕒 Trong một giờ</div>
            <div style="padding:16px 20px;border-radius:16px;background:rgba(255,255,255,0.06);font-size:25px;font-weight:700;margin-bottom:12px">🌙 Đến cuối ngày</div>
            <div style="position:relative;padding:18px 20px;border-radius:16px;background:${foreverChosen ? '#16a34a' : 'rgba(225,29,46,0.20)'};border:3px solid ${foreverChosen ? '#4ade80' : '#e11d2e'};font-size:27px;font-weight:900;display:flex;align-items:center;justify-content:space-between">
              <span>∞ Chia sẻ Vô hạn</span>
              <span>${foreverChosen ? 'ĐÃ BẬT ✓' : '← CHỌN'}</span>
              ${isTapForever ? '<div class="gesture-finger" style="left:50%;top:50%"></div>' : ''}
            </div>
          </div>
        ` : ''}
      </div>
      <div style="text-align:center;font-size:23px;color:#4ade80;font-weight:800">
        ${foreverChosen ? '✓ HOÀN TẤT — HAI MÁY ĐÃ KẾT NỐI ĐỊNH VỊ AN TOÀN!' : 'Cần sự đồng ý của cả 2 máy → Minh bạch & an toàn!'}
      </div>
    </div>
  `;
}

window.renderScene = function(scene, progress, elapsedSec) {
  const p = Math.max(0, Math.min(1, progress));
  const mood = scene.mood || "";

  // Transparent overlay-only mode for external GIF/MP4 media_clip scenes (L006)
  if (scene.type === "media_clip_overlay") {
    document.documentElement.style.background = "transparent";
    document.body.style.background = "transparent";
    document.getElementById("root").innerHTML = `
      <div class="stage-overlay-only ${mood}">
        <div class="full-broll-grad"></div>
        ${scene.watermark_handle ? `<div class="brand-watermark"><span class="brand-watermark-dot"></span><span>${scene.watermark_handle}</span></div>` : ''}
        ${scene.step_badge ? `<div class="step-badge">${scene.step_badge}</div>` : ''}
        ${scene.caption_tag ? `<div class="full-broll-tag">${scene.caption_tag}</div>` : ''}
        ${scene.footnote ? `<div class="footnote-bar">${scene.footnote}</div>` : ''}
      </div>
    `;
    return;
  }

  // Lesson L003: Full-bleed 9:16 Cinematic B-Roll renders directly onto stage (no phone frame)
  if (scene.type === "full_broll") {
    const zoom = lerp(1.0, 1.09, p);
    const panX = scene.pan_x ? lerp(-scene.pan_x, scene.pan_x, p) : 0;
    const imgHtml = scene.image_data_uri
      ? `<img class="full-broll-bg" src="${scene.image_data_uri}" style="transform:scale(${zoom.toFixed(4)}) translateX(${panX.toFixed(1)}px)" />`
      : "";
    document.getElementById("root").innerHTML = `
      <div class="stage ${mood}">
        ${imgHtml}
        <div class="full-broll-grad"></div>
        ${scene.watermark_handle ? `<div class="brand-watermark"><span class="brand-watermark-dot"></span><span>${scene.watermark_handle}</span></div>` : ''}
        ${scene.step_badge ? `<div class="step-badge">${scene.step_badge}</div>` : ''}
        ${scene.caption_tag ? `<div class="full-broll-tag">${scene.caption_tag}</div>` : ''}
        ${scene.footnote ? `<div class="footnote-bar">${scene.footnote}</div>` : ''}
      </div>
    `;
    return;
  }

  const isDark = ["quick_settings", "power_twist", "radar_map", "summary_cta", "app_home", "tiktok_share_popup", "hook_visual", "split_compare", "ios_clock_live", "doubletap_haptic", "gesture_swipe"].includes(scene.type)
    || (scene.type === "findmy_share_flow" && ["home_tap_find", "accept_popup"].includes(scene.mode));
  let inner = "";
  if (scene.type === "quick_settings") inner = renderQuickSettingsScene(scene, p);
  else if (scene.type === "power_twist") inner = renderPowerTwistScene(scene, p);
  else if (scene.type === "radar_map") inner = renderRadarScene(scene, p);
  else if (scene.type === "summary_cta") inner = renderSummaryScene(scene, p);
  else if (scene.type === "app_home") inner = renderAppHomeScene(scene, p);
  else if (scene.type === "tiktok_share_popup") inner = renderTikTokSharePopupScene(scene, p);
  else if (scene.type === "app_switch_compare") inner = renderAppSwitchCompareScene(scene, p);
  else if (scene.type === "ios_update_screen") inner = renderIosUpdateScene(scene, p);
  else if (scene.type === "hook_visual") inner = renderHookVisualScene(scene, p);
  else if (scene.type === "split_compare") inner = renderSplitCompareScene(scene, p);
  else if (scene.type === "icloud_find_ui") inner = renderICloudFindScene(scene, p, elapsedSec);
  else if (scene.type === "faceid_blocked_ui") inner = renderFaceIdBlockedScene(scene, p, elapsedSec);
  else if (scene.type === "ios_clock_live") inner = renderIosClockLiveScene(scene, p, elapsedSec);
  else if (scene.type === "doubletap_haptic") inner = renderDoubleTapHapticScene(scene, p, elapsedSec);
  else if (scene.type === "dialer_keypad") inner = renderDialerKeypadScene(scene, p, elapsedSec);
  else if (scene.type === "gesture_swipe") inner = renderGestureSwipeScene(scene, p, elapsedSec);
  else if (scene.type === "findmy_share_flow") inner = renderFindMyShareFlowScene(scene, p, elapsedSec);
  else inner = renderSettingsScene(scene, p, elapsedSec);

  let sidePulses = "";
  let chassisTransform = "";
  if (scene.type === "power_twist") {
    const k1 = lerp(70, 175, (p * 2.2) % 1);
    const op1 = Math.max(0, 1 - ((p * 2.2) % 1));
    sidePulses = `
      <div class="btn-pulse" style="left:-6px;top:380px;width:${k1.toFixed(0)}px;height:${k1.toFixed(0)}px;opacity:${op1.toFixed(2)}"></div>
      <div class="btn-pulse" style="right:-6px;top:395px;width:${k1.toFixed(0)}px;height:${k1.toFixed(0)}px;opacity:${op1.toFixed(2)}"></div>
    `;
  } else if (scene.type === "doubletap_haptic") {
    const t = typeof elapsedSec === "number" ? elapsedSec : p * 3.0;
    const hAt = typeof scene.haptic_at === "number" ? scene.haptic_at : (typeof scene.tap2_at === "number" ? scene.tap2_at : 1.28);
    if (t >= hAt) {
      const dt = t - hAt;
      const damp = Math.exp(-dt * 2.4);
      const sx = Math.sin(dt * 72) * 11 * damp;
      const srot = Math.sin(dt * 72) * 0.65 * damp;
      chassisTransform = `style="transform:translateX(${sx.toFixed(1)}px) rotate(${srot.toFixed(2)}deg)"`;
      const wp = (dt * 1.6) % 1;
      const op = Math.max(0, 0.92 * (1 - wp));
      const spread = lerp(10, 58, wp);
      sidePulses = `
        <svg class="taptic-arc" style="left:${(-spread - 42).toFixed(0)}px;transform:translateY(-50%);opacity:${op.toFixed(2)}" viewBox="0 0 60 360">
          <path d="M52 40 Q12 180 52 320" fill="none" stroke="#ff4d57" stroke-width="7" stroke-linecap="round"/>
          <path d="M32 76 Q4 180 32 284" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity="0.8"/>
        </svg>
        <svg class="taptic-arc" style="right:${(-spread - 42).toFixed(0)}px;transform:translateY(-50%);opacity:${op.toFixed(2)}" viewBox="0 0 60 360">
          <path d="M8 40 Q48 180 8 320" fill="none" stroke="#ff4d57" stroke-width="7" stroke-linecap="round"/>
          <path d="M28 76 Q56 180 28 284" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity="0.8"/>
        </svg>
      `;
    }
  }

  document.getElementById("root").innerHTML = `
    <div class="stage ${mood}">
      <div class="studio-grid"></div>
      ${scene.watermark_handle ? `<div class="brand-watermark"><span class="brand-watermark-dot"></span><span>${scene.watermark_handle}</span></div>` : ''}
      ${scene.step_badge ? `<div class="step-badge">${scene.step_badge}</div>` : ''}
      <div class="phone-wrap">
        <div class="phone-chassis" ${chassisTransform}>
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


def _load_image_data_uri(path_str: str) -> str:
    import base64
    from .config import REPO_ROOT

    if not path_str:
        return ""
    p = (REPO_ROOT / path_str) if not Path(path_str).is_absolute() else Path(path_str)
    if not p.exists():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def _is_frame_in_action_motion(actions: list[dict[str, Any]], elapsed_sec: float) -> bool:
    """Return True if elapsed_sec falls inside scene entrance or any live micro-interaction window."""
    if elapsed_sec <= 0.34:
        return True
    for act in actions:
        at = float(act.get("at", 0.0))
        dur = float(act.get("duration", 0.55))
        if (at - 0.05) <= elapsed_sec <= (at + dur + 0.08):
            return True
    return False


def _load_avatar_data_uri(cfg: dict[str, Any]) -> str:
    rel = cfg.get("channel", {}).get("avatar_path", "")
    return _load_image_data_uri(rel)


def _extract_media_clip_frames(
    media_path_str: str,
    n_frames: int,
    fps: int,
    width: int,
    height: int,
    work_dir: Path,
    trim_start: float = 0.0,
    loop: bool = True,
    overlay_png_bytes: bytes | None = None,
) -> list[bytes]:
    """Decode any .gif or .mp4 clip into exact n_frames 1080x1920 JPEG frames with optional transparent HUD overlay."""
    import io
    from PIL import Image
    from .config import REPO_ROOT

    src = (REPO_ROOT / media_path_str) if not Path(media_path_str).is_absolute() else Path(media_path_str)
    if not src.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp media_clip: {src}")

    clip_dir = work_dir / "media_clip_frames" / f"{src.stem}_{n_frames}"
    clip_dir.mkdir(parents=True, exist_ok=True)
    for old in clip_dir.glob("f_*.jpg"):
        old.unlink()

    vf = (
        f"fps={fps},"
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height}"
    )
    cmd = ["ffmpeg", "-y"]
    if loop:
        cmd.extend(["-stream_loop", "-1"])
    if trim_start > 0:
        cmd.extend(["-ss", f"{trim_start:.3f}"])
    cmd.extend([
        "-i", str(src),
        "-vf", vf,
        "-frames:v", str(n_frames),
        "-q:v", "3",
        str(clip_dir / "f_%05d.jpg"),
    ])
    subprocess.run(cmd, check=True, capture_output=True)
    extracted = sorted(clip_dir.glob("f_*.jpg"))
    if not extracted:
        raise RuntimeError(f"Không trích được khung hình từ media_clip: {src}")

    overlay_img = Image.open(io.BytesIO(overlay_png_bytes)).convert("RGBA") if overlay_png_bytes else None
    out_frames: list[bytes] = []
    for idx in range(n_frames):
        fp = extracted[idx % len(extracted)]
        if overlay_img is None:
            out_frames.append(fp.read_bytes())
        else:
            base = Image.open(fp).convert("RGBA")
            if base.size != overlay_img.size:
                base = base.resize(overlay_img.size, Image.Resampling.LANCZOS)
            comp = Image.alpha_composite(base, overlay_img).convert("RGB")
            buf = io.BytesIO()
            comp.save(buf, format="JPEG", quality=92)
            out_frames.append(buf.getvalue())
    return out_frames


def render_phone_video(
    scenes: list[dict[str, Any]],
    scene_timings: list[dict[str, Any]],
    master_audio: Path,
    out_mp4: Path,
    work_dir: Path,
    platform: str = "android",
) -> Path:
    """Render deterministic 1080x1920 30fps video of phone UI scenes + master audio."""
    full_cfg = load_config()
    cfg = full_cfg["video"]
    width = int(cfg["width"])
    height = int(cfg["height"])
    fps = int(cfg["fps"])
    avatar_uri = _load_avatar_data_uri(full_cfg)
    channel_cfg = full_cfg.get("channel", {})
    channel_handle = channel_cfg.get("tiktok_id", "")
    watermark_enabled = bool(channel_cfg.get("watermark_enabled", True))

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
            if watermark_enabled and channel_handle and "watermark_handle" not in sc:
                sc["watermark_handle"] = channel_handle
            if sc.get("type") in {"hook_visual", "full_broll", "doubletap_haptic"} and sc.get("image_path") and "image_data_uri" not in sc:
                sc["image_data_uri"] = _load_image_data_uri(str(sc["image_path"]))
            if sc.get("type") == "summary_cta":
                if avatar_uri and "avatar_data_uri" not in sc:
                    sc["avatar_data_uri"] = avatar_uri
                if channel_handle and "channel_handle" not in sc:
                    sc["channel_handle"] = channel_handle
            n_frames = max(1, int(round(timing["duration"] * fps)))
            actions = sc.get("actions") or []

            if sc.get("type") == "media_clip":
                overlay_sc = dict(sc)
                overlay_sc["type"] = "media_clip_overlay"
                page.evaluate("([s, p, e]) => window.renderScene(s, p, e)", [overlay_sc, 0.5, 0.0])
                overlay_png = page.screenshot(type="png", omit_background=True)
                # Restore opaque dark background for subsequent HTML scenes
                page.evaluate("() => { document.documentElement.style.background = '#0b1220'; document.body.style.background = '#0b1220'; }")
                clip_frames = _extract_media_clip_frames(
                    media_path_str=str(sc.get("media_path", "")),
                    n_frames=n_frames,
                    fps=fps,
                    width=width,
                    height=height,
                    work_dir=work_dir,
                    trim_start=float(sc.get("trim_start", 0.0)),
                    loop=bool(sc.get("loop", True)),
                    overlay_png_bytes=overlay_png,
                )
                for fb in clip_frames:
                    proc.stdin.write(fb)
            elif _is_continuous_scene(sc.get("type", "")):
                loop_frames = min(n_frames, int(fps * 1.5))
                loop_bufs: list[bytes] = []
                for lf in range(loop_frames):
                    prog = lf / max(1, loop_frames - 1)
                    page.evaluate("([s, p, e]) => window.renderScene(s, p, e)", [sc, prog, lf / fps])
                    loop_bufs.append(page.screenshot(type="jpeg", quality=92))
                for f in range(n_frames):
                    proc.stdin.write(loop_bufs[f % loop_frames])
            elif sc.get("type") in {
                "hook_visual",
                "full_broll",
                "icloud_find_ui",
                "ios_clock_live",
                "doubletap_haptic",
                "dialer_keypad",
                "gesture_swipe",
                "findmy_share_flow",
            }:
                # Smooth 30fps motion across full scene (Ken Burns, Safari radar, or Motion Action Kit physics)
                for f in range(n_frames):
                    prog = f / max(1, n_frames - 1)
                    page.evaluate("([s, p, e]) => window.renderScene(s, p, e)", [sc, prog, f / fps])
                    proc.stdin.write(page.screenshot(type="jpeg", quality=92))
            else:
                last_buf: bytes | None = None
                for f in range(n_frames):
                    prog = f / max(1, n_frames - 1)
                    elapsed_sec = f / fps
                    if actions:
                        in_motion = _is_frame_in_action_motion(actions, elapsed_sec) or (f == 0) or (f == n_frames - 1)
                    else:
                        in_motion = (prog <= 0.30) or (0.35 <= prog <= 0.80) or (f == 0) or (f == n_frames - 1)
                    if in_motion or last_buf is None:
                        page.evaluate("([s, p, e]) => window.renderScene(s, p, e)", [sc, prog, elapsed_sec])
                        last_buf = page.screenshot(type="jpeg", quality=92)
                    proc.stdin.write(last_buf)

        browser.close()

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg phone simulator encoding failed (code {ret}): {stderr_out[-1200:]}")
    return out_mp4
