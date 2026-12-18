# -*- coding: utf-8 -*-
"""把 PIL 绘图调用转成原生 SVG 输出。

生成器脚本原本用 ImageDraw 画位图；这里提供同名 API，把每次绘制记录成
SVG 图元（文字是真正的 <text>，因此放大不糊）。文字度量仍用 PIL 字体，
保证换行与原始排版一致。
"""
import os
import re
from xml.sax.saxutils import escape

import PIL.ImageFont as _RealFont


def _hex(color):
    if color is None:
        return None
    if isinstance(color, str):
        return color
    r, g, b = color[:3]
    # 全站黑白：统一转灰阶
    y = round(0.2126 * r + 0.7152 * g + 0.0722 * b)
    return '#%02x%02x%02x' % (y, y, y)


class SvgFont:
    _cache = {}

    def __init__(self, path, size):
        self.path = path
        self.size = float(size)
        self._pil = _RealFont.truetype(path, int(round(size)))
        self.weight = '700' if 'bd' in os.path.basename(path).lower() else '400'
        self.ascent, self.descent = self._pil.getmetrics()

    def length(self, text):
        return self._pil.getlength(text)


def truetype(path, size):
    key = (path, size)
    if key not in SvgFont._cache:
        SvgFont._cache[key] = SvgFont(path, size)
    return SvgFont._cache[key]


class SvgImage:
    def __init__(self, w, h, bg=(255, 255, 255)):
        self.w, self.h = int(w), int(h)
        self.items = []

    def save(self, path, **kwargs):
        path = os.path.splitext(path)[0] + '.svg'
        body = '\n'.join(self.items)
        svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
               'viewBox="0 0 %d %d" font-family="Microsoft YaHei,PingFang SC,Noto Sans CJK SC,sans-serif">\n'
               '<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>\n%s\n</svg>\n'
               % (self.w, self.h, self.w, self.h, self.w, self.h, body))
        with open(path, 'w', encoding='utf-8') as f:
            f.write(svg)
        return path


class SvgDraw:
    def __init__(self, img):
        self.img = img

    def text(self, xy, text, font=None, fill=(0, 0, 0), anchor=None):
        if text is None:
            return
        text = str(text)
        if not text:
            return
        x, y = xy[0], xy[1]
        size = font.size if font else 13
        ascent = font.ascent if font else size
        weight = font.weight if font else '400'
        ax, ay = 'start', 'alphabetic'
        tx, ty = x, y + ascent
        if anchor:
            if anchor[0] == 'm':
                ax = 'middle'
            elif anchor[0] == 'r':
                ax = 'end'
            if anchor[1] == 'm':
                ty = y + ascent - (ascent + (font.descent if font else 0)) / 2 + (font.descent if font else 0) / 2
                ty = y + ascent / 2
        self.img.items.append(
            '<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="%s" fill="%s" '
            'text-anchor="%s">%s</text>'
            % (tx, ty, size, weight, _hex(fill) or '#000000', ax, escape(text)))

    def textlength(self, text, font=None):
        return font.length(text) if font else len(str(text)) * 7

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        stroke = _hex(outline)
        attrs = 'x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f"' % (
            x0, y0, x1 - x0, y1 - y0, radius)
        attrs += ' fill="%s"' % (_hex(fill) if fill else 'none')
        if stroke:
            attrs += ' stroke="%s" stroke-width="%s"' % (stroke, width)
        self.img.items.append('<rect %s/>' % attrs)

    def rectangle(self, xy, fill=None, outline=None, width=1):
        self.rounded_rectangle(xy, 0, fill, outline, width)

    def line(self, xy, fill=(0, 0, 0), width=1):
        self.img.items.append(
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s" stroke-linecap="round"/>'
            % (xy[0], xy[1], xy[2], xy[3], _hex(fill), width))

    def polygon(self, xy, fill=None, outline=None, width=1):
        pts = ' '.join('%.1f,%.1f' % (p[0], p[1]) for p in xy)
        attrs = 'points="%s" fill="%s"' % (pts, _hex(fill) if fill else 'none')
        if outline:
            attrs += ' stroke="%s" stroke-width="%s"' % (_hex(outline), width)
        self.img.items.append('<polygon %s/>' % attrs)

    def ellipse(self, xy, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        attrs = 'cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f"' % (
            (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2)
        attrs += ' fill="%s"' % (_hex(fill) if fill else 'none')
        if outline:
            attrs += ' stroke="%s" stroke-width="%s"' % (_hex(outline), width)
        self.img.items.append('<ellipse %s/>' % attrs)


# ── 伪 PIL 模块接口 ────────────────────────────────────────────────
class _ImageModule:
    @staticmethod
    def new(mode, size, color=(255, 255, 255)):
        return SvgImage(size[0], size[1], color)


class _ImageDrawModule:
    @staticmethod
    def Draw(img):
        return SvgDraw(img)


class _ImageFontModule:
    @staticmethod
    def truetype(path, size):
        return truetype(path, size)