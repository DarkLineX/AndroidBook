# -*- coding: utf-8 -*-
"""把 assets/anim 里已有的动图，按流程图 data-key 回填到各章流程图之后。"""
import glob, io, json, re, sys
sys.path.insert(0, "tools")
import booklib as B

IDX = B.ANIM_INDEX
done = 0
skipped = 0
missing = []

for f in sorted(glob.glob("ch/*.html")):
    s = io.open(f, encoding="utf-8").read()
    if 'class="anim"' in s and False:
        pass
    out = []
    pos = 0
    seen = set()
    changed = False
    for m in re.finditer(r'<figure class="flow" data-key="([^"]+)">.*?</figure>\n', s, re.S):
        key = m.group(1)
        out.append(s[pos:m.end()])
        pos = m.end()
        if key not in IDX:
            missing.append((f, key))
            continue
        # 已经在该流程图后紧跟动图（key 相同）则跳过
        nxt = s[m.end():m.end() + 400]
        if 'class="anim"' in nxt and ('data-key="%s"' % key) in nxt:
            skipped += 1
            continue
        if key in seen:
            skipped += 1
            continue
        out.append(B.anim_block(key))
        seen.add(key)
        done += 1
        changed = True
    out.append(s[pos:])
    if changed:
        io.open(f, "w", encoding="utf-8").write("".join(out))

print("embedded:", done, "skipped:", skipped)
print("no anim asset for keys:", sorted(set(k for _, k in missing)))
