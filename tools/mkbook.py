# -*- coding: utf-8 -*-
"""MKBook：批量新增章节、部页、导航与分页的统一构建工具。"""
import os, re, html, glob, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib

ROOT = booklib.ROOT


def P(text):
    return "<p>%s</p>\n" % text


def UL(items):
    return "<ul>\n" + "\n".join("<li>%s</li>" % x for x in items) + "\n</ul>\n"


def OL(items):
    return "<ol>\n" + "\n".join("<li>%s</li>" % x for x in items) + "\n</ol>\n"


def TBL(headers, rows):
    return booklib.tbl(headers, rows)


def CODE(title, code):
    return booklib.code_block(title, code)


def NOTE(text, tag="要点"):
    return '<aside class="note"><span class="note-tag">%s</span><div>%s</div></aside>\n' % (tag, text)


def PLAIN(text):
    return '<aside class="plain"><span class="plain-tag">说人话</span><div>\n%s\n</div></aside>\n' % text


def QUOTE(text):
    return "<blockquote>%s</blockquote>\n" % text


def FLOW(key, title, sub, nodes):
    buf = []
    for i, n in enumerate(nodes):
        if i:
            buf.append('    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>')
        buf.append('    <div class="flow-node"><span class="flow-num">%d</span><span class="flow-text">%s</span></div>' % (i + 1, n))
    return '''<figure class="flow" data-key="%s">
  <figcaption class="flow-head">
    <span class="flow-badge">流程图</span>
    <b class="flow-title">%s</b>
    <span class="flow-sub">%s</span>
  </figcaption>
  <div class="flow-body">
%s
  </div>
</figure>
''' % (key, title, sub, "\n".join(buf))


def IMG(path, num, caption):
    return ('<figure>\n<img src="../assets/%s" alt="图 %s" width="1080">\n'
            '<figcaption><b>图 %s</b><span>%s</span></figcaption>\n</figure>\n' % (path, num, num, caption))


REGISTRY = []


def add(file, no, title, en, lead, plain, secs, quiz, closing, desc="", part=""):
    """注册一章并立即写出 HTML（分页稍后由 wire_new_site.py 统一重建）。"""
    body = []
    body.append('<p class="lead">%s</p>\n' % lead)
    body.append(PLAIN(plain))
    for i, (h, blocks) in enumerate(secs, 1):
        body.append('<h2 id="sec-%d">%s.%d %s</h2>\n' % (i, no, i, h))
        for b in blocks:
            body.append(b if b.endswith("\n") else b + "\n")
    n = len(secs) + 1
    body.append('<h2 id="sec-%d">%s.%d 本章自测</h2>\n' % (n, no, n))
    body.append(UL(quiz))
    body.append(NOTE(closing, "要点"))
    page = booklib.chapter_shell(no, title, en, "".join(body), None, None)
    booklib.write_chapter(file, page)
    REGISTRY.append({"file": file, "no": no, "title": title, "desc": desc, "part": part})


def read_index_nav():
    return booklib.read_nav_parts()


def save_index_nav(parts):
    """把 parts 写回 index.html 导航（随后由 rebuild_nav 同步到全站）。"""
    p = os.path.join(ROOT, "index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r'<nav class="toc">.*?</nav>',
               '<nav class="toc">\n' + booklib.nav_html(parts, "./") + '</nav>', s, flags=re.S)
    open(p, "w", encoding="utf-8").write(s)


def pager_rebuild():
    parts = booklib.read_nav_parts()
    flat = []
    for p in parts:
        if p["title"] == "附录":
            continue
        for (ih, num, title) in p["items"]:
            flat.append((ih, num, title))
    for idx, (ih, num, title) in enumerate(flat):
        fn = os.path.join(ROOT, ih)
        if not os.path.exists(fn):
            print("MISSING", fn)
            continue
        s = open(fn, encoding="utf-8").read()
        prev = flat[idx - 1] if idx > 0 else None
        nxt = flat[idx + 1] if idx + 1 < len(flat) else None
        left = '<a href="%s"><span class="dir">上一讲</span>%s %s</a>' % (
            os.path.basename(prev[0]), prev[1], prev[2]) if prev else ""
        right = '<a href="%s" style="text-align:right"><span class="dir">下一讲</span>%s %s</a>' % (
            os.path.basename(nxt[0]), nxt[1], nxt[2]) if nxt else ""
        s = re.sub(r'<div class="pager">.*?</div>', '<div class="pager">%s%s</div>' % (left, right), s, count=1, flags=re.S)
        open(fn, "w", encoding="utf-8").write(s)
    print("pager rebuilt in", len(flat), "chapters")