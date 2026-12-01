import pytest
import yaml


class _ClassMethodBase:
    def __init__(self, value):
        self.value = value

    @classmethod
    def create(cls, value):
        return cls(value)

    def __reduce_ex__(self, protocol):
        return (self.create, (self.value,))

    def __eq__(self, other):
        return type(self) is type(other) and self.value == other.value


class _ClassMethodSub(_ClassMethodBase):
    pass


class _Outer:
    class Inner:
        def __init__(self, value):
            self.value = value

        @staticmethod
        def make(value):
            return _Outer.Inner(value)

        def __eq__(self, other):
            return isinstance(other, _Outer.Inner) and self.value == other.value


class _StaticReduce:
    def __init__(self, value):
        self.value = value

    def __reduce_ex__(self, protocol):
        return (_Outer.Inner.make, (self.value,))


def test_zoneinfo_unpickle_tag_and_resolution():
    zoneinfo = pytest.importorskip("zoneinfo")

    class _ZoneInfoLike:
        def __reduce_ex__(self, protocol):
            return (zoneinfo.ZoneInfo._unpickle, ("Europe/Paris", 1))

    dumped = yaml.dump(_ZoneInfoLike())
    assert dumped == "!!python/object/apply:zoneinfo.ZoneInfo._unpickle\n- Europe/Paris\n- 1\n"
    resolved = yaml.unsafe_load("!!python/name:zoneinfo.ZoneInfo._unpickle ''\n")
    assert resolved == zoneinfo.ZoneInfo._unpickle


def test_zoneinfo_roundtrip():
    zoneinfo = pytest.importorskip("zoneinfo")
    try:
        tz = zoneinfo.ZoneInfo("Europe/Paris")
    except zoneinfo.ZoneInfoNotFoundError:
        pytest.skip("tzdata is not available on this platform")

    dumped = yaml.dump(tz)
    assert "None._unpickle" not in dumped
    assert "!!python/object/apply:zoneinfo.ZoneInfo._unpickle" in dumped
    loaded = yaml.unsafe_load(dumped)
    assert loaded == tz


def test_classmethod_reduce_roundtrip():
    obj = _ClassMethodSub(42)
    dumped = yaml.dump(obj)
    assert "!!python/object/apply:" in dumped
    assert "_ClassMethodSub.create" in dumped
    loaded = yaml.unsafe_load(dumped)
    assert loaded == obj


def test_nested_class_and_staticmethod_roundtrip():
    inner = _Outer.Inner("hello")
    dumped_inner = yaml.dump(inner)
    assert "_Outer.Inner" in dumped_inner
    assert yaml.unsafe_load(dumped_inner) == inner

    dumped_static = yaml.dump(_StaticReduce("world"))
    assert "_Outer.Inner.make" in dumped_static
    assert yaml.unsafe_load(dumped_static) == _Outer.Inner("world")


def test_builtin_classmethod_name_roundtrip():
    dumped = yaml.dump(dict.fromkeys)
    assert dumped == "!!python/name:builtins.dict.fromkeys ''\n"
    assert yaml.unsafe_load(dumped) == dict.fromkeys


def test_full_loader_rejects_nested_python_name():
    with pytest.raises(yaml.constructor.ConstructorError):
        yaml.full_load("!!python/name:test_python_reduce._ClassMethodSub.create ''\n")


def test_unsafe_loader_missing_nested_attribute():
    with pytest.raises(yaml.constructor.ConstructorError):
        yaml.unsafe_load("!!python/name:test_python_reduce._ClassMethodSub._does_not_exist ''\n")
