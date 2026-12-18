# -*- coding: utf-8 -*-
"""核心原理图：f01 启动链、f15 自动化链路。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import Fig, CARD, BAND, WHITE, INK, LINE

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')


def f01():
    f = Fig('Android 启动链：从上电到第一个 App',
            '每一级都是上一级的“可信起点”，也是下一级的攻击面入口')
    top = [
        ('上电 / BootROM', '固化在 SoC 内，验签后加载 SBL / XBL', '①'),
        ('abl / bootloader', '解析 boot.img，校验 AVB vbmeta，判断锁状态', '②'),
        ('boot.img', 'kernel + generic ramdisk（部分机型还有 vendor_boot）', '③'),
        ('kernel 启动', '解压镜像、建立页表、挂载 rootfs、拉起 init', '④'),
    ]
    bottom = [
        ('init (PID 1)', '解析 *.rc、启动服务、设置 SELinux、挂载分区', '⑤'),
        ('zygote', '预加载 framework，fork 出应用进程', '⑥'),
        ('system_server', 'AMS / PMS / WMS 等系统服务常驻', '⑦'),
        ('App 进程', 'attachApplication → ActivityThread.main', '⑧'),
    ]
    f.chain(128, top, h=150, gap=14)
    f.chain(312, bottom, h=150, gap=14)
    f.band(500, '读法：上排是“硬件与内核”，下排是“用户态”。第 ⑥ 环 zygote 之后，'
                '整棵进程树都是它的子进程——所以模块化方案都盯着它。每章读完，回来标记“这章动的是哪一环”。')
    f.save('f01_boot_chain')


def f15():
    f = Fig('自动化测试链路：u2 / scrcpy / 事件驱动',
            '稳定自动化的关键不是“点得准”，而是“等得对”')
    left = [
        ('你的脚本（Python / JS）', '业务逻辑：状态机 + 重试策略'),
        ('uiautomator2 / adb', 'dump 层级、click、swipe、input text'),
        ('scrcpy server', '视频流、控制通道，低延迟看屏'),
        ('Accessibility / input', '注入点击事件、读取窗口树'),
        ('App UI', '真实渲染结果（最底层，只认它）'),
    ]
    y = 128
    for i, (t, d) in enumerate(left):
        f.card(36, y, 470, 78, t, d, accent=INK if i in (0, 4) else LINE,
               bg=WHITE if i % 2 == 0 else CARD, sw=1.6 if i in (0, 4) else 1)
        if i < len(left) - 1:
            f.arrow(271, y + 78, 271, y + 96)
        y += 96

    x2 = 540
    w2 = 504
    f.section(x2, 120, '事件驱动的三段式')
    steps = [
        ('等待条件', '不要 sleep(2)，要 wait(until=元素出现)。超时是异常，不是“重试一下”。'),
        ('动作', 'click / set_text / 手势。优先用 resourceId，避免坐标硬编码。'),
        ('断言', '页面签名（关键元素集合）变化才算成功，否则回退重试。'),
    ]
    y2 = 152
    for i, (t, d) in enumerate(steps, 1):
        f.card(x2, y2, w2, 88, t, d, num=str(i), accent=INK if i != 2 else LINE,
               bg=WHITE, sw=1.4 if i != 2 else 1)
        y2 += 100
    f.section(x2, y2 + 4, '伪代码：一个不会“随机失败”的流程')
    code = [
        'for step in flow:',
        '    el = wait(step.selector, timeout=8)',
        '    if not el: retry_or_abort(step)',
        '    act(el); assert_page(step.expect)',
    ]
    f.box(x2, y2 + 38, w2, 118, fill='#fafafa', stroke=LINE, sw=1, r=8)
    cy = y2 + 48
    for ln in code:
        f.text(x2 + 16, cy, ln, 13, fill='#333333')
        cy += 24
    f.save('f15_automation')


if __name__ == '__main__':
    f01()
    f15()