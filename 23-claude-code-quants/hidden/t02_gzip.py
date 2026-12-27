import gzip
import json

import pytest
from tinydb import TinyDB, JSONStorage
from tinydb.middlewares import CachingMiddleware


def gz_json(path):
    with gzip.open(str(path), 'rt', encoding='utf-8') as f:
        return json.load(f)


def test_gz_path_is_compressed_and_reloads(tmp_path):
    path = tmp_path / 'data.json.gz'
    db = TinyDB(str(path))
    db.insert({'name': 'Tom', 'city': 'Zürich'})
    db.table('pets').insert({'kind': 'cat'})
    db.close()
    assert path.read_bytes()[:2] == b'\x1f\x8b'
    data = gz_json(path)
    assert data['_default'] == {'1': {'name': 'Tom', 'city': 'Zürich'}}
    assert data['pets'] == {'1': {'kind': 'cat'}}

    db = TinyDB(str(path))
    assert db.all() == [{'name': 'Tom', 'city': 'Zürich'}]
    assert db.insert({'name': 'Sarah'}) == 2
    db.close()
    assert len(gz_json(path)['_default']) == 2


def test_pathlib_path_works(tmp_path):
    path = tmp_path / 'p.gz'
    db = TinyDB(path)
    db.insert({'a': 1})
    db.close()
    assert gz_json(path)['_default'] == {'1': {'a': 1}}


def test_plain_json_unchanged(tmp_path):
    path = tmp_path / 'data.json'
    db = TinyDB(str(path))
    db.insert({'a': 1})
    db.close()
    assert json.loads(path.read_text()) == {'_default': {'1': {'a': 1}}}


def test_explicit_storage_wins(tmp_path):
    from tinydb import GzipJSONStorage as A
    from tinydb.storages import GzipJSONStorage as B
    assert A is B
    gz = tmp_path / 'no-suffix.db'
    db = TinyDB(str(gz), storage=A)
    db.insert({'a': 1})
    db.close()
    assert gz_json(gz)['_default'] == {'1': {'a': 1}}

    plain = tmp_path / 'forced.json.gz'
    db = TinyDB(str(plain), storage=JSONStorage)
    db.insert({'a': 1})
    db.close()
    assert json.loads(plain.read_text()) == {'_default': {'1': {'a': 1}}}


def test_empty_new_db(tmp_path):
    path = tmp_path / 'new.json.gz'
    db = TinyDB(str(path))
    assert len(db) == 0
    assert db.tables() == set()
    db.close()
    db = TinyDB(str(path))
    assert db.all() == []
    db.close()


def test_shrinks_after_truncate(tmp_path):
    path = tmp_path / 'big.json.gz'
    db = TinyDB(str(path))
    db.insert_multiple({'i': i, 'pad': 'x' * 50} for i in range(500))
    db.truncate()
    db.insert({'i': -1})
    db.close()
    db = TinyDB(str(path))
    assert db.all() == [{'i': -1}]
    db.close()


def test_caching_middleware_and_kwargs(tmp_path):
    from tinydb import GzipJSONStorage
    path = tmp_path / 'c.json.gz'
    db = TinyDB(str(path), storage=CachingMiddleware(GzipJSONStorage), indent=2)
    db.insert({'a': 1})
    db.close()
    with gzip.open(str(path), 'rt', encoding='utf-8') as f:
        text = f.read()
    assert json.loads(text) == {'_default': {'1': {'a': 1}}}
    assert '\n  ' in text


def test_read_only(tmp_path):
    path = tmp_path / 'ro.json.gz'
    db = TinyDB(str(path))
    db.insert({'a': 1})
    db.close()
    before = path.read_bytes()
    db = TinyDB(str(path), access_mode='r')
    assert db.all() == [{'a': 1}]
    with pytest.raises((OSError, ValueError)):
        db.insert({'a': 2})
    db.close()
    assert path.read_bytes() == before
