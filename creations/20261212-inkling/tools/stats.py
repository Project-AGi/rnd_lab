"""Stats: count capsules, open/sealed, total letters."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inkling.store import default_dir, load_key, list_capsules, load_capsule
from inkling.capsule import _now

def main():
    root = default_dir()
    key = load_key(root)
    now = _now()
    paths = list_capsules(root)
    open_n = sealed_n = 0
    for p in paths:
        c = load_capsule(p, key)
        if c.is_open(now):
            open_n += 1
        else:
            sealed_n += 1
    print(f"capsules: {len(paths)}  open: {open_n}  sealed: {sealed_n}")

if __name__ == "__main__":
    main()
