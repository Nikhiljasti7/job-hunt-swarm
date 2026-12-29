"""The three swarm agents. Each reads the blackboard, does one job, writes back.

Scout   -> observation entries (what the posting says)
Matcher -> analysis + gap entries (how well it fits the candidate, and what is missing)
Tracker -> strategy entries (status + next action, resumable next session)

Scoring is deliberately transparent rules, not a black-box model: every point is
explained in the analysis entry, so a fresher can see *why* a role ranked where it did.
An LLM scorer can replace Matcher.score() later without touching the state format.
"""

from __future__ import annotations

from .blackboard import Blackboard

# Skill aliases so "React.js" in a posting matches "react" on a profile, etc.
ALIASES = {
    "react.js": "react", "reactjs": "react", "node.js": "node", "nodejs": "node",
    "js": "javascript", "ml": "machine learning", "genai": "generative ai",
    "llms": "llm", "postgres": "postgresql", "k8s": "kubernetes",
}


def normalise(skill: str) -> str:
    s = skill.strip().lower()
    return ALIASES.get(s, s)


class Scout:
    name = "scout"

    def ingest(self, board: Blackboard, role: dict) -> bool:
        """Add a posting to shared state. Returns False for a duplicate posting."""
        key = (role["company"].lower(), role["title"].lower())
        for existing in board.state["roles"].values():
            if (existing["company"].lower(), existing["title"].lower()) == key:
                return False
        board.add_role(role)
        board.post(
            "observation", self.name, role["id"],
            {"title": role["title"], "company": role["company"],
             "location": role["location"], "level": role["level"],
             "skills_required": role["skills"], "posted_days_ago": role["posted_days_ago"]},
            confidence=1.0, provenance=role.get("source", "sample data"),
        )
        return True


class Matcher:
    name = "matcher"

    def score(self, board: Blackboard, role_id: str) -> dict:
        role = board.state["roles"][role_id]
        profile = board.state["profile"]
        have = {normalise(s) for s in profile["skills"]}
        want = [normalise(s) for s in role["skills"]]
        matched = [s for s in want if s in have]
        missing = [s for s in want if s not in have]

        reasons, points = [], 0.0
        # Skills: up to 60 points, proportional to coverage.
        skill_pts = 60 * (len(matched) / len(want)) if want else 0
        points += skill_pts
        reasons.append(f"skills {len(matched)}/{len(want)} matched (+{skill_pts:.0f}/60)")
        # Location: up to 20.
        if role["location"].lower() == profile["location"].lower():
            points += 20; reasons.append(f"based in {role['location']} (+20/20)")
        elif role["location"].lower() == "remote":
            points += 15; reasons.append("remote (+15/20)")
        else:
            reasons.append(f"location {role['location']} != {profile['location']} (+0/20)")
        # Experience level: up to 20. Fresher-friendly roles score full.
        if role["level"] in ("internship", "entry-level", "fresher"):
            points += 20; reasons.append(f"{role['level']} role, fresher-friendly (+20/20)")
        elif role["level"] == "1-2 years":
            points += 8; reasons.append("asks 1-2 years, stretch role (+8/20)")
        else:
            reasons.append(f"asks {role['level']}, above profile (+0/20)")
        # Recency: small bonus, fresh postings get seen first.
        if role["posted_days_ago"] <= 3:
            points += 5; reasons.append("posted in last 3 days (+5 bonus)")

        result = {"score": min(round(points), 100), "matched_skills": matched,
                  "missing_skills": missing, "reasons": reasons}
        board.post("analysis", self.name, role_id, result,
                   confidence=0.9, provenance="rule-based matcher v1")
        if missing:
            board.post("gap", self.name, role_id,
                       {"missing_skills": missing,
                        "suggestion": f"learn or evidence: {', '.join(missing[:3])}"},
                       confidence=0.85, provenance="rule-based matcher v1")
        return result


class Tracker:
    name = "tracker"

    def decide(self, board: Blackboard, role_id: str) -> dict:
        analysis = board.latest(role_id, "analysis")
        if analysis is None:
            raise ValueError(f"role {role_id} has not been scored yet")
        score = analysis["content"]["score"]
        role = board.state["roles"][role_id]
        if score >= 70:
            status, action = "shortlisted", f"Apply to {role['company']} and tailor resume bullets to matched skills"
        elif score >= 50:
            status, action = "review", f"Review {role['company']} posting; close the top skill gap before applying"
        else:
            status, action = "skipped", f"Skip {role['company']} for now; revisit if profile changes"
        decision = {"status": status, "score": score, "next_action": action}
        board.post("strategy", self.name, role_id, decision,
                   confidence=0.9, provenance=f"tracker thresholds on matcher score {score}")
        return decision
