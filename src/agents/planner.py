from src.state import Plan, Task


def fallback_plan(objective: str, depth: str) -> Plan:
    angles = ["Core evidence", "Outcomes and limitations", "Independent corroboration"]
    count = {"quick": 1, "standard": 2, "deep": 3}[depth]
    return Plan(tasks=[
        Task(question=f"{angle} for {objective}", query=f"{objective[:320]} {suffix}".strip())
        for angle, suffix in zip(angles[:count], ["", "outcomes", "corroboration"])
    ])
