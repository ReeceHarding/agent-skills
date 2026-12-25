#!/usr/bin/env python3
"""Entry point for every reread-gate hook: reads one hook event as JSON on stdin."""
import sys

from reread_gate.hook import main

if __name__ == "__main__":
    sys.exit(main())
