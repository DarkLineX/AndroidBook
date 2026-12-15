# -*- coding: utf-8 -*-
"""站点校验：流程图结构、动图完整性、图片存在。"""
import glob, re, json, os

ok = True
total_flow = 0
total_anim = 0
ANIM_INDEX = json.load(open('assets/anim/index.json', encoding='utf-8'))

for f in sorted(glob.glob('ch/*.html')):
    s = open(f, encoding='utf-8').read()
    for m in re.finditer(r'<figure class="flow" data-key="([^"]+)">(.*?)</figure>', s, re.S):
        key, inner = m.group(1), m.group(2)
        nodes = re.findall(r'<div class="flow-node">', inner)
        arrows = re.findall(r'<div class="flow-arrow"', inner)
        if len(nodes) < 2:
            ok = False
            print('BAD FLOW NODES', f, key, len(nodes))
        if len(arrows) != max(0, len(nodes) - 1):
            ok = False
            print('BAD FLOW ARROWS', f, key, len(nodes), len(arrows))
    total_flow += len(re.findall(r'<figure class="flow"', s))

    for m in re.finditer(r'<figure class="anim" data-delay="(\d+)" data-n="(\d+)" data-key="([^"]+)">(.*?)</figure>', s, re.S):
        delay, n, key, inner = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
        total_anim += 1
        meta = ANIM_INDEX.get(key)
        if not meta:
            ok = False
            print('ANIM KEY MISSING', f, key)
            continue
        if len(meta['labels']) != n:
            ok = False
            print('ANIM N MISMATCH', f, key, n, len(meta['labels']))
        for i in range(n):
            if not os.path.exists('assets/anim/%s/f%02d.png' % (key, i)):
                ok = False
                print('ANIM FRAME MISSING', key, i)
        if not os.path.exists('assets/anim/%s.gif' % key):
            ok = False
            print('ANIM GIF MISSING', key)
        if 'anim-data' not in s[m.end():m.end() + 2000]:
            ok = False
            print('ANIM DATA MISSING', f, key)
        if not re.search(r'<button type="button" data-i="%d">' % (n - 1), inner):
            ok = False
            print('ANIM STEP BTN MISSING', f, key)
        if len(re.findall(r'<button type="button" data-i="\d+">', inner)) != n:
            ok = False
            print('ANIM STEP COUNT MISMATCH', f, key)

    for m in re.findall(r'<img[^>]+src="([^"]+)"', s):
        p = os.path.normpath(os.path.join('ch', m))
        if not os.path.exists(p):
            ok = False
            print('MISSING IMG', f, m)

print('ALL OK' if ok else 'ISSUES FOUND')
print('flow figures in chapters:', total_flow)
print('anim figures in chapters:', total_anim)
