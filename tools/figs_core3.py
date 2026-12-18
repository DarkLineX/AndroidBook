# -*- coding: utf-8 -*-
"""核心原理图：f08 Zygisk。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import Fig, CARD, WHITE, INK, LINE


def f08():
    f = Fig('Zygisk：为什么“注入 zygote”就能覆盖所有 App',
            '一次注入、全部继承——这是所有模块化方案的根本杠杆')
    steps = [
        ('init 启动 magiskd', 'post-fs-data 阶段挂载模块文件与目录'),
        ('注入 zygote', '让 zygote 加载 zygisk so，hook fork / forkAndSpecialize'),
        ('pre-specialize', 'fork 之后、降权之前：还能读 /data/adb 与模块目录'),
        ('post-specialize', '已 setuid / setgid 进沙箱：只能用已加载的资源'),
        ('App 运行', '模块代码在 App 进程内执行，开始做 hook'),
    ]
    y = 128
    for i, (t, d) in enumerate(steps):
        f.card(36, y, 500, 70, t, d, accent=INK if i == 0 else LINE,
               bg=WHITE if i % 2 == 0 else CARD, sw=1.4 if i == 0 else 1)
        if i < len(steps) - 1:
            f.arrow(286, y + 70, 286, y + 84)
        y += 84

    f.section(576, 118, 'Magisk 的 mount 覆盖')
    f.code(576, 146, 468, [
        '真实  /system/app/Foo/Foo.apk',
        '  ↓ mount --bind 进 namespace',
        '视图  同路径 → /data/adb/modules/x/Foo.apk',
        '读文件的看到“模块版本”；stat 的 dev/inode 会露馅',
        '→ 隐藏要处理 mountinfo / statfs / map_files 的不一致',
    ], h=140)

    f.table(576, 306, [102, 200, 166], ['阶段', '能做什么', '不能做什么'], [
        ['pre', '读模块、载 dex', '假定 App 身份'],
        ['post', 'hook 已加载代码', '再开 /data/adb'],
        ['进程内', 'Java / native hook', '跨 uid 操作'],
    ])
    f.box(576, 424, 468, 96, fill='#fafafa', stroke=LINE, sw=1, r=8)
    f.text(592, 434, 'neo-zygisk 的差异：把注入点前移到 init 处理阶段，', 13, fill='#333333')
    f.text(592, 458, '更早、更“干净”，减少 fork 之后才暴露的痕迹。', 13, fill='#333333')
    f.save('f08_zygisk')


if __name__ == '__main__':
    f08()