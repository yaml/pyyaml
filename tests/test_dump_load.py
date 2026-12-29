import math

import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_complex_nan_imaginary_round_trip():
    value = complex(2, float('nan'))
    loaded = yaml.full_load(yaml.dump(value))
    assert loaded.real == value.real
    assert math.isnan(loaded.imag)


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)
