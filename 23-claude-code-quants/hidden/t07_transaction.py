import subprocess
import sys
import threading

import pytest
from tinydb import TinyDB, Query
from tinydb.storages import MemoryStorage
from tinydb.operations import increment

Q = Query()


class Counting(MemoryStorage):
    def __init__(self):
        super().__init__()
        self.writes = 0

    def write(self, data):
        self.writes += 1
        super().write(data)


def seeded():
    db = TinyDB(storage=Counting)
    db.insert_multiple([{'name': 'Tom', 'n': 1}, {'name': 'Sarah', 'n': 2}])
    db.table('log').insert({'msg': 'start'})
    return db


def state(db):
    return {t: sorted((d.doc_id, repr(sorted(d.items()))) for d in db.table(t))
            for t in sorted(db.tables())}


def test_commit_is_one_write_and_reads_see_own_writes():
    db = seeded()
    s = db.storage
    w0 = s.writes
    with db.transaction():
        db.insert({'name': 'Max', 'n': 3})
        db.update(increment('n'), Q.name == 'Tom')
        db.remove(Q.name == 'Sarah')
        db.table('log').insert({'msg': 'changed'})
        db.table('fresh').insert({'x': 1})
        assert s.writes == w0                       # nothing stored yet
        assert len(db) == 2
        assert db.get(Q.name == 'Tom')['n'] == 2
        assert db.count(Q.n >= 2) == 2
        assert db.contains(Q.name == 'Max')
        assert not db.contains(Q.name == 'Sarah')
        assert db.tables() == {'_default', 'log', 'fresh'}
    assert s.writes == w0 + 1
    assert sorted(d['name'] for d in db) == ['Max', 'Tom']
    assert len(db.table('log')) == 2
    assert db.table('fresh').all() == [{'x': 1}]
    assert s.memory['_default']['1']['n'] == 2


def test_rollback_leaves_everything_as_before():
    db = seeded()
    s = db.storage
    assert len(db.search(Q.n >= 1)) == 2            # cached before
    before, w0 = state(db), s.writes
    err = RuntimeError('boom')
    with pytest.raises(RuntimeError) as info:
        with db.transaction():
            db.insert({'name': 'Max', 'n': 3})
            db.update(increment('n'))               # in-place change of every doc
            db.update({'name': 'TOM'}, doc_ids=[1])
            db.remove(doc_ids=[2])
            db.table('log').truncate()
            db.table('fresh').insert({'x': 1})
            db.drop_table('log')
            assert len(db.search(Q.n >= 1)) == 2    # cached inside
            raise err
    assert info.value is err
    assert s.writes == w0
    assert state(db) == before
    assert db.tables() == {'_default', 'log'}
    assert len(db.search(Q.n >= 1)) == 2
    assert [d['n'] for d in db.search(Q.n >= 1)] == [1, 2]
    assert db.search(Q.name == 'Max') == []
    # IDs continue as if the transaction never ran
    assert db.insert({'name': 'Max'}) == 3
    assert db.table('fresh').insert({'x': 2}) == 1
    assert db.table('log').insert({'msg': 'again'}) == 2


def test_nested_joins_outer():
    db = seeded()
    s = db.storage
    w0 = s.writes
    with db.transaction():
        db.insert({'name': 'A'})
        with db.transaction():
            db.insert({'name': 'B'})
        assert s.writes == w0
    assert s.writes == w0 + 1
    assert len(db) == 4


def test_json_file_untouched_on_rollback(tmp_path):
    path = tmp_path / 'db.json'
    db = TinyDB(str(path))
    db.insert({'a': 1})
    raw = path.read_bytes()
    with pytest.raises(KeyError):
        with db.transaction():
            db.insert({'a': 2})
            db.update(increment('missing'))
    assert path.read_bytes() == raw
    assert db.insert({'a': 3}) == 2
    with db.transaction():
        db.insert({'a': 4})
        db.table('t').insert({'b': 1})
    db.close()
    db = TinyDB(str(path))
    assert sorted(d['a'] for d in db) == [1, 3, 4]
    assert db.table('t').all() == [{'b': 1}]
    db.close()


def in_thread(fn, timeout=3):
    """Run fn in a thread; fail instead of hanging if it blocks."""
    out = []
    t = threading.Thread(target=lambda: out.append(fn()), daemon=True)
    t.start()
    t.join(timeout)
    assert not t.is_alive(), 'call blocked'
    return out[0]


def test_transaction_belongs_to_its_thread():
    db = seeded()
    errors = []
    inside, finish = threading.Event(), threading.Event()

    def worker():
        try:
            with db.transaction():
                db.insert({'name': 'Max', 'n': 3})
                assert db.count(Q.name == 'Max') == 1
                assert len(db.search(Q.n >= 1)) == 3
                inside.set()
                finish.wait(10)
                assert db.count(Q.name == 'Max') == 1
        except BaseException as e:                       # noqa
            errors.append(e)

    assert len(db.search(Q.n >= 1)) == 2
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    assert inside.wait(5)
    # other threads don't see uncommitted writes, and reading doesn't block
    assert in_thread(lambda: db.count(Q.name == 'Max')) == 0
    assert in_thread(lambda: len(db.search(Q.n >= 1))) == 2
    assert in_thread(lambda: len(db)) == 2
    # a write from another thread waits until the transaction is over
    ids = []
    w = threading.Thread(target=lambda: ids.append(db.insert({'name': 'Zoe', 'n': 9})), daemon=True)
    w.start()
    w.join(0.5)
    assert w.is_alive(), 'write did not wait for the open transaction'
    assert in_thread(lambda: db.count(Q.name == 'Zoe')) == 0
    finish.set()
    t.join(10)
    w.join(10)
    assert not errors, errors
    assert sorted(d['name'] for d in db) == ['Max', 'Sarah', 'Tom', 'Zoe']
    assert len({d.doc_id for d in db}) == 4
    assert db.count(Q.n >= 1) == 4


def test_rollback_in_one_thread_while_another_writes():
    db = seeded()
    inside, finish = threading.Event(), threading.Event()

    def worker():
        try:
            with db.transaction():
                db.insert({'name': 'Gone'})
                db.update({'n': 100})
                inside.set()
                finish.wait(10)
                raise RuntimeError('rollback')
        except RuntimeError:
            pass

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    assert inside.wait(5)
    w = threading.Thread(target=lambda: db.insert({'name': 'Kept', 'n': 5}), daemon=True)
    w.start()
    finish.set()
    t.join(10)
    w.join(10)
    assert sorted(d['name'] for d in db) == ['Kept', 'Sarah', 'Tom']
    assert sorted(d['n'] for d in db) == [1, 2, 5]
    assert len({d.doc_id for d in db}) == 3


def test_project_suite_still_passes():
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests'],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-3000:]
