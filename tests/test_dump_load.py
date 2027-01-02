import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)


@pytest.mark.parametrize('value, expected', [
    ('src/my_lib-1.2/test.py', 'src/my_lib-1.2/test.py'),
    ('true', "'true'"),
    ('---config', "'---config'"),
    ('...config', "'...config'"),
    ('config,prod', "'config,prod'"),
    ('config\n', "'config\n\n    '"),
])
def test_flow_scalar_style(value, expected):
    assert yaml.safe_dump([value], default_flow_style=True) == '[%s]\n' % expected
