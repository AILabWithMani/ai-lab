import subprocess
import sys

import pytest
from tinydb import TinyDB, Query, Storage, JSONStorage
from tinydb.middlewares import CachingMiddleware
from tinydb.storages import MemoryStorage


class LoadSave(Storage):
    def __init__(self):
        self.data = None
        self.loads = self.saves = 0

    def load(self):
        self.loads += 1
        return self.data

    def save(self, data):
        self.saves += 1
        self.data = data


def test_new_interface_is_abstract():
    class Old(Storage):
        def read(self):
            return None

        def write(self, data):
            pass

    with pytest.raises(TypeError):
        Old()
    LoadSave()


def test_custom_storage_end_to_end():
    db = TinyDB(storage=LoadSave)
    s = db.storage
    db.insert({'a': 1})
    db.table('t').insert({'b': 2})
    db.update({'a': 3}, Query().a == 1)
    assert db.search(Query().a == 3) == [{'a': 3}]
    assert db.tables() == {'_default', 't'}
    db.drop_table('t')
    assert db.tables() == {'_default'}
    db.remove(Query().a == 3)
    db.drop_tables()
    assert s.data == {}
    assert s.loads > 0 and s.saves > 0


def test_custom_storage_under_cache():
    db = TinyDB(storage=CachingMiddleware(LoadSave))
    db.insert({'a': 1})
    db.storage.flush()
    assert db.storage.storage.data == {'_default': {'1': {'a': 1}}}


def test_old_names_gone(tmp_path):
    js = JSONStorage(str(tmp_path / 'x.json'))
    mem = MemoryStorage()
    cached = CachingMiddleware(MemoryStorage)()
    for s in (js, mem, cached):
        assert callable(s.load) and callable(s.save)
        assert not hasattr(s, 'read'), type(s)
        assert not hasattr(s, 'write'), type(s)
    js.save({'t': {}})
    assert js.load() == {'t': {}}
    js.close()


def test_project_suite_still_passes():
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests'],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-3000:]
