import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


@pytest.mark.parametrize("line_break", ["\x85", "\u2028", "\u2029"])
@pytest.mark.parametrize("text", ["a{}b", "{}ab", "ab{}"])
def test_safe_dump_preserves_non_ascii_line_breaks(line_break, text):
    value = text.format(line_break)

    dumped = yaml.safe_dump(value, allow_unicode=True)

    assert yaml.safe_load(dumped) == value


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)
