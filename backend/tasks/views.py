from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils.dateparse import parse_date
from django.db import transaction

from .models import Task
from .serializers import TaskSerializer
from .scoring import score_tasks, STRATEGIES

# ---------------------------------------------------------
# Utility: Detect circular dependencies using DFS
# ---------------------------------------------------------
def detect_cycles(tasks):
    graph = {t["id"]: t.get("dependencies", []) for t in tasks}
    visited = set()
    stack = set()

    def dfs(node):
        if node in stack:
            return True  # cycle
        if node in visited:
            return False

        visited.add(node)
        stack.add(node)

        for neighbor in graph.get(node, []):
            if neighbor not in graph:
                continue
            if dfs(neighbor):
                return True

        stack.remove(node)
        return False

    for node in graph:
        if dfs(node):
            return True

    return False


# ---------------------------------------------------------
# POST /api/tasks/analyze/
# ---------------------------------------------------------
class AnalyzeTasks(APIView):

    def post(self, request):
        data = request.data

        if not isinstance(data, list):
            return Response(
                {"error": "Expected a list of tasks."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Optional strategy
        strategy = request.query_params.get("strategy", "SmartBalance")
        if strategy not in STRATEGIES:
            return Response(
                {"error": f"Invalid strategy. Valid: {list(STRATEGIES.keys())}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cleaned_tasks = []

        # Validate & clean input
        for t in data:
            if "title" not in t or "estimated_hours" not in t or "importance" not in t:
                return Response(
                    {"error": "Missing required fields in one or more tasks."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Parse due_date string → date
            due_date_raw = t.get("due_date")
            due_date = parse_date(due_date_raw) if due_date_raw else None

            if due_date_raw and due_date is None:
                return Response(
                    {"error": f"Invalid date format for task '{t.get('title')}'"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            cleaned_tasks.append({
                "id": str(t.get("id") or t.get("title").replace(" ", "_")),
                "title": t["title"],
                "due_date": due_date,
                "estimated_hours": float(t["estimated_hours"]),
                "importance": int(t["importance"]),
                "dependencies": [str(x) for x in t.get("dependencies", [])],
            })

        # Detect circular dependencies
        if detect_cycles(cleaned_tasks):
            return Response(
                {"error": "Circular dependency detected in task graph."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Save tasks to DB (upsert)
        with transaction.atomic():
            for t in cleaned_tasks:
                Task.objects.update_or_create(
                    id=t["id"],
                    defaults={
                        "title": t["title"],
                        "due_date": t["due_date"],
                        "estimated_hours": t["estimated_hours"],
                        "importance": t["importance"],
                        "dependencies": t["dependencies"],
                    },
                )

        # Score tasks
        scored = score_tasks(cleaned_tasks, strategy)

        return Response(scored, status=200)


# ---------------------------------------------------------
# GET /api/tasks/suggest/
# ---------------------------------------------------------
# GET /api/tasks/suggest/
class SuggestTasks(APIView):

    def get(self, request):
        strategy = request.query_params.get("strategy", "SmartBalance")
        if strategy not in STRATEGIES:
            return Response(
                {"error": f"Invalid strategy. Valid: {list(STRATEGIES.keys())}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = Task.objects.all()
        if not queryset.exists():
            return Response([], status=200)

        serializer = TaskSerializer(queryset, many=True)
        raw_tasks = serializer.data

        # Convert date strings back to Python date objects
        cleaned = []
        for t in raw_tasks:
            cleaned.append({
                "id": t["id"],
                "title": t["title"],
                "due_date": parse_date(t["due_date"]) if t["due_date"] else None,
                "estimated_hours": t["estimated_hours"],
                "importance": t["importance"],
                "dependencies": t.get("dependencies", []),
            })

        scored = score_tasks(cleaned, strategy)

        return Response(scored, status=200)  # <--- return all tasks

