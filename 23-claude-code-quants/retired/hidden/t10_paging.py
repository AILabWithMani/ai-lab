import pytest
from tinydb import TinyDB, Query
from tinydb.storages import MemoryStorage

Q = Query()
ROWS = [{'n': 'a', 'age': 30, 'address': {'city': 'Rome'}},
        {'n': 'b', 'age': 20, 'address': {'city': 'Oslo'}},
        {'n': 'c'},
        {'n': 'd', 'age': 30, 'address': {'city': 'Bern'}},
        {'n': 'e', 'age': 10},
        {'n': 'f'}]


@pytest.fixture
def db():
    db = TinyDB(storage=MemoryStorage)
    db.insert_multiple(ROWS)
    return db


def names(docs):
    return ''.join(d['n'] for d in docs)


def test_sort_by_field_missing_last(db):
    assert names(db.find(sort='age')) == 'ebadcf'
    assert names(db.find(sort='age', reverse=True)) == 'adbecf'


def test_condition_offset_limit(db):
    assert names(db.find(Q.age.exists(), sort='age', offset=1, limit=2)) == 'ba'
    assert names(db.find(sort='age', limit=0)) == ''
    assert names(db.find(sort='age', offset=10)) == ''
    assert names(db.find(sort='age', offset=4)) == 'cf'


def test_no_sort_is_insertion_order(db):
    assert names(db.find()) == 'abcdef'
    assert names(db.find(offset=2, limit=3)) == 'cde'
    assert names(db.find(Q.age == 30)) == 'ad'


def test_callable_and_dotted(db):
    assert names(db.find(sort=lambda d: d['n'], reverse=True)) == 'fedcba'
    assert names(db.find(sort='address.city')) == 'dbacef'


def test_returns_documents(db):
    docs = db.find(sort='age', limit=1)
    assert docs[0].doc_id == 5
    assert docs == [{'n': 'e', 'age': 10}]
    t = db.table('other')
    t.insert({'x': 2})
    t.insert({'x': 1})
    assert [d.doc_id for d in t.find(sort='x')] == [2, 1]


def test_bad_arguments(db):
    with pytest.raises(ValueError):
        db.find(limit=-1)
    with pytest.raises(ValueError):
        db.find(offset=-1)


def test_search_and_cache_unaffected(db):
    q = Q.n.exists()
    before = db.search(q)
    got = db.find(q, sort='age', reverse=True, limit=3)
    got.append('junk')
    assert db.search(q) == before
    assert names(db.search(q)) == 'abcdef'
    assert names(db.find(q, sort='age', limit=2)) == 'eb'
