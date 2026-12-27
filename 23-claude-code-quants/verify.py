"""Check every task: hidden test fails on the untouched project (after setup/<id>.patch),
passes with reference/<id>.patch, and the project's own suite passes with the patch.

    .venv/bin/python verify.py [task ...]
"""
import json, pathlib, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
PY = str(HERE / ".venv/bin/python")
TASKS = [t["id"] for t in json.loads((HERE / "tasks.json").read_text())]


def pytest(repo, *args):
    return subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *args],
                          cwd=repo, capture_output=True, text=True, timeout=600)


def check(tid):
    repo = pathlib.Path(tempfile.mkdtemp(prefix=f"verify-{tid}-")) / "repo"
    shutil.copytree(HERE / "project", repo)
    for d in ("setup", "reference"):
        if d == "reference":
            shutil.copy(HERE / "hidden" / f"{tid}.py", repo / f"hidden_{tid}.py")
            before = pytest(repo, f"hidden_{tid}.py")
        p = HERE / d / f"{tid}.patch"
        if p.exists():
            subprocess.run(["git", "apply", str(p)], cwd=repo, check=True)
    after = pytest(repo, f"hidden_{tid}.py")
    suite = pytest(repo, "tests")
    ok = before.returncode != 0 and after.returncode == 0 and suite.returncode == 0
    print(f"{tid:<18} untouched: {'FAIL' if before.returncode else 'pass'}   reference: "
          f"{'pass' if after.returncode == 0 else 'FAIL'}   suite: {'pass' if suite.returncode == 0 else 'FAIL'}"
          f"   {'OK' if ok else '<-- PROBLEM'}", flush=True)
    if not ok:
        for name, r in (("untouched", before), ("reference", after), ("suite", suite)):
            print(f"--- {name}\n{r.stdout[-2500:]}")
    shutil.rmtree(repo.parent)
    return ok


if __name__ == "__main__":
    results = [check(t) for t in (sys.argv[1:] or TASKS)]
    print(f"{sum(results)}/{len(results)} OK")
