import pytest
from tinyshop.cart import Cart

@pytest.mark.parametrize("qty", [0, -2, 1.5, "2", True, False, None])
def test_bad_qty(qty):
    with pytest.raises(ValueError):
        Cart().add("apple", qty)

def test_unknown_item():
    with pytest.raises(KeyError, match="caviar"):
        Cart().add("caviar", 1)

def test_good():
    c = Cart(); c.add("apple", 2); c.add("apple")
    assert c.items == {"apple": 3}
