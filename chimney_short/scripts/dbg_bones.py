import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from chars import *
reset(); c = make_jesse()
names = [b.name for b in c.arm.pose.bones]; print(len(names)); print([n for n in names if "ips" in n or "Head" in n or "RightHand" in n][:20])
T = mocap.Target(c.arm); print({k: T.arm.pose.bones[v].name if isinstance(v,int) else v for k, v in list(T.map.items())[:6]} if hasattr(T,'arm') else list(T.map.items())[:6])
