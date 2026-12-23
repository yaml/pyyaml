import pytest
import yaml


def test_constructor_resets_state_on_exception() -> None:
    loader = yaml.SafeLoader("a: 1\nb: !bad tag\n")
    with pytest.raises(yaml.constructor.ConstructorError):
        loader.get_single_data()
    assert loader.constructed_objects == {}
    assert loader.recursive_objects == {}
    assert loader.state_generators == []
    assert loader.deep_construct is False
