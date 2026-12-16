"""Dependency-graph helpers. Pure functions, no I/O."""

from collections.abc import Collection, Mapping


class GraphError(ValueError):
    """The dependency graph is not a valid DAG."""


def topological_levels(deps: Mapping[str, Collection[str]]) -> list[list[str]]:
    """Group nodes into levels so that each node's dependencies are in earlier levels.

    Nodes in one level have no path between them, so they can run concurrently. The order
    in a level follows the insertion order of `deps`, which keeps plans deterministic.
    """
    for node, node_deps in deps.items():
        for dep in node_deps:
            if dep == node:
                raise GraphError(f"step {node!r} depends on itself")
            if dep not in deps:
                raise GraphError(f"step {node!r} depends on unknown step {dep!r}")

    remaining = {node: set(node_deps) for node, node_deps in deps.items()}
    levels: list[list[str]] = []
    while remaining:
        ready = [node for node, node_deps in remaining.items() if not node_deps]
        if not ready:
            raise GraphError(f"dependency cycle among steps {sorted(remaining)}")
        levels.append(ready)
        for node in ready:
            del remaining[node]
        for node_deps in remaining.values():
            node_deps.difference_update(ready)
    return levels
