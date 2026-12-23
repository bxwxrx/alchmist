"""Runner stdlib: python3 tests/run_tests.py (pytest também funciona)."""
import inspect
import sys
import tempfile
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import test_alchmist as t
import test_audit_fixes as f
import test_engine as e
import test_gold as g
import test_sem_corte as sc

passed = failed = 0
for name, fn in sorted({**vars(t), **vars(g), **vars(e), **vars(f), **vars(sc)}.items()):
    if not name.startswith("test_") or not callable(fn):
        continue
    try:
        if "tmp_path" in inspect.signature(fn).parameters:
            with tempfile.TemporaryDirectory() as d:
                fn(Path(d))
        else:
            fn()
        passed += 1
        print(f"PASS {name}")
    except Exception:
        failed += 1
        print(f"FAIL {name}")
        traceback.print_exc()
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
