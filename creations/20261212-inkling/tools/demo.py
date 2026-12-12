"""Demo: seal a capsule, list it, open it after unlock."""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inkling.store import create_capsule, load_key, list_capsules, load_capsule
from inkling.capsule import _now

def main():
    tmp = Path("/tmp/inkling-demo-demo")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)

    future = (_now() + timedelta(days=30)).isoformat()
    c = create_capsule("note to myself", "this is a letter", future, tmp)
    print(f"sealed capsule {c.id}")
    print(f"  title:     {c.title}")
    print(f"  unlocks:   {c.unlock_at}")
    print(f"  file:      {tmp / 'capsules' / (c.id + '.json')}")

    key = load_key(tmp)
    c2 = load_capsule(tmp / "capsules" / f"{c.id}.json", key)
    print(f"\nread before unlock:")
    try:
        c2.read()
    except PermissionError as e:
        print(f"  {e}")

    past = (_now() - timedelta(days=1)).isoformat()
    c3 = create_capsule("note to myself", "this is a letter", past, tmp)
    c4 = load_capsule(tmp / "capsules" / f"{c3.id}.json", key)
    print(f"\nread after unlock:")
    print(f"  {c4.read()}")

    shutil.rmtree(tmp)

if __name__ == "__main__":
    main()
