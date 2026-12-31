"""Automated, resumable Google NotebookLM (Gemini Notebook) Video Overview runner via notebooklm-py."""

from __future__ import annotations

import json
import os
import re
import subprocess
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import VN_TZ, load_config, save_config


def _extract_nested_id(payload: Any, keys: tuple[str, ...]) -> str:
    """Safely extract an ID string from notebooklm --json output envelopes."""
    if not isinstance(payload, dict):
        return ""
    for k in keys:
        val = payload.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()
        if isinstance(val, dict) and isinstance(val.get("id"), str) and val["id"].strip():
            return val["id"].strip()
    return ""


def _prepare_nlm_env() -> tuple[dict[str, str], bool]:
    """Bootstrap durable master_token.json from NOTEBOOKLM_MASTER_TOKEN_JSON if present.

    When NOTEBOOKLM_MASTER_TOKEN_JSON is set, we materialize it with 0600 permissions under
    the default profile and drop inline NOTEBOOKLM_AUTH_JSON in the child env so notebooklm
    uses file-backed cookie storage with automatic master-token refresh.
    """
    env = dict(os.environ)
    master_raw = env.get("NOTEBOOKLM_MASTER_TOKEN_JSON", "").strip()
    if master_raw:
        base = Path(env.get("NOTEBOOKLM_HOME") or (Path.home() / ".notebooklm"))
        profile = env.get("NOTEBOOKLM_PROFILE") or "default"
        token_path = base / "profiles" / profile / "master_token.json"
        token_path.parent.mkdir(parents=True, exist_ok=True)
        # Only write if missing or changed
        if not token_path.exists() or token_path.read_text(encoding="utf-8").strip() != master_raw:
            token_path.write_text(master_raw + "\n", encoding="utf-8")
            os.chmod(token_path, 0o600)
        # Drop both env vars from child process so file-backed profile + auto-refresh take precedence
        env.pop("NOTEBOOKLM_MASTER_TOKEN_JSON", None)
        env.pop("NOTEBOOKLM_AUTH_JSON", None)
        return env, True
    return env, False


def _run_nlm(args: list[str], check: bool = True) -> dict[str, Any]:
    """Invoke `notebooklm` CLI with JSON output without ever echoing credentials."""
    env, _ = _prepare_nlm_env()
    cmd = ["notebooklm", *args]
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    stdout = res.stdout.strip()
    stderr = res.stderr.strip()
    parsed: Any = {}
    if stdout:
        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError:
            parsed = {"raw_stdout": stdout}
    if check and res.returncode != 0:
        err_msg = stderr or (parsed.get("error") if isinstance(parsed, dict) else "") or stdout
        raise RuntimeError(f"notebooklm {' '.join(args[:3])} failed (exit {res.returncode}): {str(err_msg)[:500]}")
    return {
        "returncode": res.returncode,
        "data": parsed,
        "stderr": stderr,
    }


def check_notebooklm_auth(test_network: bool = True, auto_refresh: bool = True) -> dict[str, Any]:
    """Check whether NotebookLM auth is valid; auto-refresh from durable master_token if available."""
    _, has_master = _prepare_nlm_env()
    has_env = bool(os.environ.get("NOTEBOOKLM_AUTH_JSON", "").strip()) or has_master
    args = ["auth", "check", "--json"]
    if test_network:
        args.extend(["--test", "--passive"])
    res = _run_nlm(args, check=False)
    ok = res["returncode"] == 0

    if not ok and auto_refresh and has_master and test_network:
        # Automatically mint fresh web cookies from the durable master_token.json
        _run_nlm(["auth", "refresh", "--verify", "--json"], check=False)
        res = _run_nlm(args, check=False)
        ok = res["returncode"] == 0

    return {
        "authenticated": ok,
        "has_env_secret": has_env,
        "has_master_token": has_master,
        "details": res["data"],
        "error": "" if ok else (res["stderr"] or "Not authenticated"),
    }


def _load_state(state_path: Path) -> dict[str, Any]:
    if not state_path.exists():
        return {}
    return json.loads(state_path.read_text(encoding="utf-8"))


def _save_state(state_path: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = datetime.now(VN_TZ).isoformat()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_generate_video_args(
    notebook_id: str,
    prompt_topic_path: Path,
    video_format: str = "short",
    language: str = "vi",
    style_prompt_path: Path | None = None,
    source_ids: list[str] | None = None,
    retry: int = 2,
) -> list[str]:
    """Build exact validated CLI arguments for `notebooklm generate video`."""
    fmt = video_format.lower().strip()
    if fmt not in {"short", "explainer", "brief", "cinematic"}:
        raise ValueError(f"Unsupported NotebookLM video format: {video_format}")

    args = [
        "generate",
        "video",
        "--prompt-file",
        str(prompt_topic_path),
        "-n",
        notebook_id,
        "--format",
        fmt,
        "--language",
        language,
        "--retry",
        str(retry),
        "--no-wait",
        "--json",
    ]
    # Note: NotebookLM rejects --style / --style-prompt for short & cinematic formats.
    if fmt in {"explainer", "brief"} and style_prompt_path and style_prompt_path.exists():
        style_text = style_prompt_path.read_text(encoding="utf-8").strip()
        if style_text:
            args.extend(["--style", "custom", "--style-prompt", style_text])

    for sid in source_ids or []:
        args.extend(["-s", sid])
    return args


def _slugify_title(text: str, max_len: int = 48) -> str:
    """Create a clean ASCII slug for date-prefixed NotebookLM source filenames."""
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_str = "".join(c for c in nfkd if not unicodedata.combining(c))
    ascii_str = ascii_str.replace("đ", "d").replace("Đ", "D")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", ascii_str).strip("_")
    return (slug[:max_len].rstrip("_")) or "video"


def build_merged_source_file(day_dir: Path, date_str: str, title: str) -> Path:
    """Merge 01, 02, 03 into a single clearly date-prefixed source file (1 source per video)."""
    parts = [
        ("PHẦN 1: NỘI DUNG CHUYÊN SÂU & KIỂM CHỨNG", day_dir / "01_Noi_dung_chuyen_sau.txt"),
        ("PHẦN 2: KỊCH BẢN VIDEO", day_dir / "02_Kich_ban_video.txt"),
        ("PHẦN 3: STORYBOARD & HÌNH ẢNH MINH HỌA", day_dir / "03_Storyboard.txt"),
    ]
    sections = [f"# {date_str} — {title}\n"]
    for heading, path in parts:
        if not path.exists():
            raise FileNotFoundError(f"Thiếu tài liệu nguồn bắt buộc cho NotebookLM: {path}")
        sections.append(f"\n{'=' * 60}\n{heading}\n{'=' * 60}\n")
        sections.append(path.read_text(encoding="utf-8").strip() + "\n")

    slug = _slugify_title(title)
    merged_path = day_dir / "_work" / f"{date_str}_{slug}.txt"
    merged_path.parent.mkdir(parents=True, exist_ok=True)
    merged_path.write_text("\n".join(sections).strip() + "\n", encoding="utf-8")
    return merged_path


def get_monthly_notebook_title(date_str: str, channel_name: str | None = None) -> str:
    """Return canonical monthly notebook title, e.g. 'Bấm Bừa Mà Hay - 2027-01'."""
    month_key = date_str[:7]
    name = channel_name or load_config().get("channel", {}).get("name", "Bấm Bừa Mà Hay")
    return f"{name} - {month_key}"


def get_or_create_monthly_notebook(date_str: str) -> tuple[str, str]:
    """Reuse or create the single NotebookLM notebook for YYYY-MM and cache its ID in config.json."""
    month_key = date_str[:7]
    full_cfg = load_config()
    nlm_cfg = full_cfg.setdefault("notebooklm", {})
    monthly_map: dict[str, str] = nlm_cfg.setdefault("monthly_notebooks", {})
    nb_title = get_monthly_notebook_title(date_str, full_cfg.get("channel", {}).get("name"))

    cached_id = monthly_map.get(month_key, "").strip()
    if cached_id:
        return cached_id, nb_title

    # Search existing notebooks by exact title before creating a new one
    list_res = _run_nlm(["list", "--json"], check=False)
    data = list_res.get("data", {})
    notebooks = data.get("notebooks", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    for nb in notebooks:
        if isinstance(nb, dict) and str(nb.get("title", "")).strip() == nb_title:
            found_id = str(nb.get("id", "")).strip()
            if found_id:
                monthly_map[month_key] = found_id
                save_config(full_cfg)
                return found_id, nb_title

    # Create the new monthly notebook
    res = _run_nlm(["create", nb_title, "--json"])
    notebook_id = _extract_nested_id(res["data"], ("notebook", "id", "notebook_id"))
    if not notebook_id:
        raise RuntimeError(f"Không lấy được notebook_id khi tạo sổ tháng {nb_title}: {res['data']}")
    monthly_map[month_key] = notebook_id
    save_config(full_cfg)
    return notebook_id, nb_title


def run_notebooklm_video(
    day_dir: Path,
    title: str,
    date_str: str,
    video_format: str | None = None,
    wait: bool = True,
    timeout_sec: int = 1800,
    poll_interval_sec: int = 15,
) -> dict[str, Any]:
    """Reuse monthly NotebookLM notebook (or create per-video), upload isolated source(s), generate Video Overview, and download 06_Video_NotebookLM.mp4."""
    cfg = load_config().get("notebooklm", {})
    fmt = (video_format or cfg.get("preferred_format", "Short")).lower()
    scope = str(cfg.get("notebook_scope", "monthly")).lower()
    merge_sources = bool(cfg.get("merge_sources_into_one", True))
    lang = "vi"

    work_dir = day_dir / "_work"
    state_path = work_dir / "notebooklm_state.json"
    state = _load_state(state_path)

    # 0. Verify auth first
    auth = check_notebooklm_auth(test_network=True)
    if not auth["authenticated"]:
        raise RuntimeError(
            "Chưa xác thực phiên NotebookLM (thiếu hoặc hết hạn NOTEBOOKLM_MASTER_TOKEN_JSON / storage_state.json). "
            f"Chi tiết: {auth.get('error') or auth.get('details')}"
        )

    # 1. Resolve notebook_id (monthly shared notebook by default, or per-video)
    notebook_id = state.get("notebook_id", "")
    if not notebook_id:
        if scope == "monthly":
            notebook_id, nb_name = get_or_create_monthly_notebook(date_str)
        else:
            nb_name = f"{date_str} - {title}"[:120]
            res = _run_nlm(["create", nb_name, "--json"])
            notebook_id = _extract_nested_id(res["data"], ("notebook", "id", "notebook_id"))
            if not notebook_id:
                raise RuntimeError(f"Không lấy được notebook_id từ kết quả create: {res['data']}")
        state.update(
            {
                "notebook_id": notebook_id,
                "notebook_title": nb_name,
                "notebook_scope": scope,
                "format": fmt,
                "source_ids": {},
                "status": "notebook_ready",
            }
        )
        _save_state(state_path, state)

    # 2. Upload source(s) — default: 1 merged date-prefixed source per video (~30/month < 50 limit)
    if merge_sources:
        source_files = [build_merged_source_file(day_dir, date_str, title)]
    else:
        source_files = [
            day_dir / "01_Noi_dung_chuyen_sau.txt",
            day_dir / "02_Kich_ban_video.txt",
            day_dir / "03_Storyboard.txt",
        ]

    source_ids_map: dict[str, str] = state.setdefault("source_ids", {})
    for sf in source_files:
        if not sf.exists():
            raise FileNotFoundError(f"Thiếu tài liệu nguồn bắt buộc cho NotebookLM: {sf}")
        if sf.name not in source_ids_map:
            add_res = _run_nlm(["source", "add", str(sf), "-n", notebook_id, "--json"])
            sid = _extract_nested_id(add_res["data"], ("source", "id", "source_id"))
            if not sid:
                raise RuntimeError(f"Không lấy được source_id khi thêm {sf.name}: {add_res['data']}")
            source_ids_map[sf.name] = sid
            _save_state(state_path, state)
            # Wait until indexed before generating
            _run_nlm(["source", "wait", sid, "-n", notebook_id, "--timeout", "180", "--json"])

    state["status"] = "sources_ready"
    _save_state(state_path, state)

    # 3. Trigger Video Overview generation ONLY if no task_id is already running/completed
    task_id = state.get("task_id", "")
    if not task_id:
        p05 = day_dir / "05_Prompt_chu_de.txt"
        p04 = day_dir / "04_Prompt_hinh_anh.txt"
        if not p05.exists():
            raise FileNotFoundError(f"Thiếu prompt chủ đề: {p05}")
        gen_args = build_generate_video_args(
            notebook_id=notebook_id,
            prompt_topic_path=p05,
            video_format=fmt,
            language=lang,
            style_prompt_path=p04 if fmt in {"explainer", "brief"} else None,
            source_ids=list(source_ids_map.values()),
        )
        gen_res = _run_nlm(gen_args)
        task_id = _extract_nested_id(gen_res["data"], ("task_id", "artifact_id", "artifact", "id"))
        if not task_id:
            raise RuntimeError(f"Không lấy được task_id khi tạo Video Overview: {gen_res['data']}")
        state.update(
            {
                "task_id": task_id,
                "format": fmt,
                "status": "generating",
            }
        )
        _save_state(state_path, state)

    if not wait:
        return {
            "status": "generating",
            "notebook_id": notebook_id,
            "task_id": task_id,
            "state_path": str(state_path),
        }

    # 4. Wait for completion
    wait_res = _run_nlm(
        [
            "artifact",
            "wait",
            task_id,
            "-n",
            notebook_id,
            "--timeout",
            str(timeout_sec),
            "--interval",
            str(poll_interval_sec),
            "--json",
        ],
        check=False,
    )
    if wait_res["returncode"] != 0:
        state["status"] = "generating_or_timeout"
        state["last_wait"] = wait_res["data"]
        _save_state(state_path, state)
        return {
            "status": "still_generating_or_failed",
            "notebook_id": notebook_id,
            "task_id": task_id,
            "details": wait_res["data"],
            "stderr": wait_res["stderr"],
            "state_path": str(state_path),
        }

    # 5. Download 06_Video_NotebookLM.mp4
    out_video = day_dir / "06_Video_NotebookLM.mp4"
    _run_nlm(
        [
            "download",
            "video",
            str(out_video),
            "-a",
            task_id,
            "-n",
            notebook_id,
            "--force",
            "--json",
        ]
    )
    if not out_video.exists() or out_video.stat().st_size < 10_000:
        raise RuntimeError(f"Tải video từ NotebookLM thất bại hoặc file rỗng: {out_video}")

    state.update(
        {
            "status": "downloaded",
            "downloaded_path": str(out_video),
        }
    )
    _save_state(state_path, state)

    return {
        "status": "downloaded",
        "notebook_id": notebook_id,
        "task_id": task_id,
        "video_path": str(out_video),
        "state_path": str(state_path),
    }
