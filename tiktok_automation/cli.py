"""Command-line interface for TikTok Automation (Mode A NotebookLM + Mode B Phone Simulator)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import get_day_output_dir, load_config, today_vn_str
from .content_pack import write_content_pack, write_report
from .drive_sync import (
    download_drive_file,
    ensure_drive_input_folder,
    list_drive_input_videos,
    pull_latest_drive_input_video,
    upload_day_deliverables,
)
from .history import (
    can_produce_today,
    enqueue_item,
    is_duplicate,
    load_history,
    load_queue,
    pop_next_queued,
    upsert_record,
)
from .ingest import inspect_source
from .notebooklm_runner import check_notebooklm_auth, run_notebooklm_video
from .phone_simulator import render_phone_video
from .postprod import run_postprod
from .qa_auditor import load_qa_lessons, prepare_qa_audit_bundle, record_qa_result
from .tts_sfx import build_voice_and_sfx_track
from .validator import assert_spec_valid, validate_spec


def cmd_intake(args: argparse.Namespace) -> None:
    day = args.date or today_vn_str()
    dup = is_duplicate(args.source)
    if dup and not args.force:
        print(json.dumps({"status": "duplicate", "existing": dup}, ensure_ascii=False, indent=2))
        return
    if not can_produce_today(day) and not args.force:
        q_item = enqueue_item(args.source, note=f"Auto-queued on {day} (daily cap reached)")
        print(json.dumps({"status": "queued_for_next_day", "item": q_item}, ensure_ascii=False, indent=2))
        return
    res = inspect_source(args.source)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_build_mode_b(args: argparse.Namespace) -> None:
    """Build full deliverables (01..10) + Mode B 1080x1920 video from a spec JSON file."""
    spec_path = Path(args.spec)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if not getattr(args, "skip_validate", False):
        assert_spec_valid(spec)
    day = args.date or spec.get("date") or today_vn_str()
    day_dir = get_day_output_dir(day)
    work_dir = day_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Write 01..05, 08, 09
    written = write_content_pack(day_dir, spec)

    # 2. Synthesize female TTS + procedural UI SFX
    audio_info = build_voice_and_sfx_track(spec["scenes"], work_dir)
    full_script = " ".join(sc["narration"].strip() for sc in spec["scenes"])

    # 3. Render Mode B phone UI video
    raw_video = work_dir / "phone_sim_raw.mp4"
    render_phone_video(
        scenes=spec["scenes"],
        scene_timings=audio_info["scenes"],
        master_audio=Path(audio_info["master_audio"]),
        out_mp4=raw_video,
        work_dir=work_dir,
        platform=spec.get("platform", "android"),
    )

    # 4. Shared postprod: normalize + faster-whisper aligned pill subtitles -> 07_Video_TikTok.mp4
    final_mp4 = day_dir / "07_Video_TikTok.mp4"
    pp = run_postprod(
        input_mp4=raw_video,
        out_mp4=final_mp4,
        work_dir=work_dir,
        reference_script=full_script,
        add_subtitles=True,
    )

    drive_info = {}
    if args.push_drive:
        drive_info = upload_day_deliverables(day_dir, day, include_notebooklm_sources=True)

    report = {
        "date": day,
        "mode": "hybrid_mode_b_with_notebooklm_pack",
        "title": spec["title"],
        "source": spec.get("source", spec["title"]),
        "voice": load_config()["voice"]["voice_name"],
        "files_written": written,
        "audio_duration_sec": audio_info["total_duration"],
        "postprod": pp,
        "google_drive": drive_info,
        "status": "ready_for_manual_upload" if pp["passed"] else "needs_review",
    }
    report_path = write_report(day_dir, report)

    upsert_record(
        source=spec.get("source", spec["title"]),
        title=spec["title"],
        date_str=day,
        mode="mode_b_phone_sim",
        status=report["status"],
        output_dir=str(day_dir),
        drive_video_url=drive_info.get("files", {}).get("07_Video_TikTok.mp4", {}).get("url", ""),
    )

    print(json.dumps({"report": str(report_path), "summary": report}, ensure_ascii=False, indent=2))


def cmd_postprod_notebooklm(args: argparse.Namespace) -> None:
    """Mode A Phase 2: Pull 06_Video_NotebookLM.mp4 (local or Drive) and run postprod -> 07_Video_TikTok.mp4."""
    day = args.date or today_vn_str()
    day_dir = get_day_output_dir(day)
    work_dir = day_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    raw_nlm = day_dir / "06_Video_NotebookLM.mp4"
    if args.drive_url:
        download_drive_file(args.drive_url, raw_nlm)
    elif args.input_file:
        src = Path(args.input_file)
        if src.resolve() != raw_nlm.resolve():
            raw_nlm.write_bytes(src.read_bytes())

    if not raw_nlm.exists():
        raise FileNotFoundError(f"Missing {raw_nlm}. Pass --drive-url or --input-file.")

    final_mp4 = day_dir / "07_Video_TikTok.mp4"
    pp = run_postprod(
        input_mp4=raw_nlm,
        out_mp4=final_mp4,
        work_dir=work_dir,
        reference_script=None,  # NotebookLM paraphrases narration; trust faster-whisper directly
        add_subtitles=not args.no_subtitles,
        trim_outro=not args.keep_outro,
    )

    drive_info = {}
    if args.push_drive:
        drive_info = upload_day_deliverables(day_dir, day, include_notebooklm_sources=False)

    report = {
        "date": day,
        "mode": "mode_a_notebooklm",
        "source_video": str(raw_nlm),
        "postprod": pp,
        "google_drive": drive_info,
        "status": "ready_for_manual_upload" if pp["passed"] else "needs_review",
    }
    report_path = write_report(day_dir, report)
    print(json.dumps({"report": str(report_path), "summary": report}, ensure_ascii=False, indent=2))


def cmd_notebooklm_auth_check(args: argparse.Namespace) -> None:
    res = check_notebooklm_auth(test_network=not args.local_only)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if not res["authenticated"]:
        sys.exit(1)


def cmd_build_mode_a(args: argparse.Namespace) -> None:
    """Automated Mode A: write 01..09 (if spec given) -> NotebookLM Video Overview -> postprod -> Drive."""
    day = args.date or today_vn_str()
    day_dir = get_day_output_dir(day)
    work_dir = day_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    title = args.title or f"Video TikTok {day}"
    source_id = args.source or title
    written = {}
    if args.spec:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        day = args.date or spec.get("date") or day
        day_dir = get_day_output_dir(day)
        work_dir = day_dir / "_work"
        title = spec.get("title", title)
        source_id = spec.get("source", title)
        written = write_content_pack(day_dir, spec)

    nlm = run_notebooklm_video(
        day_dir=day_dir,
        title=title,
        date_str=day,
        video_format=args.format,
        wait=not args.no_wait,
        timeout_sec=args.timeout,
    )
    if nlm["status"] != "downloaded":
        print(json.dumps({"notebooklm": nlm}, ensure_ascii=False, indent=2))
        return

    raw_nlm = Path(nlm["video_path"])
    final_mp4 = day_dir / "07_Video_TikTok.mp4"
    # NotebookLM `short` already embeds synced Vietnamese captions; avoid double captions unless forced.
    should_burn_subs = (not args.no_subtitles) and (args.format != "short" or args.force_subtitles)
    pp = run_postprod(
        input_mp4=raw_nlm,
        out_mp4=final_mp4,
        work_dir=work_dir,
        reference_script=None,
        add_subtitles=should_burn_subs,
        trim_outro=not args.keep_outro,
    )

    drive_info = {}
    if args.push_drive:
        drive_info = upload_day_deliverables(day_dir, day, include_notebooklm_sources=True)

    report = {
        "date": day,
        "mode": "mode_a_notebooklm_automated",
        "title": title,
        "source": source_id,
        "files_written": written,
        "notebooklm": nlm,
        "postprod": pp,
        "google_drive": drive_info,
        "status": "ready_for_manual_upload" if pp["passed"] else "needs_review",
    }
    report_path = write_report(day_dir, report)
    upsert_record(
        source=source_id,
        title=title,
        date_str=day,
        mode="mode_a_notebooklm_automated",
        status=report["status"],
        output_dir=str(day_dir),
        drive_video_url=drive_info.get("files", {}).get("07_Video_TikTok.mp4", {}).get("url", ""),
    )
    print(json.dumps({"report": str(report_path), "summary": report}, ensure_ascii=False, indent=2))


def cmd_status(_args: argparse.Namespace) -> None:
    day = today_vn_str()
    print(
        json.dumps(
            {
                "today_vn": day,
                "can_produce_today": can_produce_today(day),
                "queue_size": len(load_queue().get("queue", [])),
                "history_count": len(load_history().get("records", [])),
                "config": load_config(),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_qa_prepare(args: argparse.Namespace) -> None:
    day = args.date or today_vn_str()
    day_dir = get_day_output_dir(day)
    video_path = Path(args.video) if args.video else (day_dir / "07_Video_TikTok.mp4")
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found for QA audit: {video_path}")
    res = prepare_qa_audit_bundle(video_path=video_path, day_dir=day_dir, attempt=args.attempt)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_qa_lessons(_args: argparse.Namespace) -> None:
    print(json.dumps(load_qa_lessons(), ensure_ascii=False, indent=2))


def cmd_qa_record(args: argparse.Namespace) -> None:
    day = args.date or today_vn_str()
    day_dir = get_day_output_dir(day)
    checks = json.loads(Path(args.checks_json).read_text(encoding="utf-8")) if args.checks_json else []
    res = record_qa_result(
        day_dir=day_dir,
        video_date=day,
        engine=args.engine,
        attempt=args.attempt,
        verdict=args.verdict,
        checks=checks,
        root_cause=args.root_cause or "",
        action_taken=args.action_taken or "",
        preventive_rule=args.preventive_rule or "",
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_validate_spec(args: argparse.Namespace) -> None:
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    res = validate_spec(spec)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if not res["passed"]:
        sys.exit(1)


def cmd_drive_input(args: argparse.Namespace) -> None:
    if args.action == "init":
        fid, url = ensure_drive_input_folder()
        print(json.dumps({"folder_id": fid, "folder_url": url}, ensure_ascii=False, indent=2))
    elif args.action == "list":
        print(json.dumps(list_drive_input_videos(), ensure_ascii=False, indent=2))
    elif args.action == "pull":
        day = args.date or today_vn_str()
        out_path = Path(args.out) if args.out else (get_day_output_dir(day) / "_work" / "sample.mp4")
        print(json.dumps(pull_latest_drive_input_video(out_path), ensure_ascii=False, indent=2))


def cmd_queue(args: argparse.Namespace) -> None:
    if args.action == "list":
        print(json.dumps(load_queue(), ensure_ascii=False, indent=2))
    elif args.action == "add":
        if not args.source:
            sys.exit("Pass --source for queue add")
        print(json.dumps(enqueue_item(args.source, note=args.note or ""), ensure_ascii=False, indent=2))
    elif args.action == "add-batch":
        sources = args.sources or []
        if not sources:
            sys.exit("Pass --sources <url1> <url2> ... for queue add-batch")
        added = [enqueue_item(src, note=args.note or "Batch queued") for src in sources]
        print(json.dumps({"added_count": len(added), "items": added}, ensure_ascii=False, indent=2))
    elif args.action == "pop":
        print(json.dumps(pop_next_queued() or {}, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="TikTok Automation CLI (Mode A + Mode B)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_in = sub.add_parser("intake", help="Inspect a URL/topic and enforce daily quota/dedup")
    p_in.add_argument("source", help="YouTube/TikTok/Drive URL, local file, or topic")
    p_in.add_argument("--date", help="Override YYYY-MM-DD")
    p_in.add_argument("--force", action="store_true", help="Bypass duplicate/daily limit check")
    p_in.set_defaults(func=cmd_intake)

    p_di = sub.add_parser("drive-input", help="Manage Google Drive TikTok_Automation/input dropbox folder")
    p_di.add_argument("action", choices=["init", "list", "pull"])
    p_di.add_argument("--date", help="Day folder YYYY-MM-DD when using pull")
    p_di.add_argument("--out", help="Optional custom output path for pulled sample video")
    p_di.set_defaults(func=cmd_drive_input)

    p_ma = sub.add_parser("build-mode-a", help="Automated Mode A: NotebookLM Video Overview + postprod + Drive")
    p_ma.add_argument("--spec", help="Optional spec JSON to write 01..09 before calling NotebookLM")
    p_ma.add_argument("--date", help="Day folder YYYY-MM-DD containing 01..05")
    p_ma.add_argument("--title", help="Notebook title (if --spec is omitted)")
    p_ma.add_argument("--source", help="Source key/URL for history tracking")
    p_ma.add_argument("--format", choices=["short", "explainer", "brief"], default="short")
    p_ma.add_argument("--timeout", type=int, default=1800, help="Max wait seconds for NotebookLM render")
    p_ma.add_argument("--no-wait", action="store_true", help="Start generation and exit without waiting")
    p_ma.add_argument("--no-subtitles", action="store_true", help="Skip burning pill subtitles")
    p_ma.add_argument("--force-subtitles", action="store_true", help="Burn pill subtitles even for NotebookLM Short")
    p_ma.add_argument("--keep-outro", action="store_true", help="Do not auto-trim trailing NotebookLM logo outro")
    p_ma.add_argument("--push-drive", action="store_true", help="Upload deliverables to Google Drive")
    p_ma.set_defaults(func=cmd_build_mode_a)

    p_auth = sub.add_parser("notebooklm-auth-check", help="Verify NOTEBOOKLM_AUTH_JSON / storage_state.json")
    p_auth.add_argument("--local-only", action="store_true", help="Skip network token probe")
    p_auth.set_defaults(func=cmd_notebooklm_auth_check)

    p_b = sub.add_parser("build-mode-b", help="Write 01..09 pack + render Mode B phone video + pill subtitles")
    p_b.add_argument("spec", help="Path to spec JSON file")
    p_b.add_argument("--date", help="Override YYYY-MM-DD")
    p_b.add_argument("--push-drive", action="store_true", help="Upload deliverables to Google Drive")
    p_b.add_argument("--skip-validate", action="store_true", help="Skip Pre-Render Validator")
    p_b.set_defaults(func=cmd_build_mode_b)

    p_val = sub.add_parser("validate-spec", help="Run Pre-Render Validator on a spec.json file before rendering")
    p_val.add_argument("spec", help="Path to spec JSON file")
    p_val.set_defaults(func=cmd_validate_spec)

    p_a = sub.add_parser("postprod-notebooklm", help="Mode A Phase 2: normalize NotebookLM MP4 + burn pill subtitles")
    p_a.add_argument("--drive-url", help="Google Drive URL or file ID of 06_Video_NotebookLM.mp4")
    p_a.add_argument("--input-file", help="Local path to 06_Video_NotebookLM.mp4")
    p_a.add_argument("--date", help="Override YYYY-MM-DD")
    p_a.add_argument("--no-subtitles", action="store_true", help="Skip burning pill subtitles")
    p_a.add_argument("--keep-outro", action="store_true", help="Do not auto-trim trailing NotebookLM logo outro")
    p_a.add_argument("--push-drive", action="store_true", help="Upload final MP4 & caption to Google Drive")
    p_a.set_defaults(func=cmd_postprod_notebooklm)

    p_qp = sub.add_parser("qa-prepare", help="Extract timestamped voice segments + synced frames for AI QA Auditor")
    p_qp.add_argument("--date", help="Day folder YYYY-MM-DD")
    p_qp.add_argument("--video", help="Path to MP4 to audit (defaults to output/YYYY-MM-DD/07_Video_TikTok.mp4)")
    p_qp.add_argument("--attempt", type=int, default=1, help="QA attempt number")
    p_qp.set_defaults(func=cmd_qa_prepare)

    p_ql = sub.add_parser("qa-lessons", help="Print persistent QA failure lessons and active preventive rules")
    p_ql.set_defaults(func=cmd_qa_lessons)

    p_qr = sub.add_parser("qa-record", help="Record QA attempt verdict and append failure lesson to qa_lessons.json")
    p_qr.add_argument("--date", required=True, help="Video date YYYY-MM-DD")
    p_qr.add_argument("--engine", required=True, help="Engine used (e.g. mode_a_notebooklm, mode_b_phone_ui)")
    p_qr.add_argument("--attempt", type=int, default=1, help="Attempt number")
    p_qr.add_argument("--verdict", required=True, choices=["PASS", "FAIL"], help="QA verdict")
    p_qr.add_argument("--checks-json", help="Path to JSON array of timestamped check dicts")
    p_qr.add_argument("--root-cause", help="Root cause of failure")
    p_qr.add_argument("--action-taken", help="Concrete change applied before retry")
    p_qr.add_argument("--preventive-rule", help="Permanent preventive rule for future videos")
    p_qr.set_defaults(func=cmd_qa_record)

    p_st = sub.add_parser("status", help="Show today's quota, queue, history, and config")
    p_st.set_defaults(func=cmd_status)

    p_q = sub.add_parser("queue", help="Manage overflow queue")
    p_q.add_argument("action", choices=["list", "add", "add-batch", "pop"])
    p_q.add_argument("--source")
    p_q.add_argument("--sources", nargs="+", help="Multiple TikTok/YouTube URLs for add-batch")
    p_q.add_argument("--note")
    p_q.set_defaults(func=cmd_queue)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
