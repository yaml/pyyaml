import math

import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


def test_reduce_string_global_round_trips() -> None:
    """Objects whose reduce protocol returns a global name dump as !!python/name (#827)."""
    dumped = yaml.dump(NotImplemented)
    assert dumped == "!!python/name:builtins.NotImplemented ''\n"
    assert yaml.load(dumped, Loader=yaml.FullLoader) is NotImplemented

    dumped = yaml.dump(Ellipsis)
    assert dumped == "!!python/name:builtins.Ellipsis ''\n"
    assert yaml.load(dumped, Loader=yaml.FullLoader) is Ellipsis


def test_reduce_string_qualified_global() -> None:
    class GlobalRef:
        def __reduce_ex__(self, protocol):
            return "math.pi"

    dumped = yaml.dump(GlobalRef())
    assert dumped == "!!python/name:math.pi ''\n"
    assert yaml.load(dumped, Loader=yaml.FullLoader) == math.pi
