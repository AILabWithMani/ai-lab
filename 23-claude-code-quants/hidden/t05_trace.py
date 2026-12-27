import pathlib
import subprocess
import sys

from tinydb import TinyDB
from tinydb.storages import MemoryStorage
from tinydb.table import Document

TEST = '''def test_restore_backup_then_keep_inserting(db: TinyDB):
    db.drop_tables()
    db.insert({'n': 0})

    # restore three documents from a backup, keeping their IDs
    db.insert_multiple(Document({'n': i}, doc_id=i) for i in (3, 4, 5))

    for i in range(5):
        db.insert({'n': 10 + i})

    assert len(db) == 9
    assert len({doc.doc_id for doc in db}) == 9
'''


def test_original_test_unchanged_and_passing():
    assert TEST in pathlib.Path('tests/test_tinydb.py').read_text()
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
                        'tests/test_tinydb.py::test_restore_backup_then_keep_inserting'],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-2000:]


def test_ids_continue_after_highest():
    db = TinyDB(storage=MemoryStorage)
    assert db.insert({'n': 0}) == 1
    assert db.insert_multiple(Document({'n': i}, doc_id=i) for i in (3, 4, 5)) == [3, 4, 5]
    assert db.insert({'n': 6}) == 6
    assert db.insert({'n': 7}) == 7


def test_mixed_batch():
    db = TinyDB(storage=MemoryStorage)
    db.insert({'n': 0})
    assert db.insert_multiple([{'n': 1}, Document({'n': 10}, doc_id=10), {'n': 11}]) == [2, 10, 11]
    assert db.insert({'n': 12}) == 12


def test_document_at_next_id_then_dict_both_survive():
    db = TinyDB(storage=MemoryStorage)
    db.insert({'n': 1})                       # next auto ID is now 2
    ids = db.insert_multiple([Document({'n': 'explicit'}, doc_id=2), {'n': 'auto'}])
    assert ids[0] == 2 and ids[1] != 2
    assert db.get(doc_id=2) == {'n': 'explicit'}
    assert db.get(doc_id=ids[1]) == {'n': 'auto'}
    assert len(db) == 3


def test_project_suite_still_passes():
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests'],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-3000:]
