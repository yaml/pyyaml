import yaml


def test_double_quoted_scalar_preserves_astral_unicode_when_allowed():
    value = "hello: \U0001f600"
    dumped = yaml.safe_dump(value, allow_unicode=True, default_style='"')
    assert dumped == '"hello: \U0001f600"\n'
    assert yaml.safe_load(dumped) == value


def test_double_quoted_scalar_escapes_astral_unicode_when_disallowed():
    value = "hello: \U0001f600"
    dumped = yaml.safe_dump(value, allow_unicode=False, default_style='"')
    assert dumped == '"hello: \\U0001F600"\n'
    assert yaml.safe_load(dumped) == value


def test_double_quoted_scalar_preserves_max_unicode_code_point():
    value = "max: \U0010ffff"
    dumped = yaml.safe_dump(value, allow_unicode=True, default_style='"')
    assert dumped == '"max: \U0010ffff"\n'
    assert yaml.safe_load(dumped) == value
