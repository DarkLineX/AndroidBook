# -*- coding: utf-8 -*-
"""进阶章节写作辅助：与全书章节页结构保持一致。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib


def P(t):
    return "<p>%s</p>\n" % t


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
    return booklib.plain(text)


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


def chapter(file, no, title, en, lead, plain, secs, quiz, closing, flow=None):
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
    if flow:
        body.append(FLOW(flow[0], flow[1], flow[2], flow[3]))
    body.append(NOTE(closing, "要点"))
    page = booklib.chapter_shell(no, title, en, "".join(body), None, None)
    booklib.write_chapter(file, page)