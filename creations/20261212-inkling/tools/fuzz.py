"""Fuzz: create many capsules with random dates, assert state + round-trip."""
import random
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inkling.store import create_capsule, load_key, list_capsules, load_capsule
from inkling.capsule import _now

def main():
    random.seed(0)
    tmp = Path("/tmp/inkling-fuzz")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for i in range(200):
        days = random.randint(-5, 365)
        unlock = (_now() + timedelta(days=days)).isoformat()
        letter = f"letter {i} " + "x" * random.randint(0, 500)
        c = create_capsule(f"t{i}", letter, unlock, tmp)
        key = load_key(tmp)
        c2 = load_capsule(tmp / "capsules" / f"{c.id}.json", key)
        assert c2.id == c.id
        assert c2.title == c.title
        assert c2.unlock_at == c.unlock_at
        if days >= 0:
            assert not c2.is_open()
            try:
                c2.read()
                raise AssertionError("should be sealed")
            except PermissionError:
                pass
        else:
            assert c2.is_open()
            assert c2.read() == letter
    print("fuzz: 200 capsules, all invariants held")

if __name__ == "__main__":
    main()
