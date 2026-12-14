import sys

import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


def test_python_name_with_none_module_entry(monkeypatch) -> None:
    """ Validate python/name error when the sys.modules entry is None . """
    monkeypatch.setitem(sys.modules, 'blocked_module', None)

    with pytest.raises(ConstructorError, match="cannot find 'x' in the module 'blocked_module'"):
        yaml.load('!!python/name:blocked_module.x ""', Loader=yaml.FullLoader)
