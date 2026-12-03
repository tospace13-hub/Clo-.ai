"""`cloe match`, `cloe tone-check` and `cloe tone-report` (Sprint 4). Nothing here contacts
anyone: matches are proposals the team approves, the tone check scores drafts."""

from __future__ import annotations

import argparse
import re
import sys

from cloe import compose, config, llm, matching, records, tonecheck, workorders
from cloe.cmd_compose import tone_reader
from cloe.cmd_network import open_db


def _err(msg: str) -> int:
    print(f"FAIL {msg}", file=sys.stderr)
    return 1


def _what(m) -> str:
    return f"document: {m['doc_title']}" if m["document_id"] else f"company: {m['other_name']}"


def cmd_match(args: argparse.Namespace, settings: config.Settings) -> int:
    conn = open_db(settings)
    try:
        if args.action in ("approve", "reject"):
            if not args.ids:
                return _err(f"cloe match {args.action} <id> [<id> …]")
            for mid in args.ids:
                note = matching.decide(conn, int(mid), args.action == "approve")
                print(f"OK   match #{mid} {args.action}d" + (f"; {note}" if note else ""))
            return 0
        if args.action == "agreed":
            if len(args.ids) != 2 or not args.evidence:
                return _err("cloe match agreed <id> <email> --evidence \"where and when\"")
            matching.record_agreed(conn, int(args.ids[0]), args.ids[1], args.evidence)
            print(f"OK   recorded: {args.ids[1]} agreed to the introduction of match "
                  f"#{args.ids[0]}")
            return 0
        company_ids = None
        if args.company:
            company_ids = []
            for query in args.company:
                found = records.lookup_company(conn, query)
                if len(found) != 1:
                    return _err(f"--company {query!r} matches {len(found)} companies")
                company_ids.append(found[0]["id"])
        if args.action == "list":
            rows = [r for cid in (company_ids or [None])
                    for r in matching.listing(conn, args.status, cid)]
            for r in rows:
                print(f"#{r['id']:<4} {r['status']:<9} {r['score']:<5.2f} "
                      f"{r['format'] or '-':<11} {r['company_name']} ← {_what(r)}")
                print(f"      {r['rationale']}")
            print(f"{len(rows)} match{'es' if len(rows) != 1 else ''}")
            return 0
        chosen = matching.companies(conn, company_ids, args.limit)
        engine = args.engine or settings.engine
        if engine == "workorder":
            path = workorders.write_match_order(conn, workorders.WORKORDER_DIR, chosen,
                                                args.min_score)
            if path is None:
                print("OK   nothing to match: no company has needs or facts with candidates")
                return 0
            print(f"OK   work order written: {path}")
            print("     ask Claude Code on the MacBook to run it, then: uv run cloe workorder "
                  f"ingest {path.name[:3]}")
            return 0
        if settings.fake_llm:
            reader = llm.FakeClaude(settings, {"MatchJudgement": lambda content: (
                matching.standin_judgement(_cands_of(conn, content)))}, conn)
        elif settings.anthropic_api_key:
            reader = llm.Claude(settings, conn)
        else:
            return _err("no ANTHROPIC_API_KEY: use --engine workorder, or CLOE_FAKE=1 for a "
                        "dry run")
        out = matching.run(conn, reader, settings.canary, chosen, min_score=args.min_score)
    except ValueError as exc:
        return _err(str(exc))
    finally:
        conn.close()
    print(f"OK   {out['companies']} companies judged: {out['proposed']} matches proposed, "
          f"{out['below']} below {args.min_score}, {out['dropped']} dropped by the checks; "
          f"{out['nothing']} companies with nothing to match"
          + (" — CLOE_FAKE=1: a stand-in, not a judgement" if settings.fake_llm else ""))
    for e in out["errors"]:
        print(f"WARN {e}")
    print("     next: uv run cloe match list")
    return 0


def _cands_of(conn, content) -> list[matching.Candidate]:
    """The stand-in reads which company the block is about and rebuilds its candidates."""
    text = "".join(b.get("text", "") for b in content)
    cid = int(re.search(r'source="match:company-(\d+)"', text).group(1))
    return matching.candidates(conn, conn.execute("SELECT * FROM company WHERE id = ?",
                                                  (cid,)).fetchone())


def cmd_tone_check(args: argparse.Namespace, settings: config.Settings) -> int:
    conn = open_db(settings)
    try:
        ids = [int(i) for i in args.ids] or (tonecheck.unchecked(conn) if args.all else [])
        if not ids:
            if args.all:
                print("OK   every open draft has had the tone check")
                return 0
            return _err("cloe tone-check <message id> [<id> …], or --all")
        for mid in ids:
            compose.get(conn, mid)
        engine = args.engine or settings.engine
        reader = None if engine == "workorder" else tone_reader(settings, conn)
        if reader is None:
            if engine != "workorder":
                return _err("no ANTHROPIC_API_KEY: use --engine workorder, or CLOE_FAKE=1 "
                            "for a dry run")
            path = workorders.write_tone_order(conn, workorders.WORKORDER_DIR, ids)
            if path is None:
                return _err("nothing to check")
            print(f"OK   work order written for {len(ids)} drafts: {path}")
            print("     ask Claude Code on the MacBook to run it, then: uv run cloe workorder "
                  f"ingest {path.name[:3]}")
            return 0
        failed = 0
        for mid in ids:
            res = tonecheck.check(conn, reader, settings.canary, mid,
                                  engine="standin" if settings.fake_llm else "api")
            failed += not res.passed
            print(f"{'OK  ' if res.passed else 'FAIL'} #{mid} tone {res.score}"
                  + ("" if res.passed else " — blocked"))
            for f in res.failures:
                print(f"     - {f}")
    except ValueError as exc:
        return _err(str(exc))
    finally:
        conn.close()
    return 1 if failed else 0


def cmd_tone_report(args: argparse.Namespace, settings: config.Settings) -> int:
    conn = open_db(settings)
    try:
        r = tonecheck.report(conn, args.last)
    finally:
        conn.close()
    print(f"Tone report: the last {r['sent']} sent messages, {r['checked']} with a tone check")
    if r["unchecked"]:
        print("not checked on their final text: " + ", ".join(f"#{i}" for i in r["unchecked"])
              + "  (uv run cloe tone-check <id>)")
    if r["checked"]:
        print(f"mean score: {r['mean']}")
        if r["most_missed"]:
            rule, count = r["most_missed"]
            print(f"rule missed most: {tonecheck.rule_label(rule)} ({count}×)")
        print("lowest: " + ", ".join(f"#{i} ({s})" for i, s in r["lowest"]))
        print("RAISE WITH CHLOE: the mean is below 0.9 or a rule was missed more than twice "
              "(tone.md §10)" if r["raise"] else "OK   within tone.md §10's limits")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("match", help="propose what to bring to whom; the team approves")
    p.add_argument("action", nargs="?", default="run",
                   choices=("run", "list", "approve", "reject", "agreed"))
    p.add_argument("ids", nargs="*", help="match ids (approve, reject); id and email (agreed)")
    p.add_argument("--company", action="append", help="only this company (repeatable)")
    p.add_argument("--min-score", type=float, default=matching.DEFAULT_MIN_SCORE)
    p.add_argument("--limit", type=int, default=20, help="companies per run")
    p.add_argument("--status", choices=("proposed", "approved", "rejected", "used"))
    p.add_argument("--evidence", help="agreed: where and when they said yes")
    p.add_argument("--engine", choices=config.ENGINES)
    p.set_defaults(func=cmd_match)

    p = sub.add_parser("tone-check", help="the model tone check of tone.md §10 on drafts")
    p.add_argument("ids", nargs="*")
    p.add_argument("--all", action="store_true", help="every open draft not yet checked")
    p.add_argument("--engine", choices=config.ENGINES)
    p.set_defaults(func=cmd_tone_check)

    p = sub.add_parser("tone-report", help="score what was sent (tone.md §10)")
    p.add_argument("--last", type=int, default=20)
    p.set_defaults(func=cmd_tone_report)
