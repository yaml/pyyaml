from __future__ import annotations

import pytest
import yaml

from yaml.constructor import ConstructorError


def loader_classes():
    classes = [yaml.SafeLoader, yaml.FullLoader, yaml.UnsafeLoader, yaml.Loader]
    for name in ("CSafeLoader", "CFullLoader", "CUnsafeLoader", "CLoader"):
        if hasattr(yaml, name):
            classes.append(getattr(yaml, name))
    return classes


CYCLIC_DOCUMENTS = [
    pytest.param("- &loop\n  - *loop\n", id="sequence-self-cycle"),
    pytest.param("!!omap &loop\n- key: *loop\n", id="omap-self-cycle"),
    pytest.param("&loop\nkey: *loop\n", id="mapping-self-cycle"),
    pytest.param("!!pairs &loop\n- key: *loop\n", id="pairs-self-cycle"),
    pytest.param("&a\nb: &b\n  c: &c\n    a: *a\n", id="indirect-cycle"),
    pytest.param("&loop\n*loop: value\n", id="mapping-key-cycle"),
    pytest.param("!!omap &loop\n- &entry\n  key: *entry\n", id="omap-entry-cycle"),
    pytest.param("&a {x: 1, <<: *a}\n", id="merge-self-cycle"),
    pytest.param("a: &c\n  - *c\nb: *c\n", id="shared-alias-cycle"),
]


@pytest.mark.parametrize("Loader", loader_classes())
@pytest.mark.parametrize("doc", CYCLIC_DOCUMENTS)
def test_disallow_alias_cycles_via_load_kwarg(Loader, doc):
    with pytest.raises(ConstructorError, match="alias cycle"):
        yaml.load(doc, Loader=Loader, allow_cycles=False)


@pytest.mark.parametrize("doc", CYCLIC_DOCUMENTS)
def test_disallow_alias_cycles_via_safe_load(doc):
    with pytest.raises(ConstructorError, match="alias cycle"):
        yaml.safe_load(doc, allow_cycles=False)


def test_disallow_alias_cycles_convenience_helpers():
    poc = "- &loop\n  - *loop\n"
    for fn in (yaml.safe_load, yaml.full_load, yaml.unsafe_load):
        with pytest.raises(ConstructorError, match="alias cycle"):
            fn(poc, allow_cycles=False)


def test_disallow_alias_cycles_load_all():
    stream = "---\n- 1\n- 2\n---\n- &loop\n  - *loop\n"
    gen = yaml.safe_load_all(stream, allow_cycles=False)
    assert next(gen) == [1, 2]
    with pytest.raises(ConstructorError, match="alias cycle"):
        next(gen)


def test_default_behavior_preserves_backwards_compatibility():
    seq = yaml.safe_load("- &loop\n  - *loop\n")
    assert seq[0][0] is seq[0]

    omap = yaml.safe_load("!!omap &loop\n- key: *loop\n")
    assert omap[0][0] == "key"
    assert omap[0][1] is omap

    mapping = yaml.safe_load("&loop\nkey: *loop\n")
    assert mapping["key"] is mapping

    pairs = yaml.safe_load("!!pairs &loop\n- key: *loop\n")
    assert pairs[0][0] == "key"
    assert pairs[0][1] is pairs


@pytest.mark.parametrize(
    "doc,expected",
    [
        pytest.param("", None, id="empty-doc"),
        pytest.param("42\n", 42, id="scalar-doc"),
        pytest.param("a: &s hello\nb: *s\n", {"a": "hello", "b": "hello"}, id="shared-scalar"),
        pytest.param("a: &s [1, 2]\nb: *s\n", {"a": [1, 2], "b": [1, 2]}, id="shared-sequence"),
        pytest.param(
            "first: &a {x: 1}\nsecond:\n  nested:\n    deeper: *a\n",
            {"first": {"x": 1}, "second": {"nested": {"deeper": {"x": 1}}}},
            id="shared-mapping-cross-branch",
        ),
        pytest.param(
            "a: &o !!omap\n  - k1: 1\n  - k2: 2\nb: *o\n",
            {"a": [("k1", 1), ("k2", 2)], "b": [("k1", 1), ("k2", 2)]},
            id="shared-omap",
        ),
        pytest.param(
            "base: &b {x: 1, y: 2}\ntarget:\n  <<: [*b, *b]\n  z: 3\n",
            {"base": {"x": 1, "y": 2}, "target": {"x": 1, "y": 2, "z": 3}},
            id="shared-merge-dag",
        ),
    ],
)
def test_acyclic_aliases_allowed_when_cycles_disallowed(doc, expected):
    assert yaml.safe_load(doc, allow_cycles=False) == expected


def test_shared_dag_linear_time_no_false_positive():
    # 25-level binary DAG (2^25 expanded paths, but only 26 unique nodes)
    lines = ["n0: &n0 [1, 2]"]
    for i in range(1, 26):
        lines.append(f"n{i}: &n{i} [*n{i - 1}, *n{i - 1}]")
    doc = "\n".join(lines) + "\n"
    result = yaml.safe_load(doc, allow_cycles=False)
    assert result["n25"][0] is result["n24"]
    assert result["n25"][1] is result["n24"]


def test_loader_subclass_allow_cycles_attribute():
    class AcyclicSafeLoader(yaml.SafeLoader):
        allow_cycles = False

    poc = "- &loop\n  - *loop\n"
    with pytest.raises(ConstructorError, match="alias cycle"):
        yaml.load(poc, Loader=AcyclicSafeLoader)

    # Explicit per-call override takes precedence over subclass default
    res = yaml.load(poc, Loader=AcyclicSafeLoader, allow_cycles=True)
    assert res[0][0] is res[0]


def test_custom_single_arg_loader_subclass_compatibility():
    class CustomLoader(yaml.SafeLoader):
        def __init__(self, stream):
            super().__init__(stream)

    assert yaml.load("a: &x [1]\nb: *x\n", Loader=CustomLoader, allow_cycles=False) == {
        "a": [1],
        "b": [1],
    }
    with pytest.raises(ConstructorError, match="alias cycle"):
        yaml.load("- &loop\n  - *loop\n", Loader=CustomLoader, allow_cycles=False)


def test_cycle_check_is_iterative_for_deep_graphs():
    # Build a 2000-node deep acyclic chain (exceeds Python default recursion limit)
    depth = 2000
    leaf = yaml.SequenceNode("tag:yaml.org,2002:seq", [])
    current = leaf
    for _ in range(depth):
        current = yaml.SequenceNode("tag:yaml.org,2002:seq", [current])

    loader = yaml.SafeLoader("")
    try:
        loader._check_cycles(current)  # must not raise RecursionError

        # Close the cycle at the bottom of the 2000-node chain
        leaf.value.append(current)
        with pytest.raises(ConstructorError, match="alias cycle"):
            loader._check_cycles(current)
    finally:
        loader.dispose()
