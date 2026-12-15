# -*- coding: utf-8 -*-
"""把章节里的逐帧动图块统一替换成静态 HTML 流程图。"""
import io, json, os, re, glob, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = json.load(io.open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))

FIG_RE = re.compile(
    r'<figure class="anim" data-delay="\d+" data-n="\d+" data-key="([^"]+)">.*?</figure>\s*'
    r'<script type="application/json" class="anim-data">.*?</script>\n?', re.S)


def flow_html(key):
    meta = INDEX[key]
    labels = meta["labels"]
    n = len(labels)
    nodes = []
    for i, lab in enumerate(labels):
        nodes.append(
            '<div class="flow-node"><span class="flow-num">%d</span>'
            '<span class="flow-text">%s</span></div>' % (i + 1, html.escape(lab)))
        if i < n - 1:
            nodes.append('<div class="flow-arrow" aria-hidden="true"><span>↓</span></div>')
    return (
        '<figure class="flow" data-key="%s">\n'
        '  <figcaption class="flow-head">\n'
        '    <span class="flow-badge">流程图</span>\n'
        '    <b class="flow-title">%s</b>\n'
        '    <span class="flow-sub">%s</span>\n'
        '  </figcaption>\n'
        '  <div class="flow-body">\n    %s\n  </div>\n'
        '</figure>\n' % (key, html.escape(meta["title"]), html.escape(meta["sub"]), "\n    ".join(nodes)))


def main():
    total = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "ch", "*.html"))):
        s = io.open(f, encoding="utf-8").read()
        def rep(m):
            return flow_html(m.group(1))
        s2, cnt = FIG_RE.subn(rep, s)
        if cnt:
            io.open(f, "w", encoding="utf-8").write(s2)
            total += cnt
            print(os.path.basename(f), cnt)
    print("replaced", total)


if __name__ == "__main__":
    main()
