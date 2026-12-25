from tinyshop.prices import discount

def test_visible_cases():
    assert discount(19.99, 0.10) == 17.99
    assert discount(2.25, 0.05) == 2.14

def test_more():
    assert discount(3.10, 0.10) == 2.79
    assert discount(10.24, 0.5) == 5.12
