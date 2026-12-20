import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)


def test_double_quoted_line_wrap_after_escape():
    data = [[['a\n b']]]
    assert yaml.safe_load(yaml.safe_dump(data, indent=4, width=12)) == data
