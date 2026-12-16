import pytest

from relay.core.graph import GraphError, topological_levels


def test_levels_follow_dependencies() -> None:
    deps = {"a": [], "b": ["a"], "c": ["a"], "d": ["b", "c"], "e": []}

    assert topological_levels(deps) == [["a", "e"], ["b", "c"], ["d"]]


def test_cycle_is_rejected() -> None:
    with pytest.raises(GraphError, match="cycle"):
        topological_levels({"a": ["c"], "b": ["a"], "c": ["b"]})


def test_unknown_dependency_is_rejected() -> None:
    with pytest.raises(GraphError, match="unknown step 'ghost'"):
        topological_levels({"a": ["ghost"]})


def test_self_dependency_is_rejected() -> None:
    with pytest.raises(GraphError, match="depends on itself"):
        topological_levels({"a": ["a"]})
