from tinyshop.cli import main

def run(capsys, *args):
    main(list(args)); return capsys.readouterr().out.strip()

def test_currency(capsys):
    assert run(capsys, "total", "apple=1", "bread=1") == "$2.97"
    assert run(capsys, "total", "--currency", "USD", "apple=1", "bread=1") == "$2.97"
    assert run(capsys, "total", "--currency", "EUR", "apple=1", "bread=1") == "€2.73"
    assert run(capsys, "total", "--currency", "GBP", "apple=1", "bread=1") == "£2.35"
