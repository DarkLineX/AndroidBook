# -*- coding: utf-8 -*-
import io, re, sys
for p in sys.argv[1:]:
    s = io.open(p, encoding='utf-8').read()
    print('==', p, len(s))
    for m in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', s):
        print('  ', m.group(1), m.group(2))
