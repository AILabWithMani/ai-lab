import json
import os
import subprocess
import sys

import pytest
from tinydb import TinyDB

PEOPLE = [
    {'name': 'Tom', 'age': 30, 'active': True, 'address': {'city': 'Paris'}, 'tags': ['a', 'b']},
    {'name': 'Sarah', 'age': '30', 'active': False, 'address': {'city': 'Rome'}},
    {'name': 'Max', 'age': 41, 'active': True, 'address': {'city': 'Paris'}, 'tags': ['b']},
]


@pytest.fixture
def dbfile(tmp_path):
    path = str(tmp_path / 'people.json')
    db = TinyDB(path)
    db.insert_multiple(PEOPLE)
    db.table('pets').insert({'kind': 'cat'})
    db.table('zoo').insert({'kind': 'lion'})
    db.close()
    return path


def cli(*args):
    return subprocess.run([sys.executable, '-m', 'tinydb', *args],
                          capture_output=True, text=True, timeout=60)


def ok(*args):
    p = cli(*args)
    assert p.returncode == 0, p.stderr
    return p.stdout


def with_ids(*idx):
    return [dict(PEOPLE[i], _id=i + 1) for i in idx]


def test_tables(dbfile):
    assert [l.strip() for l in ok(dbfile, 'tables').splitlines() if l.strip()] == ['_default', 'pets', 'zoo']


def test_count(dbfile):
    assert int(ok(dbfile, 'count', '_default').strip()) == 3
    assert int(ok(dbfile, 'count', 'pets').strip()) == 1
    assert int(ok(dbfile, 'count', 'nope').strip()) == 0


def test_dump(dbfile):
    assert json.loads(ok(dbfile, 'dump', '_default')) == with_ids(0, 1, 2)
    assert json.loads(ok(dbfile, 'dump', 'pets')) == [{'kind': 'cat', '_id': 1}]
    assert json.loads(ok(dbfile, 'dump', 'nope')) == []


def test_find_values_are_json_or_strings(dbfile):
    assert json.loads(ok(dbfile, 'find', '_default', 'age=30')) == with_ids(0)
    assert json.loads(ok(dbfile, 'find', '_default', 'age="30"')) == with_ids(1)
    assert json.loads(ok(dbfile, 'find', '_default', 'name=Max')) == with_ids(2)
    assert json.loads(ok(dbfile, 'find', '_default', 'active=true')) == with_ids(0, 2)
    assert json.loads(ok(dbfile, 'find', '_default', 'tags=["b"]')) == with_ids(2)
    assert json.loads(ok(dbfile, 'find', '_default', 'name=Nobody')) == []


def test_find_dotted_and_several(dbfile):
    assert json.loads(ok(dbfile, 'find', '_default', 'address.city=Paris')) == with_ids(0, 2)
    assert json.loads(ok(dbfile, 'find', '_default', 'address.city=Paris', 'age=41')) == with_ids(2)


def test_read_only(dbfile):
    before = (open(dbfile, 'rb').read(), os.stat(dbfile).st_mtime_ns)
    for args in (('tables',), ('count', 'x'), ('dump', '_default'), ('find', 'pets', 'kind=cat')):
        ok(dbfile, *args)
    assert (open(dbfile, 'rb').read(), os.stat(dbfile).st_mtime_ns) == before


def test_errors(dbfile, tmp_path):
    missing = str(tmp_path / 'missing.json')
    p = cli(missing, 'tables')
    assert p.returncode == 2 and p.stderr.strip()
    assert not os.path.exists(missing)
    for args in (('frobnicate',), ('count',), ('find', '_default'), ('find', '_default', 'noequals')):
        p = cli(dbfile, *args)
        assert p.returncode == 2, args
        assert p.stderr.strip(), args
