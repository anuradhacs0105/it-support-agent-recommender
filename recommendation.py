from models import SupportAgent, AgentSkill, AgentAssignment, SupportCase

def recommend_agents(case, limit=5):
    """Rank eligible agents using skill, experience, availability and history.

    Score = 50% skill match + 20% experience + 20% availability/workload
            + 10% previous relevant work.
    Unavailable agents and agents at max workload are excluded.
    """
    required = (case.category.required_skill or "").strip().lower()
    agents = SupportAgent.query.all()
    results = []
    for agent in agents:
        if agent.status != "Available":
            continue
        active_count = (SupportCase.query
            .join(AgentAssignment, AgentAssignment.case_id == SupportCase.id)
            .filter(AgentAssignment.agent_id == agent.id,
                    SupportCase.status.in_(["Open", "In Progress"]))
            .count())
        if active_count >= (agent.max_workload or 1):
            continue

        matching = [s for s in agent.skills if s.skill_name.lower() == required]
        skill = max([s.proficiency for s in matching], default=0) / 5 * 100
        experience = min(float(agent.experience_years or 0) / 10, 1) * 100
        capacity = max(0, 1 - active_count / max(agent.max_workload or 1, 1)) * 100

        # Historical experience: completed cases in the same category.
        history_count = (SupportCase.query
            .join(AgentAssignment, AgentAssignment.case_id == SupportCase.id)
            .filter(AgentAssignment.agent_id == agent.id,
                    SupportCase.category_id == case.category_id,
                    SupportCase.status == "Resolved")
            .count())
        history = min(history_count / 10, 1) * 100

        score = 0.50 * skill + 0.20 * experience + 0.20 * capacity + 0.10 * history
        results.append({
            "agent": agent, "score": round(score, 1), "skill": round(skill),
            "experience": round(experience), "capacity": round(capacity),
            "history": round(history), "active_count": active_count
        })
    return sorted(results, key=lambda x: x["score"], reverse=True)[:limit]
