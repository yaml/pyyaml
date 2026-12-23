import io

import pytest
from yaml.reader import ReaderError

import yaml


def test_reader_error_formats_invalid_utf8_byte_message():
    with pytest.raises(ReaderError) as exc_info:
        yaml.safe_load(b"\xff")

    exc = exc_info.value
    assert exc.character == b"\xff"
    assert exc.encoding == "utf-8"
    assert "'utf-8' codec can't decode byte #xff:" in str(exc)


def test_reader_error_formats_invalid_utf8_stream_byte_message():
    with pytest.raises(ReaderError) as exc_info:
        yaml.safe_load(io.BytesIO(b"key: \xff"))

    exc = exc_info.value
    assert exc.character == b"\xff"
    assert exc.position == 5
    assert "'utf-8' codec can't decode byte #xff:" in str(exc)
