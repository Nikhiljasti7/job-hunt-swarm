# Job Hunt Swarm

A small multi-agent job-search assistant built on **persistent typed state** —
the core idea of [Irys Stateful Swarms](https://github.com/dl1683/irys-stateful-swarms),
applied to a problem every fresher in Bengaluru is living right now: dozens of
postings, no memory of what was already checked, and no clear next action.

Built for **IRYS Presents Prove & Build (Challenge 02 — Open-Source Engineering & Building)**.

## The idea

Most job-search tools are stateless: close the tab and the reasoning is gone.
Job Hunt Swarm keeps one **blackboard** — plain JSON in the project, no database,
no hosted service — that three agents read and write as typed entries:

| Agent | Writes | Job |
|---|---|---|
| **Scout** | `observation` | Collects a role posting into shared state (deduped by company + title) |
| **Matcher** | `analysis`, `gap` | Scores the role 0–100 against the candidate profile, with every point explained, and records the missing skills |
| **Tracker** | `strategy` | Records status (shortlisted / review / skipped) and the next action |

Every entry carries provenance (which agent, from what source) and a confidence.
Because state persists, **a new session resumes exactly where the last stopped**:
pending actions carry over, already-scored roles are never recomputed, and only
new postings enter the queue. That resume moment is the demo.

## Run it (Python 3.10+, zero dependencies, zero cost)

```bash
python -m job_hunt_swarm.cli demo     # session 1: scout -> match -> track 3 sample roles
python -m job_hunt_swarm.cli resume   # session 2: reload state, add 1 new role, keep going
python -m job_hunt_swarm.cli status   # tracker view from saved state
python -m job_hunt_swarm.cli export   # self-contained HTML tracker (results/tracker.html)
python -m unittest discover -s tests -v
```

Sample run (full transcript in `results/demo_run.txt`):

```text
Session 1: fresh blackboard at state/blackboard.json
  [scout]   collected: AI/ML Intern @ Acme Cloud (sample) (Bengaluru)
  [matcher] AI/ML Intern @ Acme Cloud (sample): 100/100
  [tracker] -> shortlisted: Apply to Acme Cloud (sample) and tailor resume bullets...
  [matcher] Senior Backend Engineer @ Globex (sample): 0/100
  [tracker] -> skipped: Skip Globex (sample) for now...
Session 2: reloaded blackboard — 3 roles, 11 entries from earlier session(s).
Pending actions carried over: ...
  [scout]   collected new posting: Full-Stack Developer (Fresher) @ Initech (sample)
  [matcher] Full-Stack Developer (Fresher) @ Initech (sample): 85/100
```

All roles and the candidate profile are **sample, anonymised data** — no personal
application data anywhere in this repo.

## Architecture

```mermaid
flowchart LR
    S[Scout agent] -- observation --> B[(Blackboard<br/>state/blackboard.json<br/>typed entries + provenance)]
    B -- unprocessed roles --> M[Matcher agent]
    M -- analysis + gap --> B
    B -- scored roles --> T[Tracker agent]
    T -- strategy: status + next action --> B
    B -- pending actions --> N[Next session /<br/>another agent resumes]
```

See `docs/architecture.md` for the state format and design decisions, and
`docs/demo_script.md` for the 2-minute demo walkthrough.

## Relation to Irys Stateful Swarms

The organiser's recommended launchpad is
[irys-stateful-swarms](https://github.com/dl1683/irys-stateful-swarms): agents
coordinate through a persistent blackboard of typed entries (observation, analysis,
calculation, strategy, gap) with provenance and cross-session persistence, also
available zero-cost as the `@iqidis/blackboard-mcp` MCP server for Claude Code / Codex
(config included in `.mcp.json`).

Job Hunt Swarm implements that same contract in dependency-free Python so it runs
anywhere with no API key: same entry types, same append-only provenance, same
"state is plain JSON in your project" property. The full swarm runtime
(`python -m src.cli run <task_directory>`) needs an LLM provider API key; swapping
`Matcher.score()` for an LLM scorer, or pointing the agents at the blackboard MCP
server, needs no change to the state format.

## Why this problem (Product Sense)

A fresher applying in Dec–Jan faces hundreds of postings across boards and career
portals, most irrelevant (senior roles, wrong city, stale listings). The pain is not
finding postings — it is remembering what was checked, why it was skipped, and what
to do next, across days. Persistent shared state between specialised agents is
exactly the missing piece, and the matcher explains every score so the candidate
learns which skill gap to close next.

## Roadmap

- LLM-backed matcher (semantic skill matching) behind the same `analysis` entry type
- Scout connectors for job-board / career-portal feeds and job-alert email
- Deadline + follow-up reminders from Tracker `strategy` entries
- Blackboard MCP mode so any MCP agent can join the swarm

## Licence

MIT.
