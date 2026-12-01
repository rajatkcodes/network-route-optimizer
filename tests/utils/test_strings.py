import pytest

from utils.strings import name_key


@pytest.mark.parametrize("raw", ["ServerA", " servera ", "SERVERA\t"])
def test_name_key(raw):
    assert name_key(raw) == "servera"
