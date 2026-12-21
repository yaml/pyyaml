import datetime

import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


def test_invalid_timestamp_and_complex_raise_constructor_error() -> None:
    """Invalid timestamp/complex scalars raise ConstructorError (#899)."""
    from yaml.constructor import ConstructorError

    with pytest.raises(ConstructorError):
        yaml.safe_load("!!timestamp 'invalid'")
    with pytest.raises(ConstructorError):
        yaml.safe_load("!!timestamp '2020-13-40'")
    with pytest.raises(ConstructorError):
        yaml.load("!!python/complex 'invalid'", Loader=yaml.FullLoader)
    assert yaml.safe_load("!!timestamp '2020-01-02'") == datetime.date(2020, 1, 2)
    assert yaml.load("!!python/complex '1+2j'", Loader=yaml.FullLoader) == 1 + 2j
