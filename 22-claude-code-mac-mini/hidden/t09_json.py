import json
from tinyshop.cli import main

def test_json(capsys):
    main(["total", "--json", "apple=1", "bread=1"])
    d = json.loads(capsys.readouterr().out)
    assert d == {"subtotal": 2.75, "tax": 0.22, "total": 2.97, "items": {"apple": 1, "bread": 1}}

def test_plain_still_works(capsys):
    main(["total", "apple=1", "bread=1"])
    assert capsys.readouterr().out.strip() == "$2.97"
