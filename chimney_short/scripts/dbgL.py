import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from chars import *
reset()
for mk in (make_jesse, lambda: make_mr("cop1", "C1")):
    c = mk(); print("LIMITS", c.name, c.limits)
