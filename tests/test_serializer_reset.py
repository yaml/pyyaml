import io

import pytest
import yaml


def test_serializer_resets_state_on_exception() -> None:
    def failing_emit(event: object) -> None:
        if isinstance(event, yaml.ScalarEvent):
            raise RuntimeError("emit failed")

    dumper = yaml.Dumper(stream=io.StringIO())
    dumper.emit = failing_emit
    dumper.open()
    node = yaml.ScalarNode(tag="tag:yaml.org,2002:str", value="hello")
    with pytest.raises(RuntimeError, match="emit failed"):
        dumper.serialize(node)
    assert dumper.serialized_nodes == {}
    assert dumper.anchors == {}
    assert dumper.last_anchor_id == 0
