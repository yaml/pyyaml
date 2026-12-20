import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


@pytest.mark.parametrize("document", [
    '!!bool "maybe"',
    '!!int "abc"',
    '!!int ""',
    '!!float "abc"',
    '!!float ""',
])
def test_invalid_tagged_scalar_raises_constructor_error(document: str) -> None:
    """ An explicit tag whose value does not match it is a YAML error, not a
    raw KeyError/ValueError/IndexError from the constructor. """
    with pytest.raises(ConstructorError):
        yaml.safe_load(document)
