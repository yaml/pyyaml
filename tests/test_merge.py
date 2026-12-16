from __future__ import annotations

import collections.abc
import pytest
import typing as _t
import yaml


def loader_classes():
    classes = [yaml.SafeLoader]
    if hasattr(yaml, "CSafeLoader"):
        classes.append(yaml.CSafeLoader)
    return classes


def flatten_mapping_keys(source, name, Loader):
    loader = Loader(source)
    try:
        root = loader.get_single_node()
        for key_node, value_node in root.value:
            if key_node.value == name:
                loader.flatten_mapping(value_node)
                return [key_node.value for key_node, value_node in value_node.value]
        raise AssertionError("mapping %r was not found" % name)
    finally:
        loader.dispose()


def merge_fanout_source(levels, width):
    lines = [
        "n0: &n0 {%s}" % ", ".join(
            "k%s: %s" % (index, index) for index in range(width)
        )
    ]
    previous = "n0"
    for level in range(1, levels+1):
        prefix = chr(ord("a") + level - 1)
        aliases = []
        for index in range(width):
            name = "%s%s" % (prefix, index)
            lines.append("%s: &%s {<<: *%s}" % (name, name, previous))
            aliases.append("*%s" % name)
        current = "n%s" % level
        lines.append("%s: &%s {<<: [%s]}" % (current, current, ",".join(aliases)))
        previous = current
    lines.append("root: {<<: *%s}" % previous)
    return "\n".join(lines)


@pytest.mark.parametrize("Loader", loader_classes())
def test_flatten_mapping_skips_duplicate_sequence_merge_nodes(Loader):
    keys = flatten_mapping_keys(
        """
base: &base {x: 1, y: 2}
target:
  <<: [*base, *base]
  z: 3
""",
        "target",
        Loader,
    )

    assert keys == ["x", "y", "z"]


@pytest.mark.parametrize("Loader", loader_classes())
def test_flatten_mapping_skips_duplicate_direct_merge_nodes(Loader):
    keys = flatten_mapping_keys(
        """
base: &base {x: 1, y: 2}
target:
  <<: *base
  <<: *base
  z: 3
""",
        "target",
        Loader,
    )

    assert keys == ["x", "y", "z"]


@pytest.mark.parametrize("Loader", loader_classes())
def test_flatten_mapping_skips_nested_duplicate_merge_nodes(Loader):
    keys = flatten_mapping_keys(
        """
a0: &a0 {k0: 0}
a1: &a1
  <<: [*a0, *a0]
  k1: 1
a2: &a2
  <<: [*a1, *a1]
  k2: 2
target:
  <<: [*a2, *a2]
  k3: 3
""",
        "target",
        Loader,
    )

    assert keys == ["k0", "k1", "k2", "k3"]


@pytest.mark.parametrize("Loader", loader_classes())
def test_merge_override_does_not_depend_on_string_interning(Loader):
    doc = "t: &t {x: 0}\na: {b: &s {<<: *t, x: 1}}\nc: {<<: *s}\n"
    assert yaml.load(doc, Loader=Loader)["c"] == {"x": 1}
    assert yaml.load(doc.replace("x", "xx_long_key_name"), Loader=Loader)["c"] == {
        "xx_long_key_name": 1
    }


@pytest.mark.parametrize("Loader", loader_classes())
def test_flatten_mapping_deduplicates_fanout_merge_keys(Loader):
    keys = flatten_mapping_keys(
        merge_fanout_source(levels=4, width=4),
        "root",
        Loader,
    )

    assert keys == ["k0", "k1", "k2", "k3"]


@pytest.mark.parametrize("Loader", loader_classes())
def test_merge_override_does_not_depend_on_string_interning(Loader):
    doc = "t: &t {x: 0}\na: {b: &s {<<: *t, x: 1}}\nc: {<<: *s}\n"
    assert yaml.load(doc, Loader=Loader)["c"] == {"x": 1}
    assert yaml.load(doc.replace("x", "xx_long_key_name"), Loader=Loader)["c"] == {
        "xx_long_key_name": 1
    }
@pytest.mark.parametrize("Loader", loader_classes())
def test_merge_sequence_precedence(Loader):
    doc = """
a: &a
  x: 1
  y: 10
b: &b
  x: 2
  z: 20
c:
  <<: [*a, *b]
"""
    assert yaml.load(doc, Loader=Loader)["c"] == {"x": 1, "y": 10, "z": 20}
def test_merge_key_spec_order():
    """ Validate that sequence-based merges with conflicting keys behave according to spec. """
    assert yaml.safe_load("m: {<<: [{sk: 1}, {sk: 2}]}") == dict(m=dict(sk=1))


def test_merge_key_passthru():
    """ Validate that stacked merged mappings resolve correctly. """
    res = yaml.safe_load("{t: &t {x: 0}, a: {b: &s {<<: *t, x: 1}}, c: {<<: *s}}")
    assert res['c'] == dict(x=1)


def test_duplicate_merge_keys():
    """ Validate that duplicate merge keys match <= 6.0.3 impl (last one wins). """
    res = yaml.safe_load("{<<: {a: nope}, <<: {b: yep} }")
    assert res == dict(b="yep")


def test_tagged_merge_keys():
    """ Validate various forms of merge keys with implicit/explicit/duplicate merge values. """
    res = yaml.safe_load("""\
ref_this: &refthis {from_alias: ok}
merged:
  local: abc
  <<: { from<<: ok }
  !!merge taggedmerge: { from_taggedmerge: ok }
  <<: { alsofrom<<: ok }
  !!merge taggedrefmerge: *refthis
""")
    assert set(res['merged'].keys()) == {'local', 'from_taggedmerge', 'alsofrom<<', 'from_alias'}


@pytest.mark.parametrize("doc,expected", (
    ('t: {<<: [{a: 1}, 5]}', yaml.constructor.ConstructorError),
    ('t: {<<: [[1, 2]]}', yaml.constructor.ConstructorError),
))
def test_flatten_subclass_override(doc: str, expected: _t.Type[Exception]) -> None:
    """ Ensure that a subclass' flatten_mapping override gets called and only receives MappingNodes. """
    class CustomFlattenLoader(yaml.SafeLoader):
        def flatten_mapping(self, node: yaml.MappingNode) -> None:
            """Ensure that merge source node type is validated by the base impl."""
            assert isinstance(node, yaml.MappingNode)
            super().flatten_mapping(node)

    with pytest.raises(expected):
        yaml.load(doc, Loader=CustomFlattenLoader)


@pytest.mark.parametrize("doc,expected", (
    ("&a {x: 1, <<: *a}", {'x': 1}),
    ("&a {x: 1, <<: &b {y: 2, <<: *a}}", {'x': 1, 'y': 2}),
    ("&a {<<: {y: 9, x: 9, <<: [*a]}, x: 1}", {'x': 1, 'y': 9}),
))
def test_cyclic_merge(doc: str, expected: dict):
    """ Ensure that basic cyclic/self-referential merges behave correctly. """
    actual = yaml.load(doc, Loader=yaml.SafeLoader)
    assert actual == expected
    assert list(actual.keys()) == list(expected.keys())


@pytest.mark.parametrize("doc,expected", (
    ("{b: &b {x: 1, y: 2}, t: {<<: *b, z: 3} }", {'x': 1, 'y': 2, 'z': 3}),  # merge keys inserted first, local values after
    ("t: {<<: {1: a}, true: b}", {1: 'b'}),  # logical key collision between merged and local value; merged pair inserted first, local value overwrites (preserving key)
    ("{s: &s {1: a, true: b}, t: {<<: *s}}", {1: 'b'}),  # logical key collision type/value matches between discrete and merged mapping
))
def test_merged_insertion_order_preserved(doc: str, expected: dict):
    """ Validate that <=6.0.3 merge insertion order quirks are preserved (merge keys first, then local). """
    actual = yaml.load(doc, Loader=yaml.SafeLoader)['t']
    assert actual == expected
    assert list(actual.keys()) == list(expected.keys())
    assert list((type(k), type(v)) for k, v in actual.items()) == list((type(k), type(v)) for k, v in expected.items())


def test_merge_nonscalar_keys():
    """ Validate basic merge behavior on non-scalar (but still hashable) keys. """
    doc = "{a1: &a1 {!!python/tuple [a, b]: from a1, !!python/tuple [c, d]: from a1}, m1: {<<: *a1, !!python/tuple [c, d]: from m1}}"
    res = yaml.load(doc, Loader=yaml.FullLoader)
    assert res['m1'] == {('a', 'b'): "from a1", ('c', 'd'): "from m1"}


def test_duplicate_keys_in_merge_nodes():
    """ Ensure that the last value wins for duplicated keys in a merge source (as with a normal mapping). """
    doc = '{ a: &a { dup: first, dup: second }, m1: { <<: *a } }'
    res = yaml.safe_load(doc)
    assert res['m1'] == dict(dup="second")


def test_value_tag_conversion():
    """ Validate flatten_mapping value->str conversion behavior. """
    loader = yaml.SafeLoader('=: foo')
    mappingnode = loader.get_single_node()

    item = mappingnode.value[0]
    assert item[0].value == '='

    assert item[0].tag == 'tag:yaml.org,2002:value'
    loader.flatten_mapping(mappingnode)
    assert item[0].tag == 'tag:yaml.org,2002:str'


@pytest.mark.parametrize("node_type", (yaml.ScalarNode, yaml.SequenceNode, yaml.MappingNode))
def test_node_hash_eq(node_type: type[yaml.Node]) -> None:
    """
    Ensure that node objects do not implement "proper" __hash__ or __eq__.
    Doing so would require changes to merge keys deduplication, which currently leans on default custom object identity-based hashing and equality.
    """
    v1 = node_type("sometag", "somevalue")
    v2 = node_type("sometag", "somevalue")

    assert v1 == v1
    assert v2 == v2
    assert v1 != v2  # default equality must be object identity
    assert hash(v1) != hash(v2)  # default hash must be based on object identity


def test_nonhashable_key_merge():
    """ Validate merge key behavior with a custom mapping that supports non-hashable keys. """
    class EqualityMapping(collections.abc.MutableMapping):
        def __init__(self):
            self._storage: list[tuple[object, object]] = []

        def _get_item(self, key) -> tuple[int, tuple[object, object]] | None:
            return next(((i, (k, v)) for i, (k, v) in enumerate(self._storage) if k == key), None)

        def __setitem__(self, key, value):
            if not (item := self._get_item(key)):
                self._storage.append((key, value))
            else:
                self._storage[item[0]] = (item[1][0], value)  # preserve key instance and insertion order ala dict

        def __delitem__(self, key) -> None:
            if not (item := self._get_item(key)):
                raise KeyError(key)

            del self._storage[item[0]]

        def __getitem__(self, key ) -> object:
            if not (item := self._get_item(key)):
                raise KeyError(key)

            return item[1][1]

        def __len__(self) -> int:
            return len(self._storage)

        def __iter__(self) -> _t.Iterator[object]:
            return (k for k, v in self._storage)

    class EqualityMappingConstructor(yaml.constructor.SafeConstructor):
        def construct_equalitymapping(self, node, deep=False):
            if not isinstance(node, yaml.MappingNode):
                raise yaml.ConstructorError(None, None,
                        "expected a mapping node, but found %s" % node.id,
                        node.start_mark)
            self.flatten_mapping(node)
            mapping = EqualityMapping()
            for key_node, value_node in node.value:
                key = self.construct_object(key_node, deep=deep)
                value = self.construct_object(value_node, deep=deep)
                mapping[key] = value
            return mapping

    class EQMSafeLoader(yaml.SafeLoader, EqualityMappingConstructor): ...
    EQMSafeLoader.add_constructor('!eqmap', EQMSafeLoader.construct_equalitymapping)

    res = yaml.load('{unhashable: &uh !eqmap {[1,2,3]: foo}, merged: !eqmap {<<: *uh, [1,2,3]: overriddenvalue, otherlocal: yay}}', Loader=EQMSafeLoader)

    assert res["merged"][[1,2,3]] == "overriddenvalue"
    assert res["merged"]["otherlocal"] == "yay"
