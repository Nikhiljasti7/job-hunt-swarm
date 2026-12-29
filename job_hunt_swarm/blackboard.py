"""Persistent typed blackboard — the shared state every agent reads and writes.

Mirrors the Irys Stateful Swarms idea (see https://github.com/dl1683/irys-stateful-swarms):
state is plain JSON in the project, entries are typed (observation / analysis /
strategy / gap), and every entry carries provenance (which agent, from what source)
and a confidence. A new session loads the same file and resumes exactly where the
last one stopped — no database, no hosted service, no API calls.

If you run an MCP-capable agent (Claude Code / Codex), the same concept is available
as the official blackboard MCP server:  npx @iqidis/blackboard-mcp
(see .mcp.json in the project root). This module is the zero-dependency equivalent
so the demo runs anywhere Python 3.10+ runs.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ENTRY_TYPES = {"observation", "analysis", "strategy", "gap"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _entry_id(entry_type: str, role_id: str, payload: dict) -> str:
    raw = json.dumps([entry_type, role_id, payload], sort_keys=True)
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


class Blackboard:
    """One JSON file. Agents append typed entries; nothing is ever overwritten."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        if self.path.exists():
            self.state = json.loads(self.path.read_text())
        else:
            self.state = {
                "version": 1,
                "created_at": _now(),
                "sessions": [],
                "profile": None,
                "roles": {},      # role_id -> role posting (written by Scout)
                "entries": [],    # typed entries, append-only
            }

    # -- session bookkeeping -------------------------------------------------
    def start_session(self, label: str) -> int:
        self.state["sessions"].append({"label": label, "started_at": _now()})
        return len(self.state["sessions"])

    # -- writes --------------------------------------------------------------
    def set_profile(self, profile: dict) -> None:
        self.state["profile"] = profile

    def add_role(self, role: dict) -> str:
        role_id = role["id"]
        self.state["roles"][role_id] = role
        return role_id

    def post(self, entry_type: str, agent: str, role_id: str,
             content: dict, confidence: float, provenance: str) -> dict | None:
        """Append a typed entry. Returns None if an identical entry exists (dedupe)."""
        if entry_type not in ENTRY_TYPES:
            raise ValueError(f"unknown entry type: {entry_type}")
        entry_id = _entry_id(entry_type, role_id, content)
        if any(e["id"] == entry_id for e in self.state["entries"]):
            return None
        entry = {
            "id": entry_id,
            "type": entry_type,
            "agent": agent,
            "role_id": role_id,
            "content": content,
            "confidence": round(confidence, 2),
            "provenance": provenance,
            "session": len(self.state["sessions"]),
            "created_at": _now(),
        }
        self.state["entries"].append(entry)
        return entry

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.state, indent=2) + "\n")

    # -- reads ---------------------------------------------------------------
    def entries_for(self, role_id: str, entry_type: str | None = None) -> list[dict]:
        return [e for e in self.state["entries"]
                if e["role_id"] == role_id
                and (entry_type is None or e["type"] == entry_type)]

    def latest(self, role_id: str, entry_type: str) -> dict | None:
        matches = self.entries_for(role_id, entry_type)
        return matches[-1] if matches else None

    def unprocessed_roles(self) -> list[str]:
        """Roles Scout found that Matcher has not scored yet — the resume queue."""
        scored = {e["role_id"] for e in self.state["entries"] if e["type"] == "analysis"}
        return [rid for rid in self.state["roles"] if rid not in scored]

    def pending_actions(self) -> list[dict]:
        """Latest Tracker decision per role that still needs a human/agent action."""
        actions = []
        for role_id in self.state["roles"]:
            decision = self.latest(role_id, "strategy")
            if decision and decision["content"]["status"] in ("shortlisted", "review"):
                actions.append({"role_id": role_id, **decision["content"]})
        return actions
