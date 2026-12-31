from io import BytesIO

import pytest
import yaml


class ShortReads(BytesIO):
    def read(self, size=-1):
        return super().read(min(size, 1) if size >= 0 else 1)


@pytest.mark.parametrize('style, separator', [('|', '\n'), ('>', ' ')])
def test_block_scalar_across_reads(style, separator):
    # Split CRLF and multibyte characters across reads. End mid-line.
    text = f'key: {style}-\r\n  abc\r\n  xyz\u2028  佐\x85  ok\ufeff!'
    stream = ShortReads(text.encode('utf-8'))
    tokens = yaml.scan(stream, Loader=yaml.SafeLoader)
    value = next(t for t in tokens if isinstance(t, yaml.ScalarToken) and t.style)
    assert value.value == f'abc{separator}xyz\u2028佐{separator}ok\ufeff!'
    mark = value.end_mark
    assert (mark.index, mark.line, mark.column) == (len(text), 4, 5)


def test_block_scalar_preserves_custom_reader():
    class CountingLoader(yaml.SafeLoader):
        offset = 0

        def forward(self, length=1):
            self.offset += len(self.prefix(length).encode('utf-8'))
            super().forward(length)

    text = 'key: |\n  già\n  東京\n'
    loader = CountingLoader(text)
    try:
        assert loader.get_single_data() == {'key': 'già\n東京\n'}
        assert loader.offset == len(text.encode('utf-8'))
    finally:
        loader.dispose()
