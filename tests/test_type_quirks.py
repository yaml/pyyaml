import pytest
import yaml

from yaml.constructor import ConstructorError, SafeConstructor


def test_sexagesimal_int_place_limit() -> None:
    """ Validate base60 integer place limit behavior . """
    max_safe_b60_places = f'1:{"0:" * (SafeConstructor._max_base60_places - 2)}0'

    assert yaml.safe_load(max_safe_b60_places) == 60**999

    with pytest.raises(ConstructorError, match=f"(?s)sexagesimal int.+exceeded maximum.+{SafeConstructor._max_base60_places}.+places"):
        yaml.safe_load(max_safe_b60_places + ":1")


def test_yaml_object_without_members_round_trips() -> None:
    """An empty YAMLObject dumps as a mapping instead of raising TypeError (#1020)."""
    class EmptyWithout(yaml.YAMLObject):
        yaml_tag = '!Without'
        yaml_loader = yaml.SafeLoader

        def __init__(self):
            pass

    dumped = yaml.dump({'obj': EmptyWithout()})
    assert dumped == "obj: !Without {}\n"
    loaded = yaml.safe_load(dumped)
    assert isinstance(loaded['obj'], EmptyWithout)
