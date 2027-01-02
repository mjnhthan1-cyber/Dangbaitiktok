"""Pre-Render Validator (Feature B): catches brand, CTA, OS, hashtag, and Kiểu A action errors BEFORE rendering."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .config import load_config

FORBIDDEN_STORE_TERMS = (
    "fpt shop",
    "fptshop",
    "thế giới di động",
    "the gioi di dong",
    "cellphones",
    "hoàng hà mobile",
    "hoang ha mobile",
    "di động việt",
    "viettel store",
)

VALID_ACTION_TYPES = {"circle", "tap", "toggle", "scroll_to", "spotlight"}
VALID_TRANSITIONS = {"push", "pop", "fade", "slide_up"}


def validate_spec(
    spec: dict[str, Any],
    scene_windows: list[tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """Validate a TikTok video spec JSON before Playwright/FFmpeg rendering.

    Returns a structured dict: `{"passed": bool, "errors": [...], "warnings": [...]}`.
    """
    errors: list[str] = []
    warnings: list[str] = []
    cfg = load_config()
    expected_cta = cfg.get("channel", {}).get(
        "closing_cta", "Theo dõi Bấm Bừa Mà Hay để mai bấm tiếp nhé!"
    ).strip()

    # 1. Required top-level fields
    for key in ("title", "platform", "scenes", "caption_pack"):
        if not spec.get(key):
            errors.append(f"Thiếu trường bắt buộc ở cấp gốc spec: '{key}'.")

    platform = str(spec.get("platform", "")).lower().strip()
    if platform and platform not in {"ios", "android"}:
        errors.append(f"Platform không hợp lệ: '{platform}' (chỉ chấp nhận 'ios' hoặc 'android').")

    # 2. Forbidden store-brand phrasing check across entire spec
    full_blob = json.dumps(spec, ensure_ascii=False).lower()
    for term in FORBIDDEN_STORE_TERMS:
        if term in full_blob:
            errors.append(
                f"Phát hiện cụm từ tên cửa hàng bị cấm ('{term}'). Kênh Bấm Bừa Mà Hay là thương hiệu cá nhân!"
            )

    # 3. Scenes + Kiểu A micro-interaction validation
    scenes = spec.get("scenes") or []
    if not isinstance(scenes, list) or len(scenes) < 2:
        errors.append("Danh sách 'scenes' phải có ít nhất 2 cảnh.")
    else:
        if scene_windows is not None and len(scene_windows) != len(scenes):
            errors.append(
                f"Số lượng scene_windows ({len(scene_windows)}) không khớp số lượng scenes ({len(scenes)})."
            )

        for idx, sc in enumerate(scenes):
            sid = sc.get("id", f"scene_{idx+1}")
            sc_plat = str(sc.get("platform", platform)).lower().strip()
            if platform and sc_plat and sc_plat != platform:
                errors.append(
                    f"Cảnh '{sid}' lệch hệ điều hành: scene.platform='{sc_plat}' khác spec.platform='{platform}'."
                )

            if not str(sc.get("narration", "")).strip():
                warnings.append(f"Cảnh '{sid}' chưa có lời thoại ('narration').")

            trans = sc.get("transition")
            if trans and trans not in VALID_TRANSITIONS:
                errors.append(f"Cảnh '{sid}' dùng transition không hợp lệ: '{trans}'.")

            rows = sc.get("rows") or []
            actions = sc.get("actions") or []
            win_dur: float | None = None
            if scene_windows is not None and idx < len(scene_windows):
                s_start, s_end = scene_windows[idx]
                win_dur = round(float(s_end) - float(s_start), 3)
                if win_dur <= 0:
                    errors.append(f"Cảnh '{sid}' có cửa sổ thời gian không hợp lệ: ({s_start}, {s_end}).")

            for a_idx, act in enumerate(actions):
                atype = act.get("type")
                if atype not in VALID_ACTION_TYPES:
                    errors.append(f"Cảnh '{sid}' action #{a_idx+1} có type không hợp lệ: '{atype}'.")
                    continue
                at_val = act.get("at")
                if at_val is None or float(at_val) < 0:
                    errors.append(f"Cảnh '{sid}' action #{a_idx+1} ('{atype}') có 'at' < 0.")
                elif win_dur is not None and float(at_val) >= win_dur:
                    errors.append(
                        f"Cảnh '{sid}' action #{a_idx+1} ('{atype}') tại at={at_val}s vượt quá thời lượng cảnh ({win_dur}s)."
                    )

                if atype in {"circle", "tap", "toggle", "spotlight"}:
                    row_idx = act.get("row")
                    if not isinstance(row_idx, int) or row_idx < 0 or row_idx >= len(rows):
                        errors.append(
                            f"Cảnh '{sid}' action #{a_idx+1} ('{atype}') trỏ row={row_idx} vượt ngoài phạm vi rows (0..{len(rows)-1})."
                        )
                    elif atype == "toggle":
                        target_row = rows[row_idx]
                        is_toggle = target_row.get("kind") == "toggle" or isinstance(target_row.get("toggle"), bool)
                        if not is_toggle:
                            errors.append(
                                f"Cảnh '{sid}' action toggle trỏ vào row={row_idx} ('{target_row.get('title')}') nhưng row không phải công tắc."
                            )
                        if "from" in act and "to" in act and bool(act["from"]) == bool(act["to"]):
                            warnings.append(
                                f"Cảnh '{sid}' action toggle có from == to ({act['from']}), công tắc sẽ không đổi trạng thái."
                            )

            if sc.get("type") == "media_clip":
                mpath = str(sc.get("media_path", "")).strip()
                if not mpath:
                    errors.append(f"Cảnh media_clip '{sid}' thiếu trường 'media_path' (.gif hoặc .mp4).")
                elif not Path(mpath).exists():
                    errors.append(f"Cảnh media_clip '{sid}' không tìm thấy tệp '{mpath}'.")

            if sc.get("type") == "dialer_keypad":
                for k_idx, k in enumerate(sc.get("keys") or []):
                    kat = k.get("at")
                    if kat is None or float(kat) < 0:
                        errors.append(f"Cảnh dialer_keypad '{sid}' phím #{k_idx+1} có 'at' < 0.")
                    elif win_dur is not None and float(kat) >= win_dur:
                        errors.append(
                            f"Cảnh dialer_keypad '{sid}' phím '{k.get('key')}' tại at={kat}s vượt quá thời lượng cảnh ({win_dur}s)."
                        )

        # 4. Fixed channel CTA check in closing scene
        last_narration = str(scenes[-1].get("narration", ""))
        norm_last = re.sub(r"\s+", " ", last_narration.lower()).strip()
        norm_cta = re.sub(r"\s+", " ", expected_cta.lower()).strip().rstrip("!.?")
        if norm_cta not in norm_last:
            errors.append(
                f"Cảnh cuối ('{scenes[-1].get('id', 'last')}') thiếu câu kết bắt buộc: '{expected_cta}'."
            )

    # 5. Caption & hashtags check (3–5 hashtags)
    cap = spec.get("caption_pack") or {}
    hashtags = cap.get("hashtags") or []
    if not (3 <= len(hashtags) <= 5):
        warnings.append(f"Số lượng hashtag nên từ 3–5 (hiện có {len(hashtags)}).")

    return {
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def assert_spec_valid(
    spec: dict[str, Any],
    scene_windows: list[tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """Validate spec and raise ValueError with detailed Vietnamese diagnostics if invalid."""
    res = validate_spec(spec, scene_windows=scene_windows)
    if not res["passed"]:
        joined = "\n- ".join(res["errors"])
        raise ValueError(f"Pre-Render Validator chặn render vì phát hiện {res['error_count']} lỗi:\n- {joined}")
    return res
