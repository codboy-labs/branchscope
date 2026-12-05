from __future__ import annotations

from collections import defaultdict, deque

from .models import ImpactedTest, ImpactReport, RepoGraph


def _severity(distance: int) -> str:
    if distance <= 1:
        return "high"
    if distance <= 3:
        return "medium"
    return "low"


def analyze_impact(graph: RepoGraph, changed_files: list[str] | tuple[str, ...]) -> ImpactReport:
    normalized_files = tuple(sorted({item.replace("\\", "/").removeprefix("./") for item in changed_files}))
    path_to_module = graph.path_to_module
    changed_modules: set[str] = set()
    unmatched_files: set[str] = set()

    for path in normalized_files:
        module = path_to_module.get(path)
        if module is None and path.endswith(".py"):
            module = graph.module_name_for_path(path)
        if module:
            changed_modules.add(module)
        else:
            unmatched_files.add(path)

    reverse = graph.reverse_dependencies
    distance_by_module: dict[str, dict[str, int]] = defaultdict(dict)
    chain_by_module: dict[str, dict[str, tuple[str, ...]]] = defaultdict(dict)
    for changed in sorted(changed_modules):
        if changed not in graph.nodes:
            continue
        queue = deque([(changed, 0, (changed,))])
        visited = {changed}
        while queue:
            current, distance, chain = queue.popleft()
            for dependent in sorted(reverse.get(current, ())):
                next_distance = distance + 1
                previous = distance_by_module[dependent].get(changed)
                if previous is None or next_distance < previous:
                    distance_by_module[dependent][changed] = next_distance
                    chain_by_module[dependent][changed] = chain + (dependent,)
                if dependent not in visited:
                    visited.add(dependent)
                    queue.append((dependent, next_distance, chain + (dependent,)))

    affected_modules = tuple(sorted(distance_by_module))
    tests: list[ImpactedTest] = []
    for name, node in graph.nodes.items():
        affected_by = dict(distance_by_module.get(name, {}))
        if name in changed_modules and node.is_test:
            affected_by[name] = 0
            chain_by_module[name][name] = (name,)
        if not node.is_test or not affected_by:
            continue
        distance = min(affected_by.values())
        nearest_changes = (changed for changed, value in affected_by.items() if value == distance)
        dependency_chain = min(
            (chain_by_module[name][changed] for changed in nearest_changes),
            key=lambda chain: (len(chain), chain),
        )
        tests.append(
            ImpactedTest(
                module=name,
                path=node.path,
                distance=distance,
                severity=_severity(distance),
                affected_by=tuple(sorted(key for key, value in affected_by.items() if value == distance)),
                dependency_chain=dependency_chain,
            )
        )

    tests.sort(
        key=lambda item: (
            {"high": 0, "medium": 1, "low": 2}[item.severity],
            item.distance,
            item.path,
        )
    )
    return ImpactReport(
        changed_files=normalized_files,
        changed_modules=tuple(sorted(changed_modules)),
        unmatched_files=tuple(sorted(unmatched_files)),
        affected_modules=affected_modules,
        tests=tuple(tests),
        diagnostics=tuple(graph.diagnostics),
    )

