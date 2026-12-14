import pytest

import yaml


BANG_EMPTY_CASES = [
    ("!\n", ""),
    ("--- !\n", ""),
    ("key: !\n", {"key": ""}),
    ("- !\n", [""]),
    ("! &a\n", ""),
    ("key: !\nfoo: bar\n", {"key": "", "foo": "bar"}),
]

UNCHANGED_CASES = [
    ('! ""\n', None),
    ("! ''\n", None),
    ("! null\n", None),
    ("! 123\n", 123),
    ("! true\n", True),
    ("\n", None),
    ("key:\n", {"key": None}),
    ("key: !!str\n", {"key": ""}),
]


@pytest.mark.parametrize("loader", [yaml.SafeLoader, yaml.FullLoader, yaml.BaseLoader])
@pytest.mark.parametrize("document,expected", BANG_EMPTY_CASES)
def test_bang_tagged_empty_scalar_loads_as_empty_string(loader, document, expected):
    assert yaml.load(document, Loader=loader) == expected


@pytest.mark.parametrize("loader", [yaml.SafeLoader, yaml.FullLoader])
@pytest.mark.parametrize("document,expected", UNCHANGED_CASES)
def test_bang_tagged_scalars_with_values_are_unchanged(loader, document, expected):
    assert yaml.load(document, Loader=loader) == expected


BASE_UNCHANGED_CASES = [
    ('! ""\n', ""),
    ("! ''\n", ""),
    ("! null\n", "null"),
    ("! 123\n", "123"),
    ("! true\n", "true"),
    ("\n", None),
    ("key:\n", {"key": ""}),
    ("key: !!str\n", {"key": ""}),
]


@pytest.mark.parametrize("document,expected", BASE_UNCHANGED_CASES)
def test_bang_tagged_scalars_with_values_are_unchanged_base_loader(document, expected):
    assert yaml.load(document, Loader=yaml.BaseLoader) == expected


def test_bang_tagged_empty_scalar_composes_as_str():
    node = yaml.compose("!\n")
    assert isinstance(node, yaml.ScalarNode)
    assert node.tag == "tag:yaml.org,2002:str"
    assert node.value == ""


def test_bang_tagged_empty_scalar_event_is_not_implicit():
    events = [event for event in yaml.parse("!\n") if isinstance(event, yaml.ScalarEvent)]
    assert len(events) == 1
    assert events[0].tag == "!"
    assert events[0].implicit == (False, False)
    assert events[0].value == ""


@pytest.mark.skipif(not yaml.__with_libyaml__, reason="libyaml not available")
@pytest.mark.parametrize("document,expected", BANG_EMPTY_CASES + UNCHANGED_CASES)
def test_bang_tagged_empty_scalar_matches_c_loader(document, expected):
    assert yaml.load(document, Loader=yaml.CSafeLoader) == expected
    assert yaml.load(document, Loader=yaml.SafeLoader) == expected
