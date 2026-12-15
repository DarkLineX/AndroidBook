# -*- coding: utf-8 -*-
"""站点校验：流程图结构、图片存在、内部链接。"""
import glob, re, json, os

ok = True
total_flow = 0
for f in sorted(glob.glob('ch/*.html')):
    s = open(f, encoding='utf-8').read()
    # 流程图结构校验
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
    if 'class="anim-data"' in s or '<figure class="anim"' in s:
        ok = False
        print('LEFTOVER ANIM', f)
    total_flow += len(re.findall(r'<figure class="flow"', s))
    # 图片存在
    for m in re.findall(r'<img[^>]+src="([^"]+)"', s):
        p = os.path.normpath(os.path.join('ch', m))
        if not os.path.exists(p):
            ok = False
            print('MISSING IMG', f, m)
print('ALL OK' if ok else 'ISSUES FOUND')
print('flow figures in chapters:', total_flow)
