# -*- coding: utf-8 -*-
"""图稿 DSL：用少量代码写出真正的矢量 SVG 原理图（文字为 <text>，放大不糊）。

统一风格：白底、灰阶、圆角卡片、细线箭头、底部注释带。
"""
import os
import math
from xml.sax.saxutils import escape

from PIL import ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets')
FB = r"C:\Windows\Fonts\msyhbd.ttc"
FR = r"C:\Windows\Fonts\msyh.ttc"

INK = '#1a1a1a'
DEEP = '#000000'
MUTED = '#6b6b6b'
SOFT = '#8a8a8a'
LINE = '#d8d8d8'
CARD = '#f8f8f8'
CARD2 = '#efefef'
BAND = '#f4f4f4'
WHITE = '#ffffff'

_fonts = {}


def _font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FB if bold else FR, int(round(size)))
    return _fonts[key]


def measure(text, size, bold=False):
    return _font(size, bold).getlength(text)


def wrap(text, size, maxw, bold=False):
    """按宽度折行；遇到英文单词优先在空格处断开，避免把单词劈成两半。"""
    lines, cur = [], ''
    for ch in text:
        if ch == '\n':
            lines.append(cur); cur = ''; continue
        t = cur + ch
        if measure(t, size, bold) > maxw and cur:
            # 英文/数字串：回退到最后一个空格
            if ch.isalnum() and ch.isascii() and ' ' in cur.strip():
                idx = cur.rstrip().rfind(' ')
                if idx > 0:
                    lines.append(cur[:idx].rstrip())
                    cur = cur[idx + 1:] + ch
                    continue
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


class Fig:
    def __init__(self, title, sub='', w=1080, h=None):
        self.w = w
        self.h = h
        self.maxy = 0
        self.items = []
        size = 33
        if title:
            while size > 20 and measure(title, size, True) > w - 72:
                size -= 1
            self.text(36, 24, title, size, bold=True, fill=INK)
        if sub:
            ssize = 17
            while ssize > 12 and measure(sub, ssize) > w - 72:
                ssize -= 0.5
            self.text(36, 72 + (33 - size) * 0.6, sub, ssize, fill=MUTED)
        self.items.append('<line x1="36" y1="104" x2="%d" y2="104" stroke="%s" stroke-width="1"/>'
                          % (w - 36, LINE))
        self.y = 128

    # ── 基础图元 ──
    def text(self, x, y, s, size=14, bold=False, fill=INK, anchor='start'):
        """y 为文字顶部坐标。"""
        size = float(size)
        f = _font(size, bold)
        ascent, _ = f.getmetrics()
        self.items.append(
            '<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="%s" fill="%s" '
            'text-anchor="%s" font-family="Microsoft YaHei,PingFang SC,Noto Sans CJK SC,sans-serif">%s</text>'
            % (x, y + ascent, size, '700' if bold else '400', fill, anchor, escape(str(s))))
        self.maxy = max(self.maxy, y + size * 1.55)

    def box(self, x, y, w, h, fill=WHITE, stroke=LINE, sw=1, r=10):
        self.items.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" '
                          'fill="%s" stroke="%s" stroke-width="%s"/>'
                          % (x, y, w, h, r, fill, stroke, sw))
        self.maxy = max(self.maxy, y + h)

    def top_rect(self, x, y, w, h, r=10, fill=CARD2, stroke=LINE, sw=1):
        """只有上方两角是圆角的色块（用在栏目标题条）。"""
        d = ('M%.1f,%.1f H%.1f A%s,%s 0 0 1 %.1f,%.1f V%.1f H%.1f V%.1f A%s,%s 0 0 1 %.1f,%.1f Z'
             % (x + r, y, x + w - r, r, r, x + w, y + r, y + h, x, y + r, r, r, x + r, y))
        self.items.append('<path d="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (d, fill, stroke, sw))

    def line(self, x1, y1, x2, y2, color=LINE, width=1, dash=None):
        d = ' stroke-dasharray="%s"' % dash if dash else ''
        self.items.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                          'stroke-width="%s"%s/>' % (x1, y1, x2, y2, color, width, d))

    def arrow(self, x1, y1, x2, y2, color='#9a9a9a', width=1.6):
        self.line(x1, y1, x2, y2, color=color, width=width)
        ang = math.atan2(y2 - y1, x2 - x1)
        L = 9
        pts = ['%.1f,%.1f' % (x2 - L * math.cos(ang + da), y2 - L * math.sin(ang + da))
               for da in (0.45, -0.45)]
        self.items.append('<polygon points="%.1f,%.1f %s" fill="%s"/>'
                          % (x2, y2, ' '.join(pts), color))

    # ── 组合件 ──
    def card(self, x, y, w, h, title, desc='', num=None, accent=INK, bg=WHITE, sw=1.4,
             title_size=16, desc_size=13.5):
        self.box(x, y, w, h, fill=bg, stroke=accent, sw=sw)
        tx = x + 14
        if num is not None:
            self.text(x + 14, y + 12, num, 15, bold=True, fill=accent)
            tx = x + 40
        self.text(tx, y + 11, title, title_size, bold=True, fill=INK)
        if desc:
            dy = y + 40
            for ln in wrap(desc, desc_size, w - 28):
                if dy + 19 > y + h - 6:
                    break
                self.text(x + 14, dy, ln, desc_size, fill='#555555')
                dy += 20

    def band(self, y, text, x0=36, x1=None, size=15, fill=BAND, stroke=LINE, color='#333333'):
        x1 = x1 or self.w - 36
        lines = wrap(text, size, x1 - x0 - 32)
        h = len(lines) * 24 + 18
        self.box(x0, y, x1 - x0, h, fill=fill, stroke=stroke, sw=1, r=8)
        ty = y + 9
        for ln in lines:
            self.text(x0 + 16, ty, ln, size, fill=color)
            ty += 24
        return y + h

    def section(self, x, y, s, size=17):
        self.text(x, y, s, size, bold=True, fill=INK)

    def chain(self, y, items, h=150, gap=16, x0=36, x1=None):
        """横向流程：卡片 + 箭头。items: [(title, desc, num)]"""
        x1 = x1 or self.w - 36
        n = len(items)
        w = (x1 - x0 - gap * (n - 1)) / n
        for i, item in enumerate(items):
            title, desc = item[0], item[1]
            num = item[2] if len(item) > 2 else None
            x = x0 + i * (w + gap)
            self.card(x, y, w, h, title, desc, num=num, accent=INK,
                      bg=WHITE if i % 2 == 0 else CARD)
            if i < n - 1:
                self.arrow(x + w + 3, y + h / 2, x + w + gap - 3, y + h / 2)
        return y + h

    def row(self, y, items, h=120, gap=16, x0=36, x1=None):
        x1 = x1 or self.w - 36
        n = len(items)
        w = (x1 - x0 - gap * (n - 1)) / n
        for i, (title, desc) in enumerate(items):
            x = x0 + i * (w + gap)
            self.card(x, y, w, h, title, desc, accent=LINE,
                      bg=WHITE if i % 2 == 0 else CARD, sw=1)
        return y + h

    def column(self, x, y, w, head, sub, items, tail=None, pad=14):
        """竖排栏目：灰底标题条 + 编号条目 + 可选尾部（如“产出/自测”）。"""
        head_h = 52
        blocks = []
        cy = y + head_h + 10
        for i, it in enumerate(items, 1):
            lines = wrap(it, 13, w - 2 * pad - 24)
            blocks.append(('num', str(i), cy))
            for j, ln in enumerate(lines):
                blocks.append(('text', ln, cy + j * 19))
            cy += max(20, len(lines) * 19) + 10
        if tail:
            for label, txt in tail:
                cy += 6
                blocks.append(('label', label, cy))
                cy += 23
                for ln in wrap(txt, 13, w - 2 * pad):
                    blocks.append(('text', ln, cy, True))
                    cy += 19
        bottom = cy + 8
        self.box(x, y, w, bottom - y, fill=WHITE, stroke=LINE, sw=1, r=10)
        self.top_rect(x, y, w, head_h, r=10, fill=CARD2, stroke=LINE)
        self.text(x + pad, y + 8, head, 16, bold=True, fill=DEEP)
        self.text(x + pad, y + 30, sub, 12.5, fill=MUTED)
        for b in blocks:
            kind, val, yy = b[0], b[1], b[2]
            if kind == 'num':
                self.text(x + pad, yy, val, 13, bold=True, fill=SOFT)
            elif kind == 'text':
                self.text(x + pad + 24, yy, val, 13, fill='#333333')
            else:
                self.text(x + pad, yy, val, 13, bold=True, fill='#222222')
        return bottom

    def code(self, x, y, w, lines, size=12.5, h=None):
        h = h or len(lines) * 22 + 20
        self.box(x, y, w, h, fill='#fafafa', stroke=LINE, sw=1, r=8)
        cy = y + 10
        for ln in lines:
            self.text(x + 16, cy, ln, size, fill='#333333')
            cy += 22
        return y + h

    def table(self, x, y, widths, headers, rows, row_h=27, size=12.5, head_fill='#ececec'):
        total = sum(widths)
        self.box(x, y, total, row_h, fill=head_fill, stroke=LINE, sw=1, r=6)
        cx = x
        for w, hd in zip(widths, headers):
            self.text(cx + 8, y + 5, hd, size, bold=True, fill=INK)
            cx += w
        ry = y + row_h
        for r in rows:
            self.box(x, ry, total, row_h, fill=WHITE, stroke=LINE, sw=1, r=0)
            cx = x
            for w, cell in zip(widths, r):
                self.text(cx + 8, ry + 5, cell, size, fill='#333333')
                cx += w
            ry += row_h
        self.maxy = max(self.maxy, ry)
        return ry

    def seq(self, actors, events, y0=132, x0=80, x1=1010, step=56, head_h=44):
        n = len(actors)
        pos = [x0 + i * (x1 - x0) / (n - 1) for i in range(n)]
        for i, name in enumerate(actors):
            w = max(96, min(170, measure(name, 15, True) + 34))
            self.box(pos[i] - w / 2, y0, w, head_h, fill='#eeeeee', stroke=LINE, sw=1, r=8)
            self.text(pos[i], y0 + 12, name, 15, bold=True, fill=INK, anchor='middle')
        y = y0 + head_h + 10
        bottom = y + len(events) * step
        for p in pos:
            self.line(p, y0 + head_h, p, bottom - 30, color='#e4e4e4', width=1)
        cy = y + 26
        for i, j, label, *rest in events:
            dash = rest[0] if rest else None
            ya = cy
            if i == j:
                self.line(pos[i], ya, pos[i] + 34, ya, color='#555555', width=1.3)
                self.line(pos[i] + 34, ya, pos[i] + 34, ya + 18, color='#555555', width=1.3)
                self.arrow(pos[i] + 34, ya + 18, pos[i] + 2, ya + 18, color='#555555', width=1.3)
                self.text(pos[i] + 44, ya - 8, label, 13, fill='#333333')
            else:
                a, b = pos[i], pos[j]
                self.arrow(a, ya, b, ya, color='#777777', width=1.3)
                self.text(min(a, b) + 6, ya - 19, label, 13, fill='#333333')
            cy += step
        self.maxy = max(self.maxy, bottom)
        return bottom

    def save(self, name):
        body = '\n'.join(self.items)
        H = self.h or int(round(self.maxy + 36))
        svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
               '<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>\n%s\n</svg>\n'
               % (self.w, H, self.w, H, self.w, H, body))
        path = os.path.join(OUT, name + '.svg')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(svg)
        print('saved', name, len(svg))
        return path