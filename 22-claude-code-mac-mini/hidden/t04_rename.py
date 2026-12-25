import pathlib
import tinyshop.prices as prices
from tinyshop.cart import Cart

def test_renamed():
    assert prices.tax_for(10) == 0.8
    assert not hasattr(prices, "calc_tax")
    c = Cart(); c.add("bread")
    assert c.total() == 2.43

def test_old_name_gone():
    root = pathlib.Path(prices.__file__).parent.parent
    hits = [str(p) for p in root.rglob("*.py") if "calc_tax" in p.read_text() and "hidden_" not in p.name]
    assert hits == []
