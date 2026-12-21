"""Runnable Rishu example — fully offline, standard library only.

    PYTHONPATH=. python3 examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rishu import AgentOrchestrator, UserProfile  # noqa: E402


def main() -> None:
    agent = AgentOrchestrator(profile=UserProfile(name="Asha"),
                              auto_approve_writes=True)

    for message in [
        "Hello Rishu!",
        "Remember that I take my coffee black, no sugar #preferences",
        "Add task: Finish the quarterly report",
        "Remind me to water the plants in 45 minutes",
        "Calculate 18 * 24 + 7",
        "Plan: learn conversational Spanish",
        "Give me my daily briefing",
    ]:
        print(f"\nYou:   {message}")
        print(f"Rishu: {agent.handle_message(message).text}")

    print("\n--- Approval flow (external tool) ---")
    result = agent.execute_tool("web_search", {"query": "Spanish podcasts"})
    print(f"Before approval: {result.status}")
    approved = agent.approve(result.approval_id)
    print(f"After approval:  {approved.output['notice']}")

    print(f"\nState: {len(agent.memory)} memories, {len(agent.tasks)} tasks, "
          f"{len(agent.goals)} goal(s), {len(agent.reminders)} reminder(s), "
          f"{len(agent.tools.audit_log)} audit entries.")


if __name__ == "__main__":
    main()
