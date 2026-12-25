#!/usr/bin/env python3
"""Old location, kept so settings.json entries written before the move keep working."""
import os
import runpy
import sys

SKILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills", "reread-gate")
sys.path.insert(0, SKILL)
runpy.run_path(os.path.join(SKILL, "reread.py"), run_name="__main__")
