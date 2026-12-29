"""Command line: run a session, resume a later one, or view the tracker.

  python -m job_hunt_swarm.cli demo     # session 1: scout -> match -> track (3 sample roles)
  python -m job_hunt_swarm.cli resume   # session 2: reload state, add 1 new role, keep going
  python -m job_hunt_swarm.cli status   # print the tracker view from saved state
  python -m job_hunt_swarm.cli export   # write a self-contained HTML tracker view

State lives in state/blackboard.json. Delete it to start over.
All roles/profile are sample, anonymised data — no personal application data.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

from .agents import Matcher, Scout, Tracker
from .blackboard import Blackboard

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "blackboard.json"


def _load(name: str):
    return json.loads((ROOT / "data" / name).read_text())


def _process(board: Blackboard, role_ids: list[str]) -> None:
    matcher, tracker = Matcher(), Tracker()
    for role_id in role_ids:
        role = board.state["roles"][role_id]
        result = matcher.score(board, role_id)
        decision = tracker.decide(board, role_id)
        print(f"  [matcher] {role['title']} @ {role['company']}: {result['score']}/100"
              f"  (matched: {', '.join(result['matched_skills']) or 'none'}"
              f"; missing: {', '.join(result['missing_skills']) or 'none'})")
        print(f"  [tracker] -> {decision['status']}: {decision['next_action']}")


def cmd_demo() -> None:
    if STATE.exists():
        STATE.unlink()
    board = Blackboard(STATE)
    n = board.start_session("demo session 1")
    board.set_profile(_load("sample_profile.json"))
    print(f"Session {n}: fresh blackboard at {STATE.relative_to(ROOT)}")
    scout = Scout()
    new = []
    for role in _load("sample_roles.json")[:3]:
        if scout.ingest(board, role):
            new.append(role["id"])
            print(f"  [scout]   collected: {role['title']} @ {role['company']} ({role['location']})")
    _process(board, new)
    board.save()
    print(f"State saved: {len(board.state['entries'])} typed entries. "
          "Close everything — run `resume` later and the swarm picks up here.")


def cmd_resume() -> None:
    board = Blackboard(STATE)
    n = board.start_session("demo session 2 (resume)")
    print(f"Session {n}: reloaded blackboard — {len(board.state['roles'])} roles, "
          f"{len(board.state['entries'])} entries from earlier session(s).")
    print("Pending actions carried over:")
    for action in board.pending_actions():
        print(f"  - [{action['status']}] {action['next_action']}")
    scout = Scout()
    new = []
    for role in _load("sample_roles.json")[3:]:
        if scout.ingest(board, role):
            new.append(role["id"])
            print(f"  [scout]   collected new posting: {role['title']} @ {role['company']}")
    _process(board, board.unprocessed_roles())
    board.save()
    print("State saved again — nothing from session 1 was recomputed or lost.")


def _tracker_rows(board: Blackboard) -> list[dict]:
    rows = []
    for role_id, role in board.state["roles"].items():
        analysis = board.latest(role_id, "analysis")
        decision = board.latest(role_id, "strategy")
        rows.append({
            "role": f"{role['title']} @ {role['company']}",
            "location": role["location"], "level": role["level"],
            "score": analysis["content"]["score"] if analysis else None,
            "status": decision["content"]["status"] if decision else "unprocessed",
            "next_action": decision["content"]["next_action"] if decision else "run matcher",
        })
    return sorted(rows, key=lambda r: (r["score"] is None, -(r["score"] or 0)))


def cmd_status() -> None:
    board = Blackboard(STATE)
    print(f"{'SCORE':<7}{'STATUS':<14}ROLE / NEXT ACTION")
    for row in _tracker_rows(board):
        print(f"{str(row['score']):<7}{row['status']:<14}{row['role']} ({row['location']}, {row['level']})")
        print(f"{'':<21}-> {row['next_action']}")


def cmd_export() -> None:
    board = Blackboard(STATE)
    rows = "\n".join(
        f"<tr><td>{r['score']}</td><td>{html.escape(r['status'])}</td>"
        f"<td>{html.escape(r['role'])}</td><td>{html.escape(r['location'])}</td>"
        f"<td>{html.escape(r['next_action'])}</td></tr>"
        for r in _tracker_rows(board))
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Job Hunt Swarm — tracker</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;background:#0f172a;color:#e2e8f0}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:.6rem;border-bottom:1px solid #334155;text-align:left}}
h1{{font-size:1.4rem}}.sub{{color:#94a3b8}}</style></head><body>
<h1>Job Hunt Swarm — tracker view</h1>
<p class="sub">Rendered from the persistent blackboard ({len(board.state['entries'])} typed entries,
{len(board.state['sessions'])} session(s)). Sample data only.</p>
<table><tr><th>Score</th><th>Status</th><th>Role</th><th>Location</th><th>Next action</th></tr>
{rows}</table></body></html>"""
    out = ROOT / "results" / "tracker.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page)
    print(f"Wrote {out.relative_to(ROOT)} — open it in a browser for the screenshot.")


COMMANDS = {"demo": cmd_demo, "resume": cmd_resume, "status": cmd_status, "export": cmd_export}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if cmd not in COMMANDS:
        sys.exit(f"usage: python -m job_hunt_swarm.cli [{'|'.join(COMMANDS)}]")
    COMMANDS[cmd]()
