"""Native serialization regressions for the UTF-8 fix required by the GUI."""
import pytest
from MDSplus import String


def test_utf8_scalar_survives_native_serialization():
    text = 'Device αβ — café'
    assert str(String(text).serialize().deserialize()) == text


def test_oversized_utf8_scalar_fails_before_descriptor_truncation():
    with pytest.raises(ValueError, match='65535'):
        String('α' * 32768).serialize()
