import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)


def test_dump_yaml_object_without_state():
    class TestDumper(yaml.SafeDumper):
        pass

    class Stateless(yaml.YAMLObject):
        yaml_tag = '!stateless'
        yaml_loader = []
        yaml_dumper = TestDumper

    assert yaml.dump({'obj': Stateless()}, Dumper=TestDumper) == "obj: !stateless {}\n"


def test_dump_yaml_object_with_state():
    class TestDumper(yaml.SafeDumper):
        pass

    class Stateful(yaml.YAMLObject):
        yaml_tag = '!stateful'
        yaml_loader = []
        yaml_dumper = TestDumper

        def __getstate__(self):
            return {'value': 0}

    assert yaml.dump({'obj': Stateful()}, Dumper=TestDumper) == "obj: !stateful\n  value: 0\n"
