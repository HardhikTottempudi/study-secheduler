from collections import defaultdict, deque
from .models import Topic


class TopicGraph:
    """Directed Acyclic Graph of topic prerequisites. Edge A→B means A must be studied before B."""

    def __init__(self):
        self._edges: dict[str, list[str]] = defaultdict(list)   # name → [dependents]
        self._in_degree: dict[str, int] = defaultdict(int)      # name → number of prereqs
        self._nodes: set[str] = set()

    def add_topic(self, topic: Topic) -> None:
        self._nodes.add(topic.name)
        if topic.name not in self._in_degree:
            self._in_degree[topic.name] = 0
        for prereq in topic.prerequisites:
            self._nodes.add(prereq)
            self._edges[prereq].append(topic.name)
            self._in_degree[topic.name] += 1

    def topological_order(self) -> list[str]:
        """Kahn's algorithm. Returns topic names in a valid study order."""
        in_deg = dict(self._in_degree)
        queue = deque(n for n in self._nodes if in_deg.get(n, 0) == 0)
        order = []

        while queue:
            node = queue.popleft()
            order.append(node)
            for dependent in self._edges.get(node, []):
                in_deg[dependent] -= 1
                if in_deg[dependent] == 0:
                    queue.append(dependent)

        if len(order) != len(self._nodes):
            raise ValueError("Cycle detected in prerequisites — check your topic definitions.")
        return order

    def prerequisites_met(self, topic: Topic, completed_topics: set[str]) -> bool:
        return all(p in completed_topics for p in topic.prerequisites)

    def has_cycle(self) -> bool:
        try:
            self.topological_order()
            return False
        except ValueError:
            return True
