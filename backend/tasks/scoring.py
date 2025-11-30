from datetime import date
from collections import defaultdict
from typing import List, Dict, Any


# Weight presets for different strategies

STRATEGIES = {
    "SmartBalance": {"urgency": 0.35, "importance": 0.35, "effort": 0.20, "dependency": 0.10},
    "FastestWins": {"urgency": 0.20, "importance": 0.20, "effort": 0.50, "dependency": 0.10},
    "HighImpact": {"urgency": 0.20, "importance": 0.60, "effort": 0.10, "dependency": 0.10},
    "DeadlineDriven": {"urgency": 0.60, "importance": 0.20, "effort": 0.10, "dependency": 0.10},
}


# Individual scoring functions

def urgency_score(due_date: date | None) -> float:
    """Convert due date to urgency score between 0 and 1."""
    if not due_date:
        return 0.3  # moderate urgency if no date provided

    days_left = (due_date - date.today()).days
    if days_left < 0:
        return 1.0  # overdue → max urgency

    max_days = 30
    return max(0, min((max_days - days_left) / max_days, 1))


def importance_score(importance: int) -> float:
    """Convert 1-10 importance to 0-1 scale."""
    return importance / 10.0


def effort_score(hours: float) -> float:
    """Lower effort yields higher score. Cap at 16 hours."""
    cap = 16
    return 1 - (min(hours, cap) / cap)


def dependency_impact(tasks: List[Dict[str, Any]]) -> Dict[str, float]:
    """Compute normalized dependency score for each task."""
    graph = defaultdict(list)
    for task in tasks:
        for dep in task.get("dependencies", []):
            graph[dep].append(task["id"])

    dependents_count = {task["id"]: len(graph[task["id"]]) for task in tasks}
    max_dep = max(dependents_count.values(), default=1)

    return {tid: (count / max_dep if max_dep > 0 else 0)
            for tid, count in dependents_count.items()}



# Main scoring function

def score_tasks(tasks: List[Dict[str, Any]], strategy: str = "SmartBalance") -> List[Dict[str, Any]]:
    """
    Score and sort tasks based on chosen strategy.

    Each task dict is updated with:
    - 'score': final priority score (0-100)
    - 'components': dict of individual component scores
    """
    weights = STRATEGIES.get(strategy, STRATEGIES["SmartBalance"])
    dep_scores = dependency_impact(tasks)
    results = []

    for task in tasks:
        u = urgency_score(task.get("due_date"))
        i = importance_score(task.get("importance"))
        e = effort_score(task.get("estimated_hours"))
        d = dep_scores.get(task["id"], 0)

        final_score = (
            u * weights["urgency"] +
            i * weights["importance"] +
            e * weights["effort"] +
            d * weights["dependency"]
        )

        results.append({
            **task,
            "score": round(final_score * 100, 2),
            "components": {
                "urgency": round(u, 3),
                "importance": round(i, 3),
                "effort": round(e, 3),
                "dependency": round(d, 3),
            }
        })

    # Sort tasks by score descending
    return sorted(results, key=lambda t: t["score"], reverse=True)
