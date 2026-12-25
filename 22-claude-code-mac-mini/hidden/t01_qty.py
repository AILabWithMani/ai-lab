from tinyshop.cart import Cart

def test_quantity_counts():
    c = Cart(); c.add("apple", 3); c.add("bread")
    assert c.subtotal() == 3.75
    assert c.total() == 4.05
