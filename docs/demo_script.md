# 2-minute demo script

**Setup:** terminal in the project root, font size up. Delete `state/blackboard.json` first.
Screenshots to capture: (1) session 1 output, (2) resume output showing carried-over
pending actions, (3) `results/tracker.html` in a browser.

| Time | Say | Do |
|---|---|---|
| 0:00 | "I'm a fresher job-hunting in Bengaluru. Every tool forgets what it checked yesterday. Job Hunt Swarm is three agents sharing one persistent blackboard — the Irys Stateful Swarms idea." | Show README architecture diagram |
| 0:20 | "Scout collects postings, Matcher scores them against my profile with reasons, Tracker records the next action." | `python -m job_hunt_swarm.cli demo` |
| 0:45 | "AI/ML intern: 100. IT systems role: 75, with the exact gaps — Windows Server, networking. Senior role in another city: 0, skipped, and the reasoning is saved." | Point at matcher/tracker lines |
| 1:05 | "Now the important part. I close everything." | Close terminal, reopen |
| 1:15 | "A new session reloads the blackboard. Pending actions carried over, nothing recomputed. A new posting arrives and only that one gets processed." | `python -m job_hunt_swarm.cli resume` |
| 1:40 | "The tracker view renders straight from the same state file." | `python -m job_hunt_swarm.cli export`, open `results/tracker.html` |
| 1:55 | "Typed entries, provenance, plain JSON, zero API cost — and the same contract as the blackboard MCP server, so any agent can join the swarm. That's Job Hunt Swarm." | Show `state/blackboard.json` briefly |

**GTM post (publish by 27 Dec, after Nikhil approves):** the Challenge 02 form asks
for a social-media post of the demo video (up to 3 minutes, YouTube or LinkedIn).
Build-in-public post: the fresher job-hunt pain, the three agents, the resume moment
(GIF/screenshot of session 2), link to the public repo, include **#ProveItWithIRYS**,
tag Irys / Hack2skill. Doubles as portfolio proof for interviews and freelance clients.
Verified deadline: **1 Jan 2027, 11:59 PM IST** — see `docs/submission_draft.md`.
