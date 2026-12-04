#!/usr/bin/env python3
"""Rebuild the persistent Relate store from data/seed.json.

    python seed.py
    python -m orderweave.seed --rebuild
"""

from orderweave.seed import main

if __name__ == "__main__":
    raise SystemExit(main())
