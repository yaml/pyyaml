import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)


@pytest.mark.parametrize("encoding", ["utf-16", "UTF_16", "utf-8-sig", "utf-16-le", "utf-16-be"])
def test_dump_single_byte_order_mark(encoding):
    documents = [{"name": "caf\xe9"}, {"count": 2}]
    stream = yaml.safe_dump_all(documents, encoding=encoding, allow_unicode=True)
    assert list(yaml.safe_load_all(stream)) == documents
