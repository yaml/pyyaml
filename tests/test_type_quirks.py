import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


def test_malformed_numeric_scalars_raise_constructor_error() -> None:
    """Invalid numeric scalars raise ConstructorError instead of ValueError (#898)."""
    from yaml.constructor import ConstructorError

    for text in ('0x_\n', '!!float +_\n', '!!float 1::3\n'):
        with pytest.raises(ConstructorError):
            yaml.safe_load(text)
    assert yaml.safe_load('0x10\n') == 16
    assert yaml.safe_load('1:30\n') == 90
    assert yaml.safe_load('!!float 1.5\n') == 1.5
