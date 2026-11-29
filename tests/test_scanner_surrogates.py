import pytest

import yaml
from yaml.scanner import ScannerError


@pytest.mark.parametrize(
    "escape",
    [
        r'"\uD800"',
        r'"\uDBFF"',
        r'"\uDC00"',
        r'"\uDFFF"',
    ],
)
def test_surrogate_escape_is_rejected(escape):
    with pytest.raises(ScannerError):
        yaml.safe_load(escape)
