import sys

import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)


@pytest.mark.parametrize(
    "doc",
    [
        "num: " + "1" * (sys.get_int_max_str_digits() + 1),
        "d: 1979-05-27T07:32:60Z",
        "d: 1979-13-27",
        "d: 1979-05-00",
        "d: 0000-01-01",
        "d: 1979-05-27T07:32:00+99:00",
        "!!int ''",
        "!!int '+'",
        "!!float ''",
        "!!float '+'",
        "!!bool 'yes please'",
        "!!timestamp ''",
    ],
)
def test_safe_load_invalid_scalars_raise_constructor_error(doc):
    with pytest.raises(yaml.constructor.ConstructorError):
        yaml.load(doc, Loader=yaml.SafeLoader)


def test_safe_load_out_of_range_unicode_escape_raises_scanner_error():
    with pytest.raises(yaml.scanner.ScannerError):
        yaml.load('"\\UFFFFFFFF"', Loader=yaml.SafeLoader)
