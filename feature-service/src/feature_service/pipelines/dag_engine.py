"""轻量 DAG 调度引擎。"""

from collections import defaultdict, deque
from typing import Any

import pandas as pd

from feature_service.pipelines.operators import OPERATOR_REGISTRY, apply_operator
from platform_common.exceptions import ValidationError


class DagEngine:
    """基于拓扑排序的 DAG 执行引擎。"""

    def __init__(self, dag_definition: dict[str, Any]) -> None:
        self.nodes = {n["id"]: n for n in dag_definition.get("nodes", [])}
        self.edges = dag_definition.get("edges", [])
        self._validate()

    def _validate(self) -> None:
        if not self.nodes:
            raise ValidationError("DAG 至少需要一个节点")
        for node in self.nodes.values():
            if node["type"] not in OPERATOR_REGISTRY:
                raise ValidationError(f"不支持的算子: {node['type']}")

    def topological_sort(self) -> list[str]:
        """拓扑排序，返回节点执行顺序。"""
        in_degree: dict[str, int] = defaultdict(int)
        graph: dict[str, list[str]] = defaultdict(list)

        for node_id in self.nodes:
            in_degree[node_id] = 0

        for edge in self.edges:
            from_node = edge.get("from") or edge.get("from_node")
            to_node = edge.get("to") or edge.get("to_node")
            if from_node not in self.nodes or to_node not in self.nodes:
                raise ValidationError(f"边引用了不存在的节点: {from_node} -> {to_node}")
            graph[from_node].append(to_node)
            in_degree[to_node] += 1

        queue = deque([n for n, d in in_degree.items() if d == 0])
        order: list[str] = []

        while queue:
            node = queue.popleft()
            order.append(node)
            for neighbor in graph[node]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(order) != len(self.nodes):
            raise ValidationError("DAG 存在环路，无法执行")

        return order

    def execute(
        self,
        df: pd.DataFrame,
        target_column: str | None = None,
    ) -> pd.DataFrame:
        """按拓扑顺序执行 DAG。"""
        order = self.topological_sort()
        result = df.copy()
        for node_id in order:
            node = self.nodes[node_id]
            result = apply_operator(
                result,
                node["type"],
                node.get("params", {}),
                target_column=target_column,
            )
        return result
