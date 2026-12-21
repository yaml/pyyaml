import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


def test_non_specific_tag_empty_scalar_is_empty_string() -> None:
    """A plain empty scalar with the non-specific ! tag loads as '' like the C loader (#1032)."""
    for loader in (yaml.SafeLoader, yaml.FullLoader, yaml.BaseLoader):
        assert yaml.load(b"!\n", Loader=loader) == ''
    assert yaml.compose(b"!\n", Loader=yaml.SafeLoader).tag == 'tag:yaml.org,2002:str'
