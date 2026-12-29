"""Job Hunt Swarm — a small multi-agent job-search assistant on persistent typed state."""

from .agents import Matcher, Scout, Tracker
from .blackboard import Blackboard

__all__ = ["Blackboard", "Scout", "Matcher", "Tracker"]
