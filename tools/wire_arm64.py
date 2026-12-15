# -*- coding: utf-8 -*-
"""接入第十二部 ARM64 汇编：导航、pager、首页统计与卡片。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B

ROOT = B.ROOT


def read(fn):
    return open(os.path.join(ROOT, fn), encoding="utf-8").read()


def write(fn, s):
    open(os.path.join(ROOT, fn), "w", encoding="utf-8").write(s)


def chapter_title(fn):
    s = read("ch/" + fn)
    return re.search(r'<h1>(.*?)</h1>', s, re.S).group(1).strip()


def main():
    s = read("tools/add_chapter_arm64.py")
    i = s.index("ORDER = [")
    j = s.index("]\n", i)
    order = re.findall(r'\("([^"]+)",\s*"([^"]+)",\s*"([^"]+)"\)', s[i:j])
    parts = B.read_nav_parts()
    new_part = {"href": "./part/12-arm64.html", "title": "第十二部 · ARM64 汇编",
                "items": [("./ch/" + fn, no, t) for fn, no, t in order]}
    idx = next(i for i, p in enumerate(parts) if "99-appendix" in p["href"])
    parts = [p for p in parts if "12-arm64" not in p["href"]]
    idx = next(i for i, p in enumerate(parts) if "99-appendix" in p["href"])
    parts[idx:idx] = [new_part]
    B.rebuild_nav(parts)

    def set_pager(fn, prev=None, nxt=None):
        p = os.path.join(ROOT, "ch", fn)
        s = open(p, encoding="utf-8").read()
        m = re.search(r'<div class="pager">(.*?)</div>', s, re.S)
        if not m:
            print("no pager", fn); return
        cur = m.group(1)
        if prev is not None:
            cur = re.sub(r'<a href="[^"]+"( style="text-align:right")?><span class="dir">上一讲</span>.*?</a>',
                         '<a href="%s"><span class="dir">上一讲</span>%s</a>' % prev, cur, count=1)
        if nxt is not None:
            cur = re.sub(r'<a href="[^"]+"( style="text-align:right")?><span class="dir">下一讲</span>.*?</a>',
                         '<a href="%s" style="text-align:right"><span class="dir">下一讲</span>%s</a>' % nxt, cur, count=1)
        s = s[:m.start(1)] + cur + s[m.end(1):]
        open(p, "w", encoding="utf-8").write(s)
        print("pager", fn)

    # 链内 pager
    for k, (fn, no, _) in enumerate(order):
        prev = None
        nxt = None
        if k > 0:
            pfn, pno, _ = order[k - 1]
            prev = (pfn, "%s %s" % (pno, chapter_title(pfn)))
        if k < len(order) - 1:
            nfn, nno, _ = order[k + 1]
            nxt = (nfn, "%s %s" % (nno, chapter_title(nfn)))
        set_pager(fn, prev=prev, nxt=nxt)

    # 首页统计与卡片
    s = read("index.html")
    s = s.replace("<b>86</b><span>讲正文", "<b>94</b><span>讲正文")
    s = s.replace("<b>11</b><span>个部分", "<b>12</b><span>个部分")
    s = s.replace("<b>77</b><span>幅原理图", "<b>83</b><span>幅原理图")
    s = s.replace("<b>87</b><span>幅流程图", "<b>97</b><span>幅流程图")
    if "part/12-arm64.html" not in s.split("</nav>")[0]:
        pass
    if 'href="./part/12-arm64.html"' not in s:
        add = ('\n<a class="card" href="./part/12-arm64.html"><span class="k" style="background:#0ea5e9">AR</span>'
               '<h3>第十二部 · ARM64 汇编</h3><p>从 31 个寄存器、寻址与条件码，到分支栈帧、svc 系统调用、NEON 与算法识别，'
               '再到读汇编的套路与动态验证：把 so 反汇编从“看不懂”变成“有章法”。</p></a>\n')
        m = re.search(r'(<div class="cards">.*?)(</div>)', s, re.S)
        if m:
            s = s[:m.end(1)] + add + s[m.end(1):]
            print("card added")
    write("index.html", s)
    print("done")


if __name__ == "__main__":
    main()
