import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


def test_unhashable_tuple_key_raises_constructor_error() -> None:
    """ A tuple that contains a list passes isinstance(key, Hashable) but cannot be a dict key. """
    with pytest.raises(ConstructorError, match="found unhashable key"):
        yaml.load("? !!python/tuple [[1]]\n: x\n", Loader=yaml.FullLoader)
