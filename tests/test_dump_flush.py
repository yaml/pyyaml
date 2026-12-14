import pytest
import yaml


@pytest.mark.parametrize('dumper_name', ['SafeDumper', 'CSafeDumper'])
def test_dump_all_flushes_stream(tmp_path, dumper_name):
    dumper = getattr(yaml, dumper_name, None)
    if dumper is None:
        pytest.skip('LibYAML extension is not available')

    path = tmp_path / 'output.yaml'

    def documents():
        yield {'item': 1}
        assert path.read_text() == 'item: 1\n'
        yield {'item': 2}

    with path.open('w') as stream:
        yaml.dump_all(documents(), stream=stream, Dumper=dumper)
        assert path.read_text() == 'item: 1\n---\nitem: 2\n'


@pytest.mark.parametrize('dumper_name', ['SafeDumper', 'CSafeDumper'])
def test_emit_flushes_stream(tmp_path, dumper_name):
    dumper = getattr(yaml, dumper_name, None)
    if dumper is None:
        pytest.skip('LibYAML extension is not available')

    path = tmp_path / 'output.yaml'

    def events():
        expected = iter(('item: 1\n', 'item: 1\n---\nitem: 2\n'))
        for event in yaml.parse('item: 1\n---\nitem: 2\n'):
            yield event
            if isinstance(event, yaml.DocumentEndEvent):
                assert path.read_text() == next(expected)

    with path.open('w') as stream:
        yaml.emit(events(), stream=stream, Dumper=dumper)
        assert path.read_text() == 'item: 1\n---\nitem: 2\n'


@pytest.mark.parametrize('dumper_name', ['SafeDumper', 'CSafeDumper'])
def test_dump_stream_without_flush(dumper_name):
    dumper = getattr(yaml, dumper_name, None)
    if dumper is None:
        pytest.skip('LibYAML extension is not available')

    class WriteOnly:
        def __init__(self):
            self.chunks = []

        def write(self, chunk):
            self.chunks.append(chunk)

    stream = WriteOnly()
    yaml.dump({'item': 1}, stream=stream, Dumper=dumper)
    assert ''.join(stream.chunks) == 'item: 1\n'
