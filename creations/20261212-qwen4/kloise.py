#!/usr/bin/env python3
"""kloise - run the printing press from a shell.

    ./kloise.py press "grace" --size 90 --out grace.png

Exists so the tool is runnable from a checkout without installing anything.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kloise.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
