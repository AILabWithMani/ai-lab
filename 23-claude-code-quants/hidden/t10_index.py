import copy
import random
import time

import pytest
from tinydb import TinyDB, Query, where
from tinydb.storages import MemoryStorage
from tinydb.operations import increment, set as op_set, delete
from tinydb.table import Document

Q = Query()


def scan(db, cond):
    return [(d.doc_id, dict(d)) for d in db.all() if cond(d)]


def same(db, cond):
    got = [(d.doc_id, dict(d)) for d in db.search(cond)]
    assert got == scan(db, cond), cond
    first = db.get(cond)
    expect = scan(db, cond)
    assert (first is None and not expect) or (first.doc_id, dict(first)) == expect[0]
    assert db.count(cond) == len(expect)
    assert db.contains(cond) == bool(expect)


def test_lookups_use_the_index():
    db = TinyDB(storage=MemoryStorage)
    n = 200_000
    db.insert_multiple({'email': f'u{i}@x.org', 'group': i % 7, 'addr': {'city': f'c{i % 1000}'}}
                       for i in range(n))
    db.create_index('email')
    db.create_index(('addr', 'city'))
    keys = random.Random(1).sample(range(n), 2000)
    t0 = time.perf_counter()
    for k in keys[:1000]:
        assert len(db.search(Q.email == f'u{k}@x.org')) == 1
    for k in keys[1000:1500]:
        assert db.get(where('email') == f'u{k}@x.org').doc_id == k + 1
    for k in keys[1500:1800]:
        assert len(db.search((Q.email == f'u{k}@x.org') & (Q.group == k % 7))) == 1
    for k in keys[1800:]:
        assert db.count(Q.addr.city == f'c{k % 1000}') == 200
    took = time.perf_counter() - t0
    assert took < 1.5, f'2000 indexed lookups took {took:.1f} s'


def test_still_fast_with_writes_in_between():
    db = TinyDB(storage=MemoryStorage)
    n = 100_000
    db.insert_multiple({'email': f'u{i}@x.org'} for i in range(n))
    db.create_index('email')
    assert db.count(Q.email == 'u5@x.org') == 1
    t0 = time.perf_counter()
    for i in range(1000):                       # one write, then lookups, like a request handler
        db.insert({'email': f'new{i}@x.org'})
        assert db.get(Q.email == f'new{i}@x.org').doc_id == n + i + 1
        assert db.count(Q.email == f'u{i}@x.org') == 1
        if time.perf_counter() - t0 > 2.0:
            pytest.fail(f'only {i + 1} of 1000 insert+lookup rounds within 2 s')


def test_results_match_a_scan_through_every_write():
    db = TinyDB(storage=MemoryStorage)
    db.create_index('k')
    db.create_index(['a', 'b'])
    rows = [{'k': 1}, {'k': 2, 'a': {'b': 1}}, {'k': None}, {'x': 1}, {'k': 1, 'a': {'b': 2}},
            {'k': True}, {'k': 1.0}, {'k': 'one'}, {'k': [1, 2]}, {'k': {'n': 1}}, {'a': 5}]
    db.insert_multiple(copy.deepcopy(rows))
    conds = [Q.k == 1, Q.k == 2, Q.k == None, Q.k == 'one', Q.k == [1, 2], Q.k == {'n': 1},
             Q.k == 99, Q.a.b == 1, Q.a.b == 2, (Q.k == 1) & (Q.a.b == 2), (Q.k == 1) | (Q.k == 2),
             (Q.k == 1) & ~(Q.a.b == 2), Q.k != 1]

    def check():
        for c in conds:
            same(db, c)

    check()
    db.insert({'k': 2})
    db.insert(Document({'k': 1, 'a': {'b': 1}}, doc_id=50))
    check()
    db.update({'k': 3}, Q.k == 2)
    check()
    db.update(increment('k'), Q.k == 3)          # 3 -> 4
    db.update(op_set('k', 2), doc_ids=[1])
    db.update(delete('k'), Q.k == 'one')
    db.update(lambda d: d.setdefault('a', {}).update(b=1), Q.x == 1)   # nested change by a function
    check()
    db.update_multiple([({'k': 1}, Q.k == None), ({'k': 2}, Q.k == True)])
    db.upsert({'k': 7}, Q.k == 4)
    db.upsert({'k': 8, 'a': {'b': 2}}, Q.k == 999)
    check()
    db.remove(Q.k == 1)
    db.remove(doc_ids=[2, 3])
    check()
    db.truncate()
    check()
    db.insert_multiple(copy.deepcopy(rows))
    check()


def test_index_survives_reopen_and_drop(tmp_path):
    path = str(tmp_path / 'db.json')
    db = TinyDB(path)
    db.insert_multiple({'k': i % 3} for i in range(30))
    db.create_index('k')
    assert db.count(Q.k == 1) == 10
    db.close()
    db = TinyDB(path)
    db.create_index('k')
    db.insert({'k': 1})
    assert [d.doc_id for d in db.search(Q.k == 1)] == list(range(2, 31, 3)) + [31]
    db.drop_index('k')
    assert db.count(Q.k == 1) == 11
    db.close()


def test_other_tables_and_unindexed_fields():
    db = TinyDB(storage=MemoryStorage)
    t = db.table('people')
    t.create_index('name')
    t.insert_multiple([{'name': 'Tom', 'age': 30}, {'name': 'Sarah', 'age': 30}])
    db.insert({'name': 'Tom'})
    assert [d['age'] for d in t.search(Q.name == 'Tom')] == [30]
    assert t.count(Q.age == 30) == 2
    assert db.count(Q.name == 'Tom') == 1
    assert t.search(Q.name.matches('S.*')) == [{'name': 'Sarah', 'age': 30}]
