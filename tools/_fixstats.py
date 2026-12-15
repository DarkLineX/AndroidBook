# -*- coding: utf-8 -*-
import io, re, glob
ch = sorted(glob.glob("ch/*.html"))
h = io.open("index.html", encoding="utf-8").read()
plain = flow = anim = 0
for p in ch:
    s = io.open(p, encoding="utf-8").read()
    plain += len(re.findall(r"<figure>", s))
    flow += len(re.findall(r'<figure class="flow"', s))
    anim += len(re.findall(r'<figure class="anim"', s))
parts = len(re.findall(r'<a class="part"', h))
chapters = len(re.findall(r'<a class="item"', h))
vals = {"讲正文": chapters, "个部分": parts, "幅原理图": plain,
        "幅流程图": flow, "组动图演示": anim}
def rep(m):
    n, lab = m.group(1), m.group(2)
    if lab in vals:
        return '<div class="stat"><b>%d</b><span>%s</span></div>' % (vals[lab], lab)
    return m.group(0)
h2, cnt = re.subn(r'<div class="stat"><b>(\d+)</b><span>([^<]*)</span></div>', rep, h)
io.open("index.html", "w", encoding="utf-8").write(h2)
print("stats:", chapters, "chapters /", parts, "parts /", plain, "figs /", flow, "flows /", anim, "anims")
print("replaced blocks:", cnt)
