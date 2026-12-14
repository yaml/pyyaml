import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


@pytest.mark.parametrize('value', ['0b_', '0x_', '+0x_', '-0b__'])
def test_binary_and_hex_prefix_without_digits_is_str(value: str) -> None:
    """ A 0b/0x prefix followed only by underscores is not an int. """
    assert yaml.safe_load(value) == value
    assert yaml.safe_load(yaml.safe_dump(value)) == value


@pytest.mark.parametrize('value, expected', [
    ('0b_1', 1), ('-0b1_0', -2), ('0x_f', 15), ('+0x1_F', 31),
])
def test_binary_and_hex_with_underscores_is_int(value: str, expected: int) -> None:
    assert yaml.safe_load(value) == expected
