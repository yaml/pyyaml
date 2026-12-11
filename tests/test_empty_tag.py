import pytest

import yaml


@pytest.mark.parametrize("Loader", [yaml.SafeLoader, yaml.FullLoader])
@pytest.mark.parametrize(
    "source, expected",
    [
        (b"!\n", ""),
        (b"a: !\n", {"a": ""}),
        (b"- !\n", [""]),
    ],
)
def test_explicit_bang_tag_empty_scalar(Loader, source, expected):
    assert yaml.load(source, Loader=Loader) == expected


def test_base_loader_explicit_bang_tag_empty_scalar():
    assert yaml.load(b"!\n", Loader=yaml.BaseLoader) == ""


@pytest.mark.parametrize("Loader", [yaml.SafeLoader, yaml.FullLoader])
@pytest.mark.parametrize(
    "source, expected",
    [
        (b"! &a\n", ""),
        (b"&a !\n", ""),
        (b"a: &x !\nb: *x\n", {"a": "", "b": ""}),
    ],
)
def test_explicit_bang_tag_empty_scalar_with_anchor(Loader, source, expected):
    assert yaml.load(source, Loader=Loader) == expected

