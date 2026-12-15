import sys, os
sys.path.insert(0, "tools")
import booklib as B
parts = B.read_nav_parts()
seen = set(); ded = []
for p in parts:
    h = p["href"].lstrip("./")
    if h in seen: continue
    seen.add(h)
    p["href"] = "./" + h
    p["items"] = [( "./" + ih.lstrip("./"), n, t) for ih, n, t in p["items"]]
    ded.append(p)
print(len(ded), [p["href"] for p in ded])
B.rebuild_nav(ded)
