# -*- coding: utf-8 -*-
"""U01 增补原理图：真实 so 加载、虚拟文件、固定不确定源、trace 流水线。"""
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
RED = (200, 60, 60)


def font(path, size):
    return ImageFont.truetype(path, size)


F_TITLE = font(FB, 34)
F_SUB = font(FR, 18)
F_SEC = font(FB, 19)
F_CARD_T = font(FB, 16)
F_CARD_D = font(FR, 13.5)
F_NOTE = font(FR, 16)
F_MONO = font(FR, 14)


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
        tx = x + 34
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


def fig_load():
    W, H = 1080, 760
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    header(d, "加载一个真实 so：六个阶段，每个阶段都可能失败",
           "读头 → 映射段 → 写初值 → 重定位 → 跑初始化 → 找导出符号")

    steps = [
        ("① 读 ELF 头", "program header 里的文件偏移、虚拟地址、内存大小、权限", "失败：架构不匹配 / 段表损坏"),
        ("② 映射 PT_LOAD", "逐段 mem_map，把文件内容写进对应虚拟地址", "失败：地址重叠 / 权限不足"),
        ("③ 写初值", ".data 写初值、.bss 清零，尾部按 p_memsz 补齐", "失败：段大小算错，写到别的段"),
        ("④ 重定位", "解析导入符号，回填 GOT 与重定位表", "失败：符号找不到 → 地址为 0"),
        ("⑤ 跑初始化", "执行 DT_INIT、init_array 里的构造函数", "失败：初始化里就调了没模拟的 API"),
        ("⑥ 找导出", "从动态符号表按名字取地址，准备 callFunction", "失败：名字对不上 / 符号被隐藏"),
    ]
    cw = (980 - 2 * 14) // 3
    for i, (t, de, fail) in enumerate(steps):
        r, c = divmod(i, 3)
        x = 50 + c * (cw + 14)
        y = 136 + r * 240
        card(d, x, y, cw, 120, t, de, accent=BLUE, bg=(255, 255, 255), active=True)
        # 失败提示条
        d.rounded_rectangle([x, y + 132, x + cw, y + 164], radius=6,
                            fill=(255, 246, 246), outline=(240, 200, 200), width=1)
        d.text((x + 10, y + 140), fail, font=F_CARD_D, fill=(170, 60, 60))
        if c < 2:
            arrow(d, x + cw + 2, y + 60, x + cw + 12, y + 60)

    # 第一行末尾折返到第二行开头
    cx3 = 50 + 2 * (cw + 14) + cw // 2
    cx1 = 50 + cw // 2
    d.line([(cx3, 300), (cx3, 336), (cx1, 336)], fill=(160, 172, 188), width=2)
    arrow(d, cx1, 336, cx1, 372)

    band(d, 690, 44, "大多数「PC 跑飞」都能在这六步里找到根因：先确认加载阶段没坏，再谈函数算得对不对。",
         (255, 248, 235), (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_u06_load.png"), optimize=True)
    print("saved f_u06_load.png")


def fig_proc():
    W, H = 1080, 720
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    header(d, "虚拟文件：/proc 与系统属性是怎么被编出来的",
           "so 以为自己在读文件，其实是 unidbg 在「按需作答」")

    # 左：so 发请求
    card(d, 40, 140, 250, 200, "so 的请求",
         "openat(\"/proc/self/maps\")\n__system_property_get(\n  \"ro.product.model\")",
         accent=INK, bg=(250, 250, 252))
    arrow(d, 292, 200, 366, 200)
    d.text((300, 172), "拦截", font=F_CARD_D, fill=ORANGE)

    # 中：分发层
    d.rounded_rectangle([368, 130, 640, 560], radius=12, fill=(246, 250, 255),
                        outline=(190, 214, 250), width=2)
    d.text((384, 140), "unidbg 的分发层", font=F_SEC, fill=BLUE)
    rows = [
        ("SyscallHandler", "按调用号分发 openat / read / write"),
        ("IOResolver", "把设备路径映射到本地或虚拟文件"),
        ("符号 hook", "接管属性、时间、随机数等库函数"),
        ("内存缓冲", "把内容写进 so 给的缓冲区"),
    ]
    for i, (t, de) in enumerate(rows):
        y = 180 + i * 92
        card(d, 384, y, 240, 76, t, de, accent=BLUE, bg=(255, 255, 255))

    # 右：两份来源
    arrow(d, 642, 260, 716, 260)
    card(d, 718, 170, 322, 120, "真实文件（映射）",
         "本地准备好的目录树：\n系统 so、字体、证书、配置文件",
         accent=GREEN, bg=GREEN_BG)
    card(d, 718, 330, 322, 120, "虚拟内容（现编）",
         "maps / cpuinfo / 系统属性：\n按真实格式拼出来的字符串",
         accent=ORANGE, bg=(255, 248, 235))

    # 返回
    arrow(d, 718, 500, 642, 500, color=BLUE)
    d.text((660, 472), "字节 + 长度", font=F_CARD_D, fill=BLUE)

    # 自洽检查
    d.rounded_rectangle([368, 470, 640, 590], radius=10, fill=(255, 255, 255),
                        outline=LINE, width=1)
    d.text((384, 480), "自洽性检查", font=F_CARD_T, fill=INK)
    for i, t in enumerate(["maps 里的模块要与实际加载一致", "属性里的机型要与 Build 字段一致",
                           "errno 要与真机同路径同错法"]):
        d.text((384, 512 + i * 24), "· " + t, font=F_CARD_D, fill=(80, 92, 108))

    band(d, 640, 44, "编出来的内容不必「真」，但必须与其它字段对得上；一处矛盾，一致性检查就会露馅。",
         (242, 247, 255), (201, 220, 251), (40, 60, 90))
    img.save(os.path.join(OUT, "f_u07_proc.png"), optimize=True)
    print("saved f_u07_proc.png")


def fig_fix():
    W, H = 1080, 740
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    header(d, "把不确定变成确定：先找是谁在掷骰子",
           "同一输入两次结果不同时，先固定随机源、时间与设备标识")

    items = [
        ("gettimeofday / clock_gettime", "时间戳进哈希 → 每次签名都不同"),
        ("rand / getrandom / urandom", "随机数进密钥 → 输出不可复现"),
        ("系统属性与 Build 字段", "机型、版本、序列号 → 分支走不同路径"),
        ("设备标识（ANDROID_ID 等）", "标识进摘要 → 换环境就换结果"),
        ("线程与调度顺序", "多线程竞争 → 每次交错不一样"),
    ]
    for i, (t, de) in enumerate(items):
        y = 134 + i * 92
        card(d, 50, y, 470, 78, t, de, accent=BLUE, bg=(255, 255, 255), num="①②③④⑤"[i])
        if i < 4:
            arrow(d, 285, y + 78, 285, y + 90)

    # 右：流程
    d.rounded_rectangle([580, 126, 1044, 620], radius=12, fill=(250, 250, 252),
                        outline=LINE, width=2)
    d.text((596, 136), "固定环境值的四步", font=F_SEC, fill=INK)
    steps = [
        ("① 挂日志", "把所有时间、随机、属性调用打印出来"),
        ("② 抓真机基准", "同输入在真机上跑一遍，记下返回值"),
        ("③ 固定返回", "在 unidbg 里让这些调用永远返回同一份值"),
        ("④ 回归比对", "同一输入跑两遍结果必须完全一致"),
    ]
    for i, (t, de) in enumerate(steps):
        y = 180 + i * 106
        card(d, 600, y, 424, 86, t, de, accent=INK, bg=(255, 255, 255))
        if i < 3:
            arrow(d, 812, y + 86, 812, y + 104)

    band(d, 668, 44, "不确定源固定之后，剩下的差异才是算法本身的差异。",
         (236, 250, 244), (190, 230, 210), (20, 110, 80))
    img.save(os.path.join(OUT, "f_u08_fix.png"), optimize=True)
    print("saved f_u08_fix.png")


def fig_trace():
    W, H = 1080, 760
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    header(d, "指令 trace 流水线：从几万条指令里捞出算法",
           "Hook → 记录 → 归并 → 找热点 → 看内存 → 抽伪代码")

    stages = [
        ("① 挂 CODE Hook", "emu_start 之前挂上，只记 PC 与少量寄存器"),
        ("② 环形缓冲", "固定容量循环写，避免日志把内存吃光"),
        ("③ 按模块归并", "剔除 libc 与桩，只留目标 so 的地址区间"),
        ("④ 统计热点", "命中次数最高的地址就是循环体"),
        ("⑤ 内存 Hook", "循环里反复读写的表、S 盒与密钥"),
        ("⑥ 抽伪代码", "再用真机样本逐条回归"),
    ]
    cw = (980 - 2 * 14) // 3
    for i, (t, de) in enumerate(stages):
        r, c = divmod(i, 3)
        x = 50 + c * (cw + 14)
        y = 136 + r * 210
        card(d, x, y, cw, 120, t, de, accent=BLUE, bg=(255, 255, 255), active=True)
        if c < 2:
            arrow(d, x + cw + 2, y + 60, x + cw + 12, y + 60)
    # 第一行末尾折返到第二行开头
    cx3 = 50 + 2 * (cw + 14) + cw // 2
    cx1 = 50 + cw // 2
    d.line([(cx3, 256), (cx3, 300), (cx1, 300)], fill=(160, 172, 188), width=2)
    arrow(d, cx1, 300, cx1, 344)

    # 例子块
    d.rounded_rectangle([50, 580, 1030, 668], radius=10, fill=(250, 250, 252),
                        outline=LINE, width=1)
    d.text((66, 590), "trace 片段（示意）", font=F_CARD_T, fill=INK)
    lines = [
        "0x7a1040  x0=0x4001  ldrb w1,[x0]      ; 读表",
        "0x7a1044  x0=0x4002  eor  w2,w2,w1     ; 查 S 盒",
        "0x7a1048  x0=0x4002  add  w2,w2,#0x13  ; 混淆",
    ]
    for i, ln in enumerate(lines):
        d.text((66, 614 + i * 17), ln, font=F_MONO, fill=(60, 70, 85))

    band(d, 694, 44, "命中最高的地址通常就是循环体；循环里反复读写的内存就是查表点。",
         (255, 248, 235), (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_u09_trace.png"), optimize=True)
    print("saved f_u09_trace.png")


if __name__ == "__main__":
    fig_load()
    fig_proc()
    fig_fix()
    fig_trace()
