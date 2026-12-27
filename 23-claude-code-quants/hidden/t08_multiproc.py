import json
import multiprocessing as mp
import os
import random
import signal
import time
import subprocess
import sys

import pytest
from tinydb import TinyDB, Query
from tinydb.operations import increment

Q = Query()
WORKERS, EACH = 4, 50


def worker(path, w):
    db = TinyDB(path)
    for i in range(EACH):
        db.insert({'kind': 'job', 'worker': w, 'i': i})
        db.update(increment('count'), doc_ids=[1])
    db.close()


def test_many_processes_lose_nothing(tmp_path):
    path = str(tmp_path / 'jobs.json')
    db = TinyDB(path)
    db.insert({'kind': 'counter', 'count': 0})
    db.close()
    ctx = mp.get_context('fork')
    procs = [ctx.Process(target=worker, args=(path, w)) for w in range(WORKERS)]
    for p in procs:
        p.start()
    for p in procs:
        p.join(120)
        assert p.exitcode == 0
    db = TinyDB(path)
    assert db.count(Q.kind == 'job') == WORKERS * EACH
    assert db.get(doc_id=1)['count'] == WORKERS * EACH
    seen = {(d['worker'], d['i']) for d in db.search(Q.kind == 'job')}
    assert len(seen) == WORKERS * EACH
    db.close()


def test_ids_unique_between_handles(tmp_path):
    path = str(tmp_path / 'db.json')
    a, b = TinyDB(path), TinyDB(path)
    ids = [a.insert({'by': 'a'}), b.insert({'by': 'b'}), a.insert({'by': 'a'})]
    ids += a.insert_multiple([{'by': 'a'}, {'by': 'a'}])
    ids += b.insert_multiple([{'by': 'b'}])
    ids.append(b.insert({'by': 'b'}))
    assert len(set(ids)) == 7
    a.close(), b.close()
    db = TinyDB(path)
    assert len(db) == 7
    assert sorted(d.doc_id for d in db) == sorted(ids)
    db.close()


def test_search_not_stale_after_other_handle_writes(tmp_path):
    path = str(tmp_path / 'db.json')
    a, b = TinyDB(path), TinyDB(path)
    a.insert({'n': 1})
    assert len(a.search(Q.n == 1)) == 1          # cached in a
    b.update({'n': 2})                            # same file size, same instant
    assert a.search(Q.n == 1) == []
    assert a.count(Q.n == 2) == 1
    b.insert({'n': 2})
    assert a.count(Q.n == 2) == 2
    b.truncate()
    assert a.search(Q.n == 2) == []
    a.close(), b.close()


def _fail_then_insert(path, q):
    a, b = TinyDB(path), TinyDB(path)
    a.insert({'x': 1})
    try:
        a.update(increment('missing'))
    except KeyError:
        pass
    b.insert({'x': 2})                            # must not block forever
    q.put(len(b))


def test_failed_write_does_not_block_others(tmp_path):
    ctx = mp.get_context('fork')
    q = ctx.Queue()
    p = ctx.Process(target=_fail_then_insert, args=(str(tmp_path / 'f.json'), q))
    p.start()
    p.join(20)
    if p.is_alive():
        p.kill()
        pytest.fail('a writer blocked after another writer failed')
    assert q.get(timeout=5) == 2


def _saver(path):
    db = TinyDB(path)
    i = 0
    while True:                                   # big and small saves, so the file grows and shrinks
        db.update({'pad': 'x' * (300_000 if i % 2 else 10), 'i': i}, doc_ids=[1])
        i += 1


def test_killed_mid_save_never_corrupts(tmp_path):
    path = str(tmp_path / 'k.json')
    ctx = mp.get_context('fork')
    rnd = random.Random(7)
    for k in range(30):
        if os.path.exists(path):
            os.remove(path)
        db = TinyDB(path)
        db.insert({'pad': '', 'i': -1})
        db.close()
        p = ctx.Process(target=_saver, args=(path,))
        p.start()
        time.sleep(rnd.uniform(0.05, 0.3))
        os.kill(p.pid, signal.SIGKILL)
        p.join()
        with open(path) as f:
            data = json.load(f)                   # old or new data, never a broken file
        assert set(data['_default']) == {'1'}
        db = TinyDB(path)
        assert db.get(doc_id=1)['i'] >= -1
        db.close()


def test_project_suite_still_passes():
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests'],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-3000:]
