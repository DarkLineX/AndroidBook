# -*- coding: utf-8 -*-
import re, glob, io, os
rows = []
for p in sorted(glob.glob('ch/*.html')):
    s = io.open(p, encoding='utf-8').read()
    n = len(re.findall(r'[\u4e00-\u9fff]', re.sub(r'<[^>]+>', '', s)))
    rows.append((n, os.path.basename(p)))
rows.sort()
for n, f in rows[:30]:
    print(n, f)
print('---')
for n, f in rows[-5:]:
    print(n, f)
