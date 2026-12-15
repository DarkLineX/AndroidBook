# -*- coding: utf-8 -*-
"""生成 Unicorn / unidbg 章节的原理图（风格与既有 f*.png 一致）。"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
FB = r"C:\Windows\Fonts\msyhbd.ttc"
FR = r"C:\Windows\Fonts\msyh.ttc"

INK = (28, 37, 51)
MUTED = (104, 114, 127)
BLUE = (37, 99, 235)
BLUE_BG = (238, 244, 255)
ORANGE = (224, 160, 32)
LINE = (214, 222, 233)
CARD = (247, 249, 252)
GREEN = (16, 150, 110)
GREEN_BG = (236, 250, 244)

def font(path, size):
    return ImageFont.truetype(path, size)

F_TITLE = font(FB, 34)
F_SUB = font(FR, 18)
F_SEC = font(FB, 19)
F_CARD_T = font(FB, 16)
F_CARD_D = font(FR, 13.5)
F_NOTE = font(FR, 16)
F_TAG = font(FB, 14)


def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for ch in text:
        t = cur + ch
        if d.textlength(t, font=fnt) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def card(d, x, y, w, h, title, desc, accent=BLUE, bg=CARD, active=False):
    d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=bg,
                        outline=accent if active else LINE, width=2 if active else 1)
    d.text((x + 12, y + 10), title, font=F_CARD_T, fill=INK)
    dy = y + 36
    for ln in wrap(d, desc, F_CARD_D, w - 24)[:4]:
        if dy + 18 > y + h - 2:
            break
        d.text((x + 12, dy), ln, font=F_CARD_D, fill=(80, 92, 108))
        dy += 19


def arrow(d, x1, y1, x2, y2, color=(160, 172, 188), width=2):
    d.line([x1, y1, x2, y2], fill=color, width=width)
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    L = 10
    for da in (0.45, -0.45):
        d.line([x2, y2, x2 - L * math.cos(ang + da), y2 - L * math.sin(ang + da)],
               fill=color, width=width)


def fig_arch():
    W, H = 1080, 730
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((36, 26), "Unicorn 与 unidbg：谁在模拟谁", font=F_TITLE, fill=INK)
    d.text((36, 76), "Unicorn 只模拟 CPU；unidbg 在它上面补出 Android 运行时", font=F_SUB, fill=MUTED)
    d.line([36, 110, 1044, 110], fill=LINE, width=1)

    # unidbg 层
    d.rounded_rectangle([36, 128, 1044, 320], radius=12, fill=(246, 250, 255), outline=(190, 214, 250), width=2)
    d.text((52, 138), "unidbg（Java 框架）", font=F_SEC, fill=BLUE)
    d.text((300, 141), "把「Android 系统该做的事」一件件补出来", font=F_SUB, fill=MUTED)
    items = [
        ("AndroidEmulator", "模拟器入口：加载 so、\n管理内存与模块"),
        ("DalvikVM / JNIEnv", "模拟 Java 层：\nJNI 表、反射、异常"),
        ("syscall / 文件系统", "拦截 open/read/stat，\n把路径重定向到本地"),
        ("dlopen / 符号解析", "加载依赖 so，\n解析导入符号与重定位"),
    ]
    cw = (980 - 3 * 14) // 4
    for i, (t, de) in enumerate(items):
        x = 50 + i * (cw + 14)
        card(d, x, 178, cw, 122, t, de.replace("\n", ""), accent=BLUE, bg=(255, 255, 255))

    arrow(d, 540, 322, 540, 366)

    # Unicorn 层
    d.rounded_rectangle([36, 370, 1044, 560], radius=12, fill=(250, 250, 252), outline=(214, 222, 233), width=2)
    d.text((52, 380), "Unicorn（CPU 模拟器）", font=F_SEC, fill=INK)
    d.text((330, 383), "QEMU TCG 抽出来的纯指令模拟，不知道操作系统是什么", font=F_SUB, fill=MUTED)
    items2 = [
        ("取指 → 译码 → 执行", "逐条翻译成宿主指令，\n更新寄存器与标志"),
        ("寄存器上下文", "x0–x30、SP、PC、NZCV，\n可读可写"),
        ("内存映射", "mem_map / mem_write，\n按页管理权限"),
        ("Hook 回调", "CODE / MEM / INTR，\n执行到点就回调"),
    ]
    for i, (t, de) in enumerate(items2):
        x = 50 + i * (cw + 14)
        card(d, x, 420, cw, 122, t, de.replace("\n", ""), accent=INK, bg=(255, 255, 255))

    arrow(d, 540, 562, 540, 606)

    # 目标
    d.rounded_rectangle([36, 610, 1044, 668], radius=10, fill=(247, 249, 252), outline=(214, 222, 233), width=1)
    d.text((56, 622), "libnative.so（ARM64 ELF）", font=F_SEC, fill=INK)
    d.text((330, 626), "JNI_OnLoad、导出函数、系统调用、/proc 与属性读取", font=F_SUB, fill=MUTED)

    # 底部提示
    d.rounded_rectangle([36, 680, 1044, 722], radius=8, fill=(255, 248, 235), outline=(240, 205, 150), width=1)
    d.text((52, 689), "Unicorn 只模拟指令与内存；一切系统行为，都要 unidbg 自己补。", font=F_NOTE, fill=(120, 80, 20))

    img.save(os.path.join(OUT, "f_u01_arch.png"), optimize=True)
    print("saved f_u01_arch.png")


def fig_flow():
    W, H = 1080, 730
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((36, 26), "unidbg 调一次 so 函数，中间发生了什么", font=F_TITLE, fill=INK)
    d.text((36, 76), "加载 ELF → 映射内存 → 重定位 → 设栈与参数 → emu_start → 读返回值", font=F_SUB, fill=MUTED)
    d.line([36, 110, 1044, 110], fill=LINE, width=1)

    steps = [
        ("① 加载 ELF", "解析 ELF 头与 program header，拿到每个段的地址、长度、权限。"),
        ("② 映射内存", "按段 mem_map；.data 写初值，.bss 清零，栈与堆另外分配。"),
        ("③ 重定位", "解析导入符号（libc、liblog、JNI 函数），回填 GOT 与重定位表。"),
        ("④ 设栈与参数", "写 SP、x0–x7；LR 指向哨兵地址，函数返回时能停住。"),
        ("⑤ emu_start", "Unicorn 逐条执行；Hook 拦截 syscall、外部调用与异常。"),
        ("⑥ 读返回值", "PC 到哨兵地址即结束，读 x0；出错就看最后一条 PC。"),
    ]
    cw = (980 - 2 * 18) // 3
    ch = 150
    for i, (t, de) in enumerate(steps):
        r, c = divmod(i, 3)
        x = 50 + c * (cw + 18)
        y = 140 + r * (ch + 46)
        card(d, x, y, cw, ch, t, de, accent=BLUE, bg=(255, 255, 255), active=False)
        if c < 2:
            arrow(d, x + cw + 2, y + ch // 2, x + cw + 16, y + ch // 2)
    # 第二行反向箭头
    arrow(d, 1044 - 60, 140 + ch + 6, 1044 - 60, 140 + ch + 30)

    d.rounded_rectangle([36, 500, 1044, 560], radius=8, fill=(242, 247, 255), outline=(201, 220, 251), width=1)
    d.text((52, 510), "跑飞了先看 PC 与最后一次 Hook：PC 在 0 或非法地址，多半是符号没解析、栈没设对。", font=F_NOTE, fill=(40, 60, 90))
    d.rounded_rectangle([36, 580, 1044, 640], radius=8, fill=(236, 250, 244), outline=(180, 230, 210), width=1)
    d.text((52, 590), "缺环境就补 handler：JNI 调用、syscall、系统属性、/proc/self/maps，缺哪补哪。", font=F_NOTE, fill=(20, 90, 70))

    img.save(os.path.join(OUT, "f_u02_flow.png"), optimize=True)
    print("saved f_u02_flow.png")


if __name__ == "__main__":
    fig_arch()
    fig_flow()
