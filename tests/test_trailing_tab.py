import pytest

import yaml


@pytest.mark.parametrize(
    "source, expected",
    [
        ('"bar"\t', "bar"),
        ("'bar'\t", "bar"),
        ("bar\t", "bar"),
        ("a: 1\t\n", {"a": 1}),
        ("[1,\t2]", [1, 2]),
    ],
)
def test_tab_is_accepted_as_separator_after_token(source, expected):
    assert yaml.load(source, Loader=yaml.SafeLoader) == expected


@pytest.mark.parametrize(
    "source", ["\ta: 1", "a:\n\tb: 1", "  \ta: 1", "a:\n  \tb: 1"]
)
def test_tab_indentation_at_line_start_is_still_rejected(source):
    with pytest.raises(yaml.scanner.ScannerError):
        yaml.load(source, Loader=yaml.SafeLoader)
