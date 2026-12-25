import pytest
from tinyshop.inventory import Inventory

def test_unknown_counts_zero():
    inv = Inventory({"apple": 4})
    assert inv.count("milk") == 0
    assert inv.count("apple") == 4

def test_take_unknown_is_shortage():
    inv = Inventory({"apple": 4})
    with pytest.raises(ValueError):
        inv.take("milk", 1)
    assert inv.low() == ["apple"]
