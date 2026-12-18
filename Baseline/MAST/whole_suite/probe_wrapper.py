import faulthandler
import os
import runpy
import sys
import traceback

faulthandler.enable(all_threads=True)

_orig_exit = sys.exit


def _traced_exit(code=0):
    print(f"\n[wrapper] sys.exit({code!r}) called from:", file=sys.stderr, flush=True)
    traceback.print_stack(file=sys.stderr)
    _orig_exit(code)


sys.exit = _traced_exit

try:
    sys.argv = ["run_dataset_v9.py"] + sys.argv[1:]
    runpy.run_path("run_dataset_v9.py", run_name="__main__")
except SystemExit as e:
    print(f"\n[wrapper] SystemExit {e!r} propagated", file=sys.stderr, flush=True)
    traceback.print_stack(file=sys.stderr)
    raise
except BaseException:
    print("\n[wrapper] uncaught BaseException:", file=sys.stderr, flush=True)
    traceback.print_exc(file=sys.stderr)
    raise
finally:
    print("[wrapper] end", file=sys.stderr, flush=True)
