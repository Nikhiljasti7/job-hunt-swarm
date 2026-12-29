# Architecture

## Components

- `job_hunt_swarm/blackboard.py` — persistent typed state. One JSON file
  (`state/blackboard.json`), append-only entries, dedupe by content hash,
  session bookkeeping, resume queues (`unprocessed_roles`, `pending_actions`).
- `job_hunt_swarm/agents.py` — Scout, Matcher, Tracker. Each agent is stateless;
  all memory lives on the blackboard, so any agent (or a future session) can
  pick up another's work.
- `job_hunt_swarm/cli.py` — `demo` / `resume` / `status` / `export` commands.
- `data/` — sample anonymised profile + postings. No personal data.

## Blackboard state format

```json
{
  "version": 1,
  "sessions": [{"label": "demo session 1", "started_at": "..."}],
  "profile": {"location": "Bengaluru", "level": "fresher", "skills": ["Python", "..."]},
  "roles": {"role-001": {"title": "AI/ML Intern", "company": "Acme Cloud (sample)", "...": "..."}},
  "entries": [
    {"id": "a1b2c3d4e5f6", "type": "observation", "agent": "scout",
     "role_id": "role-001", "content": {"...": "..."}, "confidence": 1.0,
     "provenance": "sample data", "session": 1, "created_at": "..."},
    {"id": "...", "type": "analysis", "agent": "matcher", "role_id": "role-001",
     "content": {"score": 100, "matched_skills": ["python"], "missing_skills": [],
                 "reasons": ["skills 5/5 matched (+60/60)", "..."]},
     "confidence": 0.9, "provenance": "rule-based matcher v1", "session": 1, "created_at": "..."},
    {"id": "...", "type": "strategy", "agent": "tracker", "role_id": "role-001",
     "content": {"status": "shortlisted", "score": 100, "next_action": "Apply to ..."},
     "confidence": 0.9, "provenance": "tracker thresholds on matcher score 100",
     "session": 1, "created_at": "..."}
  ]
}
```

Entry types follow Irys Stateful Swarms: `observation`, `analysis`, `strategy`,
`gap` (plus `calculation` upstream, unused here). Entries are never edited or
deleted — a changed decision is a new entry, and readers take the latest per
role/type. That gives a full audit trail of why a role was shortlisted or skipped.

## Matcher scoring (transparent by design)

| Signal | Points |
|---|---|
| Skill coverage (matched / required, with alias normalisation e.g. React.js → react) | 0–60 |
| Location (same city 20, remote 15, elsewhere 0) | 0–20 |
| Experience level (internship/entry/fresher 20, 1–2 years 8, senior 0) | 0–20 |
| Posted within 3 days | +5 bonus (capped at 100) |

Every point is written into the `analysis` entry's `reasons`, and missing skills
become a `gap` entry with a learning suggestion. Tracker thresholds:
≥70 shortlisted, 50–69 review, <50 skipped.

## Design decisions

1. **State is the product.** Agents are interchangeable; the blackboard is the
   accumulated understanding. This is the Stateful Swarms thesis applied to job hunting.
2. **Zero dependencies, zero API keys.** The demo must run for any judge in seconds.
   An LLM scorer or the `@iqidis/blackboard-mcp` server can slot in behind the
   same entry contract (see `.mcp.json`).
3. **Explainable scores.** A fresher needs to know *why*, and which gap to close —
   not a black-box ranking.
4. **Sample data only.** The public demo never contains real application data.
