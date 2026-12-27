import copy

import pytest
from tinydb import TinyDB, Query
from tinydb.middlewares import CachingMiddleware
from tinydb.storages import MemoryStorage, JSONStorage
from tinydb.operations import increment

User = Query()
ROWS = [{'name': 'Tom', 'active': True, 'visits': 1, 'tags': ['a']},
        {'name': 'Max', 'active': True},                       # no visits field
        {'name': 'Sarah', 'active': True, 'visits': 5, 'tags': ['b']}]


def dbs(tmp_path):
    yield TinyDB(storage=MemoryStorage)
    yield TinyDB(storage=CachingMiddleware(MemoryStorage))
    yield TinyDB(str(tmp_path / 'c.json'), storage=CachingMiddleware(JSONStorage))
    yield TinyDB(str(tmp_path / 'p.json'))


def snapshot(db):
    return sorted(((d.doc_id, repr(sorted(d.items()))) for d in db.all()))


@pytest.mark.parametrize('kind', range(4))
def test_failed_update_by_query_changes_nothing(tmp_path, kind):
    db = list(dbs(tmp_path))[kind]
    db.insert_multiple(copy.deepcopy(ROWS))
    before = snapshot(db)
    with pytest.raises(KeyError):
        db.update(increment('visits'), User.active == True)
    assert snapshot(db) == before
    db.update({'visits': 0}, User.name == 'Max')
    db.update(increment('visits'), User.active == True)
    assert sorted(d['visits'] for d in db.all()) == [1, 2, 6]


@pytest.mark.parametrize('kind', range(4))
def test_failed_nested_mutation_changes_nothing(tmp_path, kind):
    db = list(dbs(tmp_path))[kind]
    db.insert_multiple(copy.deepcopy(ROWS))
    assert len(db.search(User.tags.any(['a']))) == 1    # fill the query cache
    before = snapshot(db)

    def bad(doc):
        doc['tags'].append('z')        # KeyError on Max, after Tom was touched
        doc['name'] = doc['name'].upper()

    with pytest.raises(KeyError):
        db.update(bad)
    assert snapshot(db) == before
    assert [d['tags'] for d in db.search(User.tags.any(['a']))] == [['a']]
    assert db.search(User.tags.any(['z'])) == []


@pytest.mark.parametrize('kind', range(4))
def test_failed_update_by_ids_and_multiple(tmp_path, kind):
    db = list(dbs(tmp_path))[kind]
    db.insert_multiple(copy.deepcopy(ROWS))
    before = snapshot(db)
    with pytest.raises(KeyError):
        db.update(increment('visits'), doc_ids=[1, 2, 3])
    assert snapshot(db) == before
    with pytest.raises(KeyError):
        db.update_multiple([(increment('visits'), User.name == 'Tom'),
                            (increment('visits'), User.name == 'Max')])
    assert snapshot(db) == before


def test_caching_middleware_flush_after_failure(tmp_path):
    path = str(tmp_path / 'f.json')
    db = TinyDB(path, storage=CachingMiddleware(JSONStorage))
    db.insert_multiple(copy.deepcopy(ROWS))
    with pytest.raises(KeyError):
        db.update(increment('visits'), User.active == True)
    db.close()
    db = TinyDB(path)
    assert sorted(d.get('visits', -1) for d in db.all()) == [-1, 1, 5]
