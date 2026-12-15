# -*- coding: utf-8 -*-
"""全书站点公共工具：导航重建、章节页拼装、动图/代码/图块。"""
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM_INDEX = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))


def anim_block(key, prefix="../"):
    meta = ANIM_INDEX[key]
    labels = meta["labels"]
    n = len(labels)
    steps = "\n".join(
        '    <button type="button" data-i="%d">%d. %s</button>' % (i, i + 1, html.escape(l))
        for i, l in enumerate(labels)
    )
    data_json = json.dumps(labels, ensure_ascii=False)
    return f'''<figure class="anim" data-delay="{meta.get("delay", 820)}" data-n="{n}" data-key="{key}">
  <div class="anim-head">
    <span class="anim-badge">动图演示</span>
    <span class="anim-title">{html.escape(meta["title"])}</span>
  </div>
  <p class="anim-sub">{html.escape(meta["sub"])}</p>
  <div class="anim-stage">
    <img class="anim-frame" src="{prefix}assets/anim/{key}/f00.png" alt="{html.escape(meta["title"])} 第 1 帧" width="1000">
    <button class="anim-big" type="button" aria-label="播放">▶</button>
  </div>
  <div class="anim-bar">
    <button class="anim-play" type="button">▶ 播放</button>
    <button class="anim-prev" type="button" title="上一帧">‹</button>
    <div class="anim-track"><div class="anim-fill"></div></div>
    <button class="anim-next" type="button" title="下一帧">›</button>
    <span class="anim-count">1 / {n}</span>
  </div>
  <div class="anim-caption"><b>第 1 步</b><span>{html.escape(labels[0])}</span></div>
  <div class="anim-steps">
{steps}
  </div>
  <noscript><p>动图需要 JavaScript；也可查看 <a href="{prefix}assets/anim/{key}.gif">GIF 自动播放版</a>。</p></noscript>
</figure>
<script type="application/json" class="anim-data">{data_json}</script>
'''


def code_block(title, code):
    esc = html.escape(code)
    t = '<div class="code-title">%s</div>\n' % html.escape(title) if title else ''
    return ('<div class="code">\n%s<pre><code>%s</code></pre>\n'
            '<button class="copy" type="button">复制</button>\n</div>\n' % (t, esc))


def fig(path, num, caption, alt=None):
    alt = alt or ("图 " + num)
    return ('<figure>\n<img src="../assets/%s" alt="%s" width="1080">\n'
            '<figcaption><b>图 %s</b><span>%s</span></figcaption>\n</figure>\n'
            % (path, html.escape(alt), num, caption))


def plain(text):
    return '<aside class="plain"><span class="plain-tag">说人话</span><div>\n%s\n</div></aside>\n' % text


def note(text):
    return '<aside class="note"><span class="note-tag">要点</span><div>%s</div></aside>\n' % text


def tbl(headers, rows):
    th = "".join("<th>%s</th>" % h for h in headers)
    trs = "".join("<tr>" + "".join("<td>%s</td>" % c for c in r) + "</tr>\n" for r in rows)
    return '<div class="tbl"><table>\n<thead><tr>%s</tr></thead><tbody>\n%s</tbody></table></div>\n' % (th, trs)


# ── 导航数据 ──────────────────────────────────────────────
def read_nav_parts():
    """从 index.html 现有导航解析出 部 → 章节 的列表。"""
    s = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    nav = re.search(r'<nav class="toc">(.*?)</nav>', s, re.S).group(1)
    parts = []
    cur = None
    for m in re.finditer(r'<a class="(part|item)" href="([^"]+)">(.*?)</a>', nav):
        kind, href, inner = m.group(1), m.group(2), m.group(3)
        if kind == "part":
            cur = {"href": href, "title": re.sub(r"<[^>]+>", "", inner).strip(), "items": []}
            parts.append(cur)
        else:
            num = re.search(r'<span class="num">(.*?)</span>', inner)
            title = re.sub(r'<span class="num">.*?</span>', "", inner).strip()
            cur["items"].append((href, num.group(1) if num else "", re.sub(r"<[^>]+>", "", title).strip()))
    return parts


def nav_html(parts, prefix):
    out = []
    def _fix(h):
        h = h[2:] if h.startswith("./") else h
        return prefix + h
    for p in parts:
        href = _fix(p["href"])
        out.append('<a class="part" href="%s">%s</a>' % (href, p["title"]))
        for (ih, num, title) in p["items"]:
            out.append('<a class="item" href="%s"><span class="num">%s</span>%s</a>' % (_fix(ih), num, title))
    return "\n".join(out) + "\n"


def rebuild_nav(parts):
    """把新的导航写进所有页面（index / ch / part）。"""
    targets = [os.path.join(ROOT, "index.html")]
    for d in ("ch", "part"):
        dd = os.path.join(ROOT, d)
        targets += [os.path.join(dd, f) for f in os.listdir(dd) if f.endswith(".html")]
    n = 0
    for p in targets:
        s = open(p, encoding="utf-8").read()
        if '<nav class="toc">' not in s:
            continue
        prefix = "./" if p.endswith("index.html") else "../"
        s = re.sub(r'<nav class="toc">.*?</nav>',
                   '<nav class="toc">\n' + nav_html(parts, prefix) + '</nav>', s, flags=re.S)
        open(p, "w", encoding="utf-8").write(s)
        n += 1
    print("nav rebuilt in", n, "pages")


def chapter_shell(no, title, en, body, prev, nxt):
    """prev/nxt = (href, label) 或 None。"""
    tpl = open(os.path.join(ROOT, "ch", "u01-unicorn.html"), encoding="utf-8").read()
    head = tpl[:tpl.index('<main class="content">')]
    head = head.replace('<title>U01 Unicorn 与 unidbg：把 so 放进沙盒里跑</title>',
                        '<title>%s %s</title>' % (no, html.escape(title)))
    def pager_link(side, item, align):
        if not item:
            return ""
        href, label = item
        if align:
            return '<a href="%s" style="text-align:right"><span class="dir">%s</span>%s</a>' % (href, side, label)
        return '<a href="%s"><span class="dir">%s</span>%s</a>' % (href, side, label)
    pager = '<div class="pager">%s%s</div>' % (pager_link("上一讲", prev, False), pager_link("下一讲", nxt, True))
    art = ('<article class="chapter">\n'
           '<div class="ch-head"><span class="ch-no">%s</span><h1>%s</h1><p class="ch-en">%s</p></div>\n'
           % (no, html.escape(title), en))
    art += body.strip() + "\n</article>\n"
    tail = '\n</main>\n<script src="../app.js"></script>\n</body>\n</html>\n'
    return head + '<main class="content">\n' + art + pager + tail


def write_chapter(filename, html_text):
    p = os.path.join(ROOT, "ch", filename)
    open(p, "w", encoding="utf-8").write(html_text)
    print("wrote ch/" + filename, len(html_text))
