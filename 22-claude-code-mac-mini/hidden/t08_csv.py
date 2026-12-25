from tinyshop.files import load_cart

def test_load(tmp_path):
    p = tmp_path / "cart.csv"
    p.write_text("item,qty\n# weekly shop\napple, 3\n\n bread ,1\nmilk,2\n")
    assert load_cart(str(p)).items == {"apple": 3, "bread": 1, "milk": 2}

def test_no_header(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("coffee,1\n")
    assert load_cart(str(p)).items == {"coffee": 1}
