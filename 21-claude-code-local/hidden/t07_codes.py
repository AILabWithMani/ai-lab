import pytest
from tinyshop.cart import Cart

def cart(*items):
    c = Cart()
    for i in items: c.add(i)
    return c

def test_half():
    c = cart("coffee", "bread"); c.apply_code(" half ")
    assert c.total() == 5.53

def test_second_code_replaces_first():
    c = cart("milk"); c.apply_code("SAVE10"); c.apply_code("welcome5")
    assert c.total() == 1.23

def test_unknown_code():
    with pytest.raises(ValueError):
        cart("milk").apply_code("FREE")

def test_no_code():
    assert cart("milk").total() == 1.30
