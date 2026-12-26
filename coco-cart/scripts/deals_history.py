#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""코코트(coco-cart) 할인 스냅샷 히스토리 도구.

deals.json(현재 카탈로그)을 날짜별 스냅샷으로 deals_history.json에 누적하고,
직전 스냅샷과 비교(새 상품·삭제·가격/기간 변경)를 보여 준다. 표준 라이브러리만 사용.

사용 예 (work/smart-tools 기준):
  python3 coco-cart/scripts/deals_history.py append            # 오늘 날짜로 스냅샷 추가/교체
  python3 coco-cart/scripts/deals_history.py append --date 2026-12-28
  python3 coco-cart/scripts/deals_history.py diff              # 최근 두 스냅샷 비교
  python3 coco-cart/scripts/deals_history.py validate          # 구조 검증
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
COCO_DIR = HERE.parent
DEFAULT_DEALS = COCO_DIR / "deals.json"
DEFAULT_HISTORY = COCO_DIR / "deals_history.json"
KST = timezone(timedelta(hours=9))
SCHEMA_VERSION = 1
DEFAULT_KEEP = 60  # 최근 60일(약 2개월) 스냅샷 보관
DESCRIPTION = (
    "코코트 할인 스냅샷 히스토리 — 하루 1건(같은 날짜는 최신 내용으로 교체), "
    "날짜 오름차순. 가격 변동·역대 최저가 추적용 원본 기록."
)


def now_kst() -> datetime:
    return datetime.now(KST)


def iso_now() -> str:
    return now_kst().strftime("%Y-%m-%dT%H:%M:%S+09:00")


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def counts_of(deals: list) -> dict:
    return {
        "total": len(deals),
        "costco": sum(1 for d in deals if d.get("store") == "costco"),
        "traders": sum(1 for d in deals if d.get("store") == "traders"),
    }


def make_snapshot(deals_doc: dict, date: str) -> dict:
    deals = copy.deepcopy(deals_doc.get("deals") or [])
    sources = []
    seen = set()
    for d in deals:
        s = d.get("source_name")
        if s and s not in seen:
            seen.add(s)
            sources.append(s)
    return {
        "date": date,
        "as_of": deals_doc.get("as_of") or date,
        "title": deals_doc.get("title"),
        "period_note": deals_doc.get("period_note"),
        "notice": deals_doc.get("notice"),
        "counts": counts_of(deals),
        "sources": sources,
        "deals": deals,
    }


def dumps_history(history: dict) -> str:
    """보기 좋게 쓰되 각 상품은 한 줄로 압축해 파일 크기를 줄인다."""
    def j(v):
        return json.dumps(v, ensure_ascii=False)

    lines = ["{"]
    head_keys = ["schema_version", "description", "updated_at", "latest_date", "keep_days"]
    for k in head_keys:
        if k in history:
            lines.append(f" {j(k)}: {j(history[k])},")
    lines.append(' "snapshots": [')
    snaps = history.get("snapshots", [])
    for si, snap in enumerate(snaps):
        lines.append("  {")
        for k in ("date", "as_of", "title", "period_note", "notice", "counts", "sources"):
            lines.append(f"   {j(k)}: {j(snap.get(k))},")
        lines.append('   "deals": [')
        deals = snap.get("deals", [])
        for di, d in enumerate(deals):
            comma = "," if di < len(deals) - 1 else ""
            lines.append("    " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + comma)
        lines.append("   ]")
        lines.append("  }" + ("," if si < len(snaps) - 1 else ""))
    lines.append(" ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def load_history(path: Path) -> dict:
    if path.exists():
        h = load_json(path)
        if not isinstance(h, dict) or not isinstance(h.get("snapshots"), list):
            raise SystemExit(f"{path} 형식이 올바르지 않아요(snapshots 배열 없음)")
        return h
    return {
        "schema_version": SCHEMA_VERSION,
        "description": DESCRIPTION,
        "updated_at": None,
        "latest_date": None,
        "keep_days": DEFAULT_KEEP,
        "snapshots": [],
    }


def cmd_append(args) -> int:
    deals_doc = load_json(Path(args.deals))
    if not isinstance(deals_doc.get("deals"), list):
        raise SystemExit("deals.json에 deals 배열이 없어요")
    date = args.date or deals_doc.get("as_of") or now_kst().strftime("%Y-%m-%d")

    hist_path = Path(args.history)
    history = load_history(hist_path)
    snaps = [s for s in history["snapshots"] if s.get("date") != date]
    snaps.append(make_snapshot(deals_doc, date))
    snaps.sort(key=lambda s: s.get("date") or "")

    keep = args.keep if args.keep is not None else int(history.get("keep_days") or DEFAULT_KEEP)
    if keep > 0 and len(snaps) > keep:
        snaps = snaps[-keep:]

    history.update({
        "schema_version": SCHEMA_VERSION,
        "description": DESCRIPTION,
        "updated_at": iso_now(),
        "latest_date": snaps[-1]["date"] if snaps else None,
        "keep_days": keep,
        "snapshots": snaps,
    })
    hist_path.write_text(dumps_history(history), encoding="utf-8")
    latest = snaps[-1] if snaps else {}
    print(
        f"deals_history.json 갱신: date={date} 스냅샷 {len(snaps)}건 보관"
        f" · 최신 상품 {(latest.get('counts') or {}).get('total', 0)}건"
        f" · latest_date={history['latest_date']}"
    )
    return 0


def _key(d: dict):
    return (d.get("store"), (d.get("name") or "").strip())


def _fmt_won(v):
    return "-" if v is None else f"{int(v):,}원"


def cmd_diff(args) -> int:
    history = load_history(Path(args.history))
    snaps = history["snapshots"]
    if len(snaps) < 2:
        print("비교할 이전 스냅샷이 아직 없어요(스냅샷 1건).")
        return 0
    prev, cur = snaps[-2], snaps[-1]
    pmap = {_key(d): d for d in prev.get("deals", [])}
    cmap = {_key(d): d for d in cur.get("deals", [])}

    added = [cmap[k] for k in cmap if k not in pmap]
    removed = [pmap[k] for k in pmap if k not in cmap]
    price_changed = []
    period_changed = []
    for k, c in cmap.items():
        p = pmap.get(k)
        if not p:
            continue
        if p.get("sale") != c.get("sale") or p.get("regular") != c.get("regular"):
            price_changed.append((p, c))
        if (p.get("start"), p.get("end")) != (c.get("start"), c.get("end")):
            period_changed.append((p, c))

    summary = {
        "prev_date": prev.get("date"),
        "cur_date": cur.get("date"),
        "prev_total": len(prev.get("deals", [])),
        "cur_total": len(cur.get("deals", [])),
        "added_count": len(added),
        "removed_count": len(removed),
        "price_changed_count": len(price_changed),
        "period_changed_count": len(period_changed),
    }
    if args.json:
        print(json.dumps({
            "summary": summary,
            "added": [{"store": d.get("store"), "name": d.get("name"), "sale": d.get("sale"), "end": d.get("end")} for d in added],
            "removed": [{"store": d.get("store"), "name": d.get("name"), "sale": d.get("sale")} for d in removed],
            "price_changed": [
                {"store": c.get("store"), "name": c.get("name"), "before": p.get("sale"), "after": c.get("sale")}
                for p, c in price_changed
            ],
            "period_changed": [
                {"store": c.get("store"), "name": c.get("name"),
                 "before": [p.get("start"), p.get("end")], "after": [c.get("start"), c.get("end")]}
                for p, c in period_changed
            ],
        }, ensure_ascii=False, indent=1))
        return 0

    print(f"코코트 변경 요약 — {prev.get('date')} → {cur.get('date')} "
          f"(총 {summary['prev_total']}건 → {summary['cur_total']}건)")
    print(f"  새 상품 {len(added)}건 · 삭제 {len(removed)}건 · 가격 변동 {len(price_changed)}건 · 기간 변동 {len(period_changed)}건")
    if added:
        print("  [새 상품]")
        for d in added[:25]:
            print(f"    + [{d.get('store')}] {d.get('name')} — {_fmt_won(d.get('sale'))} (~{d.get('end')})")
        if len(added) > 25:
            print(f"    … 외 {len(added) - 25}건")
    if removed:
        print("  [삭제]")
        for d in removed[:25]:
            print(f"    - [{d.get('store')}] {d.get('name')}")
        if len(removed) > 25:
            print(f"    … 외 {len(removed) - 25}건")
    if price_changed:
        print("  [가격 변동]")
        for p, c in price_changed[:25]:
            print(f"    ~ [{c.get('store')}] {c.get('name')} — {_fmt_won(p.get('sale'))} → {_fmt_won(c.get('sale'))}")
        if len(price_changed) > 25:
            print(f"    … 외 {len(price_changed) - 25}건")
    if period_changed:
        print("  [기간 변동]")
        for p, c in period_changed[:25]:
            print(f"    ~ [{c.get('store')}] {c.get('name')} — {p.get('start')}~{p.get('end')} → {c.get('start')}~{c.get('end')}")
        if len(period_changed) > 25:
            print(f"    … 외 {len(period_changed) - 25}건")
    return 0


def cmd_validate(args) -> int:
    deals_doc = load_json(Path(args.deals))
    hist = load_json(Path(args.history))
    errs = []
    if not isinstance(deals_doc.get("deals"), list) or not deals_doc["deals"]:
        errs.append("deals.json: deals 배열이 비어 있음")
    snaps = hist.get("snapshots")
    if not isinstance(snaps, list) or not snaps:
        errs.append("deals_history.json: snapshots 배열이 비어 있음")
    else:
        dates = [s.get("date") for s in snaps]
        if dates != sorted(dates):
            errs.append("snapshots가 날짜 오름차순이 아님")
        if len(set(dates)) != len(dates):
            errs.append("같은 날짜 스냅샷이 중복됨")
        if hist.get("latest_date") != dates[-1]:
            errs.append(f"latest_date({hist.get('latest_date')}) != 마지막 스냅샷 날짜({dates[-1]})")
        for s in snaps:
            if not isinstance(s.get("deals"), list):
                errs.append(f"{s.get('date')}: deals 배열 없음")
                continue
            ids = [d.get("id") for d in s["deals"]]
            if len(ids) != len(set(ids)):
                errs.append(f"{s.get('date')}: id 중복")
            c = s.get("counts") or {}
            if c.get("total") != len(s["deals"]):
                errs.append(f"{s.get('date')}: counts.total 불일치")
    if errs:
        print("검증 실패:\n  - " + "\n  - ".join(errs))
        return 1
    print(f"검증 OK — 스냅샷 {len(snaps)}건 · 최신 {hist.get('latest_date')} · "
          f"최신 상품 {len(snaps[-1]['deals'])}건 · deals.json {len(deals_doc['deals'])}건")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="코코트 deals_history.json 관리")
    p.add_argument("--deals", default=str(DEFAULT_DEALS), help="deals.json 경로")
    p.add_argument("--history", default=str(DEFAULT_HISTORY), help="deals_history.json 경로")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("append", help="현재 deals.json을 스냅샷으로 추가(같은 날짜는 교체)")
    pa.add_argument("--date", default=None, help="스냅샷 날짜 YYYY-MM-DD (기본: deals.json as_of)")
    pa.add_argument("--keep", type=int, default=None, help=f"보관 스냅샷 수 (기본 {DEFAULT_KEEP})")
    pa.set_defaults(func=cmd_append)

    pd = sub.add_parser("diff", help="최근 두 스냅샷 비교")
    pd.add_argument("--json", action="store_true", help="JSON으로 출력")
    pd.set_defaults(func=cmd_diff)

    pv = sub.add_parser("validate", help="구조 검증")
    pv.set_defaults(func=cmd_validate)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
