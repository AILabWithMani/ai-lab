import json
import subprocess
import sys
import time

import pytest
from tinydb import TinyDB, Query
from tinydb.middlewares import CachingMiddleware
from tinydb.storages import MemoryStorage, JSONStorage
from tinydb.table import Document

N = 30_000
LIMIT_S = 3.0      # the untouched code needs about a minute for this


def timed_inserts(db):
    t0 = time.perf_counter()
    for i in range(N):
        db.insert({'i': i, 'name': f'user{i}'})
        if time.perf_counter() - t0 > LIMIT_S:
            pytest.fail(f'only {i + 1} of {N} inserts within {LIMIT_S} s')
    return time.perf_counter() - t0


@pytest.mark.parametrize('storage', [MemoryStorage, CachingMiddleware(MemoryStorage)])
def test_many_single_inserts_are_fast(storage):
    db = TinyDB(storage=storage)
    timed_inserts(db)
    assert len(db) == N
    assert db.get(doc_id=N) == {'i': N - 1, 'name': f'user{N - 1}'}
    assert db.get(doc_id=1).doc_id == 1


def test_ids_and_query_cache_unchanged():
    db = TinyDB(storage=MemoryStorage)
    q = Query().k == 1
    assert db.insert({'k': 1}) == 1
    assert len(db.search(q)) == 1          # now cached
    assert db.insert({'k': 1}) == 2
    assert len(db.search(q)) == 2          # cache must see the new document
    assert db.count(q) == 2
    assert db.insert(Document({'k': 2}, doc_id=10)) == 10
    assert db.insert({'k': 3}) == 11
    with pytest.raises(ValueError):
        db.insert(Document({'k': 9}, doc_id=2))
    assert db.get(doc_id=2) == {'k': 1}
    with pytest.raises(ValueError):
        db.insert(['not', 'a', 'mapping'])
    assert db.insert({'k': 4}) == 12
    db.remove(doc_ids=[12])
    assert db.insert({'k': 5}) == 13
    db.truncate()
    assert db.insert({'k': 6}) == 1


def test_documents_are_copied_on_insert():
    db = TinyDB(storage=MemoryStorage)
    doc = {'tags': 'a'}
    db.insert(doc)
    doc['tags'] = 'changed'
    assert db.all() == [{'tags': 'a'}]


def test_json_file_round_trip(tmp_path):
    path = str(tmp_path / 'db.json')
    db = TinyDB(path, storage=CachingMiddleware(JSONStorage))
    for i in range(1000):
        db.insert({'i': i})
    db.table('other').insert({'x': 1})
    db.close()
    data = json.loads(open(path).read())
    assert sorted(data['_default'], key=int) == [str(i) for i in range(1, 1001)]
    assert data['other'] == {'1': {'x': 1}}
    db = TinyDB(path)
    assert db.insert({'i': 1000}) == 1001
    assert len(db) == 1001
    db.close()


def test_project_suite_still_passes():
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests'],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-3000:]
