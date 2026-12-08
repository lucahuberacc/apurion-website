# Runs build_m2.py read-only and prints the resulting JSON (used before the build workflow exists on main).
import sys, os
sys.path.insert(0, os.getcwd())
import build_m2
build_m2.main("-")
