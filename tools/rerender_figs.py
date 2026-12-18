# -*- coding: utf-8 -*-
"""用 SVG 后端重跑所有原理图生成器，输出真正的矢量图。"""
import os
import sys
import glob
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import svgdraw  # 先加载，内部持有真实 PIL 字体

# 用伪 PIL 替换 sys.modules，让生成器脚本无改动地输出 SVG
pil = types.ModuleType('PIL')
pil_img = types.ModuleType('PIL.Image')
pil_img.new = svgdraw._ImageModule.new
pil_draw = types.ModuleType('PIL.ImageDraw')
pil_draw.Draw = svgdraw._ImageDrawModule.Draw
pil_font = types.ModuleType('PIL.ImageFont')
pil_font.truetype = svgdraw._ImageFontModule.truetype
pil.Image = pil_img
pil.ImageDraw = pil_draw
pil.ImageFont = pil_font
sys.modules['PIL'] = pil
sys.modules['PIL.Image'] = pil_img
sys.modules['PIL.ImageDraw'] = pil_draw
sys.modules['PIL.ImageFont'] = pil_font

MODULES = ['gen_figs_kr', 'gen_figs_rom', 'gen_figs_arm64', 'gen_figs_kb',
           'gen_figs9', 'gen_figs10', 'gen_figs11', 'gen_figs12',
           'gen_unicorn_figs', 'gen_unicorn_figs2', 'gen_u01_extra_figs']

import importlib
total = 0
for name in MODULES:
    path = os.path.join(HERE, name + '.py')
    if not os.path.exists(path):
        print('skip missing', name); continue
    mod = importlib.import_module(name)
    funcs = [f for f in dir(mod) if f.startswith('fig_') and callable(getattr(mod, f))]
    before = len(glob.glob(os.path.join(ROOT, 'assets', '*.svg')))
    for fn in sorted(funcs):
        try:
            getattr(mod, fn)()
            total += 1
        except Exception as e:
            print('FAIL', name, fn, type(e).__name__, e)
    print(name, len(funcs), 'figures')
print('rendered', total)
print('svg files now', len(glob.glob(os.path.join(ROOT, 'assets', '*.svg'))))