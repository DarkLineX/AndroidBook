# -*- coding: utf-8 -*-
"""第六批：为 U01 章节新增 3 幅原理图（函数调用链 / 补环境决策 / 逆向工作流）。"""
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
F_MONO = font(FR, 15)


def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        t = cur + ch
        if d.textlength(t, font=fnt) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def card(d, x, y, w, h, title, desc, accent=BLUE, bg=CARD, active=False, num=None):
    d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=bg,
                        outline=accent if active else LINE, width=2 if active else 1)
    tx = x + 12
    if num is not None:
        d.text((x + 12, y + 11), num, font=F_CARD_T, fill=accent)
        tx = x + 36
    d.text((tx, y + 11), title, font=F_CARD_T, fill=INK)
    dy = y + 40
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


def band(d, y, h, text, fill, outline, color, x0=36, x1=1044):
    d.rounded_rectangle([x0, y, x1, y + h], radius=8, fill=fill, outline=outline, width=1)
    d.text((x0 + 16, y + (h - 22) // 2), text, font=F_NOTE, fill=color)


def header(d, title, sub):
    d.text((36, 26), title, font=F_TITLE, fill=INK)
    d.text((36, 76), sub, font=F_SUB, fill=MUTED)
    d.line([36, 110, 1044, 110], fill=LINE, width=1)


# ── 图 U01-3：unidbg 内部组件协作 ──────────────────────────────────
def fig_components():
    W, H = 1080, 760
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    header(d, "unidbg 内部：一次调用会碰到哪些组件", "从 callFunction 进去，到 emu_start 出来，中间谁在干活")

    # 顶部：调用方
    card(d, 36, 128, 300, 96, "你的代码", "callFunction(addr, args)：\n准备参数，发起一次调用", accent=BLUE, bg=(255, 255, 255), num="①")
    arrow(d, 336, 176, 392, 176)

    # 中间：emulator
    card(d, 392, 128, 652, 96, "AndroidEmulator（模拟器入口）",
         "持有 Memory、DalvikVM、SyscallHandler；管理已加载模块与线程上下文", accent=BLUE, bg=(255, 255, 255), num="②")
    arrow(d, 540, 224, 540, 268)

    # 第二层：三个组件
    y2 = 268
    card(d, 36, y2, 310, 120, "Memory / Module", "mem_map、mem_write、findSymbol；\n维护 ELF 段、栈与堆", accent=INK, bg=(255, 255, 255), num="③")
    card(d, 385, y2, 310, 120, "DalvikVM / JNIEnv", "FindClass、GetMethodID、反射；\nJava 对象与句柄表", accent=INK, bg=(255, 255, 255), num="④")
    card(d, 734, y2, 310, 120, "SyscallHandler", "拦截 svc，处理 openat / read / stat；\n返回错误码或转发本地", accent=INK, bg=(255, 255, 255), num="⑤")
    arrow(d, 540, 388, 540, 432)

    # 第三层：Unicorn
    d.rounded_rectangle([36, 432, 1044, 540], radius=12, fill=(250, 250, 252), outline=(214, 222, 233), width=2)
    d.text((52, 442), "Unicorn", font=F_SEC, fill=INK)
    d.text((150, 445), "取指 → 译码 → 执行；命中 Hook 就回调；命中 svc 就抛异常给 SyscallHandler", font=F_SUB, fill=MUTED)
    for i, t in enumerate(["x0–x30 / SP / PC", "mem_map 页表", "CODE / MEM / INTR Hook", "异常与中断"]):
        x = 52 + i * 246
        d.rounded_rectangle([x, 482, x + 230, 524], radius=8, fill=(255, 255, 255), outline=LINE)
        d.text((x + 14, 492), t, font=F_CARD_D, fill=(70, 82, 98))

    arrow(d, 540, 542, 540, 588)
    band(d, 588, 52, "目标 so 的指令：JNI_OnLoad、导出函数、加密循环、反调试检查", (247, 249, 252), LINE, INK)
    band(d, 656, 52, "返回值沿原路返回：x0 → Number → 你的 Java 代码", (242, 247, 255), (201, 220, 251), (40, 60, 90))
    band(d, 716, 36, "任一环节缺实现，都会在 Unicorn 里表现成「非法内存访问」或「Unsupported syscall」。", (255, 248, 235), (240, 205, 150), (120, 80, 20))

    img.save(os.path.join(OUT, "f_u03_components.png"), optimize=True)
    print("saved f_u03_components.png")


# ── 图 U01-4：补环境的决策树 ───────────────────────────────────────
def fig_env_tree():
    W, H = 1080, 760
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    header(d, "补环境决策：跑不起来时，先问哪一句", "把报错翻译成「它在要什么」，再决定补哪一层")

    # 根
    card(d, 370, 126, 340, 78, "跑不起来 / 结果不对", "先看报错类型与最后一条 PC", accent=BLUE, bg=BLUE_BG, num="?")
    arrow(d, 540, 204, 540, 240)
    d.rounded_rectangle([430, 240, 650, 276], radius=8, fill=(255, 248, 235), outline=(240, 205, 150))
    d.text((446, 249), "它在调什么 API？", font=F_NOTE, fill=(120, 80, 20))

    branches = [
        ("JNI 相关", "FindClass / GetMethodID / RegisterNatives", "重写 AbstractJni，提供类与方法的桩", BLUE),
        ("syscall 相关", "openat / read / stat / mmap", "重写 SyscallHandler 或 IOResolver", INK),
        ("符号缺失", "GOT 项为 0，PC 跳到 0", "补依赖 so，或 hook 该符号返回固定值", INK),
        ("环境值不对", "属性、/proc、时间、随机数", "返回与真机一致的值，别用编的", GREEN),
    ]
    cw = 238
    for i, (t, ask, fix, col) in enumerate(branches):
        x = 36 + i * (cw + 14)
        arrow(d, 540, 276, x + cw // 2, 330)
        card(d, x, 330, cw, 92, t, ask, accent=col, bg=(255, 255, 255))
        arrow(d, x + cw // 2, 422, x + cw // 2, 460)
        card(d, x, 460, cw, 92, "补法", fix, accent=col, bg=(255, 255, 255))

    band(d, 578, 48, "补完再跑：把同一个错误消掉，不要一次改十处。一次一个，才追得到因果。", (242, 247, 255), (201, 220, 251), (40, 60, 90))
    band(d, 636, 48, "最后一步永远是「拿真机的输入输出对照」：能跑 ≠ 算对。", (236, 250, 244), (180, 230, 210), (20, 90, 70))
    band(d, 700, 40, "常见顺序：纯计算函数 → 调 libc → 读文件 → 调 JNI → 遇到反调试。", (255, 248, 235), (240, 205, 150), (120, 80, 20))

    img.save(os.path.join(OUT, "f_u04_env_tree.png"), optimize=True)
    print("saved f_u04_env_tree.png")


# ── 图 U01-5：真机与模拟器协作的逆向流程 ───────────────────────────
def fig_workflow():
    W, H = 1080, 760
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    header(d, "真机定位 + 模拟器复现：两条腿走路", "真机负责「找到」，模拟器负责「看懂、批量、验证」")

    # 左列：真机
    d.rounded_rectangle([36, 126, 500, 690], radius=12, fill=(246, 250, 255), outline=(190, 214, 250), width=2)
    d.text((52, 136), "真机 + Frida", font=F_SEC, fill=BLUE)
    left = [
        ("① 挂上关键函数", "确认哪个 so、哪个导出函数"),
        ("② 打印入参与返回", "记下输入输出，作为对照基准"),
        ("③ 记录调用时机", "谁调它、参数从哪来"),
        ("④ 抓一份输入样本", "100 组就够做回归"),
    ]
    for i, (t, de) in enumerate(left):
        y = 176 + i * 122
        card(d, 56, y, 424, 96, t, de, accent=BLUE, bg=(255, 255, 255))
        if i < 3:
            arrow(d, 268, y + 96, 268, y + 120)

    # 右列：模拟器
    d.rounded_rectangle([580, 126, 1044, 690], radius=12, fill=(250, 250, 252), outline=(214, 222, 233), width=2)
    d.text((596, 136), "unidbg / Unicorn", font=F_SEC, fill=INK)
    right = [
        ("⑤ 加载 so，调同一函数", "对比结果是否一致"),
        ("⑥ 对着报错补环境", "缺什么补什么，一次补一个"),
        ("⑦ 用 Hook 看中间过程", "指令 trace、内存读写"),
        ("⑧ 抽算法 / 批量跑", "重写成自己的实现，回归验证"),
    ]
    for i, (t, de) in enumerate(right):
        y = 176 + i * 122
        card(d, 600, y, 424, 96, t, de, accent=INK, bg=(255, 255, 255))
        if i < 3:
            arrow(d, 812, y + 96, 812, y + 120)

    # 中间的往返箭头
    arrow(d, 500, 300, 578, 300, color=ORANGE, width=2)
    arrow(d, 578, 560, 500, 560, color=ORANGE, width=2)
    d.text((506, 276), "搬运", font=F_CARD_D, fill=ORANGE)
    d.text((506, 536), "结论", font=F_CARD_D, fill=ORANGE)

    band(d, 706, 40, "顺序不能反：没有真机基准，模拟器的「跑通」只是自说自话。", (255, 248, 235), (240, 205, 150), (120, 80, 20))

    img.save(os.path.join(OUT, "f_u05_workflow.png"), optimize=True)
    print("saved f_u05_workflow.png")


if __name__ == "__main__":
    fig_components()
    fig_env_tree()
    fig_workflow()
