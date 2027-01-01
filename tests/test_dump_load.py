import datetime

import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_dump_datetime_uses_canonical_iso8601_separator():
    value = datetime.datetime(2001, 12, 15, 2, 59, 43)
    assert yaml.dump(value) == "2001-12-15T02:59:43\n...\n"


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)
