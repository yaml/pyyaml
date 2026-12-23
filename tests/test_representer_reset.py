import io

import pytest
import yaml


def test_representer_resets_state_on_exception() -> None:
    dumper = yaml.Dumper(stream=io.StringIO())
    with pytest.raises(yaml.serializer.SerializerError):
        dumper.represent(object())
    assert dumper.represented_objects == {}
    assert dumper.object_keeper == []
    assert dumper.alias_key is None
