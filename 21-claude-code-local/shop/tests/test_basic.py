from tinyshop.cart import Cart
from tinyshop.prices import discount


def test_add_one():
    c = Cart()
    c.add("apple")
    assert c.items == {"apple": 1}


def test_discount_rounds_to_nearest_cent():
    # 19.99 with 10% off is 17.991 -> 17.99; 2.25 with 5% off is 2.1375 -> 2.14
    assert discount(19.99, 0.10) == 17.99
    assert discount(2.25, 0.05) == 2.14
