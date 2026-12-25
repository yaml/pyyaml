from __future__ import annotations

import collections
import collections.abc
import io
import sys

import pytest
import yaml

try:
    HAS_LIBYAML = bool(yaml._yaml and yaml.cyaml)
except AttributeError:
    HAS_LIBYAML = False


class StrSubclass(str):
    pass


class SlottedStrSubclass(str):
    __slots__ = ()


class TaggedStr(str):
    def __new__(cls, value: str, origin: str = "test") -> TaggedStr:
        obj = super().__new__(cls, value)
        obj.origin = origin
        return obj


STR_SUBCLASSES: list[type[str]] = [StrSubclass, SlottedStrSubclass, TaggedStr]

if sys.version_info >= (3, 11):
    import enum

    class ExampleStrEnum(enum.StrEnum):
        DOC = "key: value\nunicode: héllo\n"
        TAG_HANDLE = "!e!"
        TAG_PREFIX = "tag:example.com,2000:"
        STR_TAG = "tag:example.com,2000:str"
        PLAIN_STR_TAG = "tag:yaml.org,2002:str"
        ANCHOR_VAL = "v1"
        VALUE = "hello héllo"
        STYLE_DOUBLE = '"'
        STYLE_SINGLE = "'"
        ENCODING_UTF8 = "utf-8"
        LINE_BREAK = "\r\n"


class FakeStr(collections.UserString):
    """Not a real str subclass, but fools isinstance(..., str)."""

    @property
    def __class__(self):
        return str


class SpoofedStr:
    """Plain object that fools isinstance(..., str) without str C layout."""

    @property
    def __class__(self):
        return str

    def __getitem__(self, index: object) -> str:
        return "a"


class SubclassStringStream:
    """File-like object returning str subclass chunks from read()."""

    def __init__(self, data: str, str_cls: type[str], chunk_size: int = 4, name: str = "custom.yaml") -> None:
        self._data = data
        self._str_cls = str_cls
        self._chunk_size = chunk_size
        self._pos = 0
        self.name = str_cls(name)

    def read(self, size: int = -1) -> str:
        if self._pos >= len(self._data):
            return self._str_cls("")
        if size is None or size < 0:
            end = len(self._data)
        else:
            end = min(self._pos + min(size, self._chunk_size), len(self._data))
        chunk = self._data[self._pos:end]
        self._pos = end
        return self._str_cls(chunk)


class BadValueStream:
    """File-like object returning a non-str value from read()."""

    def __init__(self, value: object) -> None:
        self._value = value
        self._done = False

    def read(self, size: int = -1) -> object:
        if self._done:
            return ""
        self._done = True
        return self._value


def all_loaders() -> list[type]:
    loaders: list[type] = [
        yaml.BaseLoader,
        yaml.SafeLoader,
        yaml.FullLoader,
        yaml.UnsafeLoader,
        yaml.Loader,
    ]
    if HAS_LIBYAML:
        loaders.extend([
            yaml.CBaseLoader,
            yaml.CSafeLoader,
            yaml.CFullLoader,
            yaml.CUnsafeLoader,
            yaml.CLoader,
        ])
    return loaders


def all_dumpers() -> list[type]:
    dumpers: list[type] = [yaml.BaseDumper, yaml.SafeDumper, yaml.Dumper]
    if HAS_LIBYAML:
        dumpers.extend([yaml.CBaseDumper, yaml.CSafeDumper, yaml.CDumper])
    return dumpers


@pytest.mark.parametrize("str_cls", STR_SUBCLASSES)
@pytest.mark.parametrize("loader", all_loaders())
def test_load_str_subclass(str_cls: type[str], loader: type) -> None:
    doc = str_cls("key: value\nunicode: héllo\n")
    assert yaml.load(doc, Loader=loader) == {"key": "value", "unicode": "héllo"}
    assert yaml.load(str_cls(""), Loader=loader) is None


@pytest.mark.parametrize("str_cls", STR_SUBCLASSES)
@pytest.mark.parametrize("loader", all_loaders())
def test_load_all_scan_parse_compose_str_subclass(str_cls: type[str], loader: type) -> None:
    single_doc = str_cls("a: héllo\n")
    doc = str_cls("---\na: 1\n---\nb: héllo\n")

    assert list(yaml.load_all(doc, Loader=loader)) == [
        {"a": "1" if loader in (yaml.BaseLoader, getattr(yaml, "CBaseLoader", None)) else 1},
        {"b": "héllo"},
    ]

    tokens = list(yaml.scan(doc, Loader=loader))
    assert any(isinstance(t, yaml.ScalarToken) and t.value == "héllo" for t in tokens)

    events = list(yaml.parse(doc, Loader=loader))
    assert any(isinstance(e, yaml.ScalarEvent) and e.value == "héllo" for e in events)

    node = yaml.compose(single_doc, Loader=loader)
    assert isinstance(node, yaml.MappingNode)

    nodes = list(yaml.compose_all(doc, Loader=loader))
    assert len(nodes) == 2


@pytest.mark.parametrize("str_cls", STR_SUBCLASSES)
@pytest.mark.parametrize("loader", all_loaders())
def test_load_stream_returning_str_subclass(str_cls: type[str], loader: type) -> None:
    content = "greeting: héllo 🌍\nitems:\n  - one\n  - two\n"
    stream = SubclassStringStream(content, str_cls=str_cls, chunk_size=5, name="sub.yaml")
    assert yaml.load(stream, Loader=loader) == {
        "greeting": "héllo 🌍",
        "items": ["one", "two"],
    }

    bad_stream = SubclassStringStream("a: [1, 2\n", str_cls=str_cls, chunk_size=3, name="broken.yaml")
    with pytest.raises(yaml.YAMLError) as exc_info:
        yaml.load(bad_stream, Loader=loader)
    assert "broken.yaml" in str(exc_info.value)


@pytest.mark.parametrize("str_cls", STR_SUBCLASSES)
@pytest.mark.parametrize("dumper", all_dumpers())
def test_emit_events_with_str_subclass(str_cls: type[str], dumper: type) -> None:
    events = [
        yaml.StreamStartEvent(encoding=str_cls("utf-8")),
        yaml.DocumentStartEvent(
            explicit=True,
            tags={str_cls("!e!"): str_cls("tag:example.com,2000:")},
        ),
        yaml.MappingStartEvent(
            anchor=str_cls("m1"),
            tag=str_cls("tag:example.com,2000:map"),
            implicit=False,
        ),
        yaml.ScalarEvent(
            anchor=None,
            tag=str_cls("tag:yaml.org,2002:str"),
            implicit=(True, True),
            value=str_cls("list"),
        ),
        yaml.SequenceStartEvent(
            anchor=str_cls("s1"),
            tag=str_cls("tag:example.com,2000:seq"),
            implicit=False,
        ),
        yaml.ScalarEvent(
            anchor=str_cls("v1"),
            tag=str_cls("tag:example.com,2000:str"),
            implicit=(False, False),
            value=str_cls("hello héllo"),
            style=str_cls('"'),
        ),
        yaml.AliasEvent(anchor=str_cls("v1")),
        yaml.SequenceEndEvent(),
        yaml.MappingEndEvent(),
        yaml.DocumentEndEvent(explicit=True),
        yaml.StreamEndEvent(),
    ]

    output = yaml.emit(
        events,
        Dumper=dumper,
        allow_unicode=True,
        line_break=str_cls("\r\n"),
    )

    assert "%TAG !e! tag:example.com,2000:" in output
    assert "&m1" in output
    assert "!e!map" in output
    assert "&s1" in output
    assert "!e!seq" in output
    assert "&v1" in output
    assert "!e!str" in output
    assert "*v1" in output
    assert "hello héllo" in output
    assert "\r\n" in output


@pytest.mark.parametrize("str_cls", STR_SUBCLASSES)
@pytest.mark.parametrize("dumper", all_dumpers())
def test_serialize_nodes_with_str_subclass(str_cls: type[str], dumper: type) -> None:
    shared_scalar = yaml.ScalarNode(
        tag=str_cls("tag:example.com,2000:str"),
        value=str_cls("hello héllo"),
        style=str_cls("'"),
    )
    seq_node = yaml.SequenceNode(
        tag=str_cls("tag:example.com,2000:seq"),
        value=[shared_scalar, shared_scalar],
    )
    key_node = yaml.ScalarNode(
        tag=str_cls("tag:yaml.org,2002:str"),
        value=str_cls("items"),
    )
    root_node = yaml.MappingNode(
        tag=str_cls("tag:example.com,2000:map"),
        value=[(key_node, seq_node)],
    )

    output = yaml.serialize(
        root_node,
        Dumper=dumper,
        allow_unicode=True,
        tags={str_cls("!e!"): str_cls("tag:example.com,2000:")},
        line_break=str_cls("\n"),
    )

    assert "%TAG !e! tag:example.com,2000:" in output
    assert "!e!map" in output
    assert "!e!seq" in output
    assert "!e!str" in output
    assert "'hello héllo'" in output
    assert "*id001" in output


@pytest.mark.parametrize("str_cls", STR_SUBCLASSES)
@pytest.mark.parametrize(
    "dumper_base",
    [yaml.SafeDumper, yaml.Dumper] + ([yaml.CSafeDumper, yaml.CDumper] if HAS_LIBYAML else []),
)
def test_dump_with_str_subclass_representer(str_cls: type[str], dumper_base: type) -> None:
    class CustomDumper(dumper_base):
        pass

    CustomDumper.add_multi_representer(str, dumper_base.represent_str)

    data = {
        str_cls("greeting"): str_cls("héllo"),
        str_cls("empty"): str_cls(""),
        str_cls("items"): [str_cls("one"), str_cls("two")],
    }
    for encoding in ("utf-8", "utf-16-le", "utf-16-be"):
        dumped = yaml.dump(
            data,
            Dumper=CustomDumper,
            allow_unicode=True,
            encoding=str_cls(encoding),
            line_break=str_cls("\n"),
            default_style=str_cls('"'),
            tags={str_cls("!e!"): str_cls("tag:example.com,2000:")},
        )

        assert isinstance(dumped, bytes)
        loader = yaml.CSafeLoader if HAS_LIBYAML else yaml.SafeLoader
        assert yaml.load(dumped, Loader=loader) == {
            "greeting": "héllo",
            "empty": "",
            "items": ["one", "two"],
        }


@pytest.mark.skipif(not HAS_LIBYAML, reason="libyaml extension unavailable")
@pytest.mark.parametrize("str_cls", STR_SUBCLASSES)
def test_libyaml_str_subclass_invalid_utf8_raises(str_cls: type[str]) -> None:
    surrogate = str_cls("\ud800")

    with pytest.raises(UnicodeEncodeError):
        yaml.load(surrogate, Loader=yaml.CSafeLoader)

    with pytest.raises(UnicodeEncodeError):
        yaml.load(BadValueStream(surrogate), Loader=yaml.CSafeLoader)

    with pytest.raises(UnicodeEncodeError):
        yaml.serialize(yaml.ScalarNode("tag:yaml.org,2002:str", surrogate), Dumper=yaml.CSafeDumper)


@pytest.mark.skipif(sys.version_info < (3, 11), reason="enum.StrEnum requires Python 3.11+")
@pytest.mark.parametrize("loader", all_loaders())
def test_load_strenum(loader: type) -> None:
    assert yaml.load(ExampleStrEnum.DOC, Loader=loader) == {
        "key": "value",
        "unicode": "héllo",
    }


@pytest.mark.skipif(sys.version_info < (3, 11), reason="enum.StrEnum requires Python 3.11+")
@pytest.mark.parametrize("dumper", all_dumpers())
def test_emit_and_serialize_strenum(dumper: type) -> None:
    events = [
        yaml.StreamStartEvent(encoding=ExampleStrEnum.ENCODING_UTF8),
        yaml.DocumentStartEvent(
            explicit=True,
            tags={ExampleStrEnum.TAG_HANDLE: ExampleStrEnum.TAG_PREFIX},
        ),
        yaml.ScalarEvent(
            anchor=ExampleStrEnum.ANCHOR_VAL,
            tag=ExampleStrEnum.STR_TAG,
            implicit=(False, False),
            value=ExampleStrEnum.VALUE,
            style=ExampleStrEnum.STYLE_DOUBLE,
        ),
        yaml.DocumentEndEvent(),
        yaml.StreamEndEvent(),
    ]
    emitted = yaml.emit(events, Dumper=dumper, allow_unicode=True, line_break=ExampleStrEnum.LINE_BREAK)
    assert "!e!str" in emitted
    assert "hello héllo" in emitted

    node = yaml.ScalarNode(
        tag=ExampleStrEnum.PLAIN_STR_TAG,
        value=ExampleStrEnum.VALUE,
        style=ExampleStrEnum.STYLE_SINGLE,
    )
    serialized = yaml.serialize(
        node,
        Dumper=dumper,
        allow_unicode=True,
        tags={ExampleStrEnum.TAG_HANDLE: ExampleStrEnum.TAG_PREFIX},
    )
    assert "'hello héllo'" in serialized


@pytest.mark.skipif(not HAS_LIBYAML, reason="libyaml extension unavailable")
@pytest.mark.parametrize(
    "bad_str_factory",
    [
        pytest.param(lambda: collections.UserString("a: 1\n"), id="UserString"),
        pytest.param(lambda: FakeStr("a: 1\n"), id="FakeStr"),
        pytest.param(SpoofedStr, id="SpoofedStr"),
    ],
)
def test_libyaml_rejects_non_str_subclasses(bad_str_factory: collections.abc.Callable[[], object]) -> None:
    bad_str = bad_str_factory()
    if type(bad_str) in (FakeStr, SpoofedStr):
        assert isinstance(bad_str, str)

    with pytest.raises(TypeError, match="a string or stream input is required"):
        yaml.load(bad_str, Loader=yaml.CSafeLoader)

    with pytest.raises(TypeError, match="a string value is expected"):
        yaml.load(BadValueStream(bad_str), Loader=yaml.CSafeLoader)

    def emit_with(event: yaml.Event) -> None:
        dumper = yaml.CSafeDumper(io.StringIO())
        dumper.emit(yaml.StreamStartEvent())
        if not isinstance(event, yaml.DocumentStartEvent):
            dumper.emit(yaml.DocumentStartEvent())
        dumper.emit(event)

    with pytest.raises(TypeError, match="tag handle must be a string"):
        emit_with(yaml.DocumentStartEvent(tags={bad_str: "tag:example.com,2000:"}))

    with pytest.raises(TypeError, match="tag prefix must be a string"):
        emit_with(yaml.DocumentStartEvent(tags={"!e!": bad_str}))

    with pytest.raises(TypeError, match="anchor must be a string"):
        emit_with(yaml.AliasEvent(anchor=bad_str))

    with pytest.raises(TypeError, match="anchor must be a string"):
        emit_with(yaml.ScalarEvent(anchor=bad_str, tag=None, implicit=(True, True), value="x"))

    with pytest.raises(TypeError, match="tag must be a string"):
        emit_with(yaml.ScalarEvent(anchor=None, tag=bad_str, implicit=(False, False), value="x"))

    with pytest.raises(TypeError, match="value must be a string"):
        emit_with(yaml.ScalarEvent(anchor=None, tag=None, implicit=(True, True), value=bad_str))

    with pytest.raises(TypeError, match="anchor must be a string"):
        emit_with(yaml.SequenceStartEvent(anchor=bad_str, tag=None, implicit=True))

    with pytest.raises(TypeError, match="tag must be a string"):
        emit_with(yaml.SequenceStartEvent(anchor=None, tag=bad_str, implicit=False))

    with pytest.raises(TypeError, match="anchor must be a string"):
        emit_with(yaml.MappingStartEvent(anchor=bad_str, tag=None, implicit=True))

    with pytest.raises(TypeError, match="tag must be a string"):
        emit_with(yaml.MappingStartEvent(anchor=None, tag=bad_str, implicit=False))

    plain_scalar = yaml.ScalarNode("tag:yaml.org,2002:str", "x")

    with pytest.raises(TypeError, match="tag handle must be a string"):
        yaml.serialize(plain_scalar, Dumper=yaml.CBaseDumper, tags={bad_str: "tag:example.com,2000:"})

    with pytest.raises(TypeError, match="tag prefix must be a string"):
        yaml.serialize(plain_scalar, Dumper=yaml.CBaseDumper, tags={"!e!": bad_str})

    with pytest.raises(TypeError, match="tag must be a string"):
        yaml.serialize(yaml.ScalarNode(bad_str, "x"), Dumper=yaml.CBaseDumper)

    with pytest.raises(TypeError, match="value must be a string"):
        yaml.serialize(yaml.ScalarNode("tag:yaml.org,2002:str", bad_str), Dumper=yaml.CBaseDumper)

    with pytest.raises(TypeError, match="tag must be a string"):
        yaml.serialize(yaml.SequenceNode(bad_str, []), Dumper=yaml.CBaseDumper)

    with pytest.raises(TypeError, match="tag must be a string"):
        yaml.serialize(yaml.MappingNode(bad_str, []), Dumper=yaml.CBaseDumper)
