# -*- coding: utf-8 -*-
import io
p = 'tools/gen_figs12.py'
s = io.open(p, encoding='utf-8').read()
reps = [
    ('d.text((560, 138), "内存里的帧记录（每帧 16 字节）", fill=INK)',
     'd.text((560, 138), "内存里的帧记录（每帧 16 字节）", font=F_CARD_T, fill=INK)'),
    ('d.text((572, y + 8), addr, fill=BLUE)',
     'd.text((572, y + 8), addr, font=F_CARD_D, fill=BLUE)'),
    ('d.text((572, y + 28), a, fill=(80, 92, 108))',
     'd.text((572, y + 28), a, font=F_CARD_D, fill=(80, 92, 108))'),
    ('d.text((572, y + 48), b, fill=(80, 92, 108))',
     'd.text((572, y + 48), b, font=F_CARD_D, fill=(80, 92, 108))'),
    ('d.text((560, y + 76), "128 bit", fill=MUTED)',
     'd.text((560, y + 76), "128 bit", font=F_CARD_D, fill=MUTED)'),
    ('d.text((600, 138), "一个最小模块", fill=INK)',
     'd.text((600, 138), "一个最小模块", font=F_CARD_T, fill=INK)'),
    ('d.text((600, 178 + i * 30), ln, fill=(60, 70, 85))',
     'd.text((600, 178 + i * 30), ln, font=F_MONO, fill=(60, 70, 85))'),
    ('d.text((600, 372), "产出", fill=INK)',
     'd.text((600, 372), "产出", font=F_CARD_T, fill=INK)'),
    ('d.text((600, 404), "out/.../libfoo.so", fill=GREEN)',
     'd.text((600, 404), "out/.../libfoo.so", font=F_CARD_D, fill=GREEN)'),
    ('d.text((600, 440), "→ 装进 system/lib64/", fill=GREEN)',
     'd.text((600, 440), "→ 装进 system/lib64/", font=F_CARD_D, fill=GREEN)'),
    ('d.text((600, 500), "改一处 bp，只重编受影响的模块。", fill=MUTED)',
     'd.text((600, 500), "改一处 bp，只重编受影响的模块。", font=F_CARD_D, fill=MUTED)'),
]
for a, b in reps:
    if a not in s:
        print('MISS', a[:50])
    s = s.replace(a, b)
io.open(p, 'w', encoding='utf-8').write(s)
print('ok')
