#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키워드 심마니 — keywords.json 제목·소제목 후처리 갱신 (v5.2).

NAVER API 키가 없는 환경에서도 기존 keyword-radar/keywords.json의 제목(title)·소제목(subheads)만
collect_keywords.py의 최신 title_for() / subheads_for() 규칙으로 다시 계산해 정합성을 맞춘다.
수치·등급·분류(purpose) 등 실측 데이터는 건드리지 않는다.

다음 GitHub Actions 실행 때는 collect_keywords.py가 title_for()의 같은 규칙으로 제목을 새로 쓰므로
이 후처리를 다시 돌리지 않아도 유지된다.

사용 예:
  python3 keyword-radar/refresh_titles.py --dry-run
  python3 keyword-radar/refresh_titles.py
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))


def load_collector():
    spec = importlib.util.spec_from_file_location("collect_keywords", HERE / "collect_keywords.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(description="keywords.json의 제목·소제목을 최신 title_for() 규칙으로 갱신")
    ap.add_argument("--file", default=str(HERE / "keywords.json"), help="대상 keywords.json 경로")
    ap.add_argument("--year", type=int, default=datetime.now(KST).year, help="제목 안 연도 기준(기본: KST 올해)")
    ap.add_argument("--dry-run", action="store_true", help="변경만 출력하고 파일은 쓰지 않는다")
    args = ap.parse_args()

    path = Path(args.file)
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("items") or []
    ck = load_collector()

    changed_titles = []
    changed_subheads = []
    for it in items:
        kw = str(it.get("keyword") or "")
        cat = str(it.get("category") or "")
        purpose = str(it.get("purpose") or "info")
        new_title = ck.title_for(kw, cat, purpose, args.year)
        if new_title and new_title != it.get("title"):
            changed_titles.append({"keyword": kw, "purpose": purpose, "category": cat,
                                   "old": it.get("title"), "new": new_title})
            it["title"] = new_title
        new_subheads = ck.subheads_for(kw, cat, purpose)
        if new_subheads and new_subheads != it.get("subheads"):
            changed_subheads.append({"keyword": kw, "old": it.get("subheads"), "new": new_subheads})
            it["subheads"] = new_subheads

    print(f"대상 {len(items)}개 · 제목 변경 {len(changed_titles)}건 · 소제목 변경 {len(changed_subheads)}건")
    for c in changed_titles:
        print(f"  [{c['purpose']}] {c['keyword']}\n    - {c['old']}\n    + {c['new']}")

    if args.dry_run:
        print("(dry-run) 파일을 쓰지 않았습니다.")
        return 0
    if changed_titles or changed_subheads:
        data["items"] = items
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"저장 완료: {path}")
    else:
        print("변경 없음 — 파일을 그대로 두었습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
