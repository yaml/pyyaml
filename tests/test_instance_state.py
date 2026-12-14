import pytest

from yaml.constructor import ConstructorError, FullConstructor


class _Plain:
    pass


def test_blacklisted_slot_state_key_leaves_instance_unchanged() -> None:
    """ A rejected slot-state key must not leave partial dict state behind. """
    instance = _Plain()

    with pytest.raises(ConstructorError, match="blacklisted key '__init__'"):
        FullConstructor().set_python_instance_state(instance, ({'a': 1}, {'__init__': 2}))

    assert instance.__dict__ == {}
