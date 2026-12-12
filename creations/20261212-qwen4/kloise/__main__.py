"""Allow ``python3 -m kloise``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
