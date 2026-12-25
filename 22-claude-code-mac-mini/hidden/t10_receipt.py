from tinyshop.cli import main

EXPECTED = """\
apple      x1   $0.50
bread      x1   $2.25
---------------------
subtotal        $2.75
tax             $0.22
total           $2.97
"""

def test_receipt(capsys):
    main(["receipt", "bread=1", "apple=1"])
    assert capsys.readouterr().out == EXPECTED
