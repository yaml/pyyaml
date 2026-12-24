import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)


class FalsyState:
    def __init__(self):
        self.state = 'unset'
        self.setstate_calls = 0

    def __getstate__(self):
        return 0

    def __setstate__(self, state):
        self.state = state
        self.setstate_calls = getattr(self, 'setstate_calls', 0) + 1


@pytest.mark.parametrize('state_yaml, expected', [
    ('0', 0),
    ('false', False),
    ('[]', []),
    ('!!python/tuple []', ()),
    ("''", ''),
    ('{}', {}),
])
def test_falsy_state_is_passed_to_setstate(state_yaml, expected):
    document = '!!python/object/new:%s.FalsyState {state: %s}\n' % (
        __name__, state_yaml)
    instance = yaml.load(document, Loader=yaml.Loader)
    assert instance.state == expected
    assert type(instance.state) is type(expected)
    assert instance.setstate_calls == 1


@pytest.mark.parametrize('document', [
    '!!python/object/new:%s.FalsyState {args: []}\n',
    '!!python/object/new:%s.FalsyState {state: null}\n',
    '!!python/object/new:%s.FalsyState []\n',
])
def test_missing_or_null_state_does_not_call_setstate(document):
    instance = yaml.load(document % __name__, Loader=yaml.Loader)
    assert not hasattr(instance, 'state')
    assert not hasattr(instance, 'setstate_calls')


def test_falsy_getstate_round_trip():
    instance = yaml.load(yaml.dump(FalsyState()), Loader=yaml.Loader)
    assert instance.state == 0
    assert instance.setstate_calls == 1
