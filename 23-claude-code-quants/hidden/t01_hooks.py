import pytest
from tinydb import TinyDB, Query
from tinydb.storages import MemoryStorage
from tinydb.table import Document

Q = Query()


def make():
    db = TinyDB(storage=MemoryStorage)
    log = []
    for ev in ('insert', 'update', 'remove'):
        db.on(ev, lambda name, ids, ev=ev: log.append((ev, name, sorted(ids))))
    return db, log


def test_insert_fires_once_per_operation():
    db, log = make()
    db.insert({'a': 1})
    db.insert_multiple([{'a': 2}, {'a': 3}])
    db.table('other').insert({'b': 1})
    assert log == [('insert', '_default', [1]),
                   ('insert', '_default', [2, 3]),
                   ('insert', 'other', [1])]


def test_table_opened_before_on():
    db = TinyDB(storage=MemoryStorage)
    t = db.table('early')
    seen = []
    db.on('insert', lambda name, ids: seen.append((name, list(ids))))
    t.insert({'x': 1})
    assert seen == [('early', [1])]


def test_update_and_upsert():
    db, log = make()
    db.insert_multiple([{'a': 1}, {'a': 2}, {'a': 1}])
    log.clear()
    db.update({'b': 1}, Q.a == 1)
    db.update({'b': 2}, Q.a == 99)            # nothing matches: no event
    db.update({'c': 1}, doc_ids=[2, 42])      # 42 does not exist
    db.upsert({'a': 2, 'd': 1}, Q.a == 2)     # updates
    db.upsert({'a': 5}, Q.a == 5)             # inserts
    assert log == [('update', '_default', [1, 3]),
                   ('update', '_default', [2]),
                   ('update', '_default', [2]),
                   ('insert', '_default', [4])]


def test_remove_and_truncate():
    db, log = make()
    db.insert_multiple([{'a': 1}, {'a': 2}, {'a': 3}])
    log.clear()
    db.remove(Q.a == 1)
    db.remove(Q.a == 99)
    db.remove(doc_ids=[2, 77])
    db.truncate()
    db.truncate()                              # already empty: no event
    assert log == [('remove', '_default', [1]),
                   ('remove', '_default', [2]),
                   ('remove', '_default', [3])]


def test_callback_sees_stored_data():
    db = TinyDB(storage=MemoryStorage)
    seen = []
    db.on('update', lambda name, ids: seen.append(
        [db.table(name).get(doc_id=i)['v'] for i in ids]))
    db.insert({'v': 1})
    db.update({'v': 2})
    assert seen == [[2]]


def test_failed_operation_fires_nothing():
    db, log = make()
    db.insert(Document({'a': 1}, doc_id=1))
    log.clear()
    with pytest.raises(ValueError):
        db.insert(Document({'a': 2}, doc_id=1))
    assert log == []


def test_off_and_order_and_isolation():
    db = TinyDB(storage=MemoryStorage)
    other = TinyDB(storage=MemoryStorage)
    calls = []
    f = lambda name, ids: calls.append('f')
    g = lambda name, ids: calls.append('g')
    db.on('insert', f)
    db.on('insert', g)
    db.insert({})
    db.off('insert', f)
    db.insert({})
    other.insert({})
    assert calls == ['f', 'g', 'g']


def test_unknown_event():
    db = TinyDB(storage=MemoryStorage)
    with pytest.raises(ValueError):
        db.on('drop', lambda name, ids: None)
