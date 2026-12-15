# -*- coding: utf-8 -*-
"""第十部（内核逆向与漏洞利用）原理图生成：6 幅 1080x760 扁平风格图。"""
import os
import math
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
ORANGE_BG = (255, 248, 235)
LINE = (214, 222, 233)
CARD = (247, 249, 252)
GREEN = (16, 150, 110)
GREEN_BG = (236, 250, 244)
RED = (200, 60, 50)
RED_BG = (253, 240, 238)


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


def new_canvas():
    img = Image.new("RGB", (1080, 760), (255, 255, 255))
    return img, ImageDraw.Draw(img)


# ── KR-1：内核镜像分层 ─────────────────────────────────────────────
def fig_kernel_image():
    img, d = new_canvas()
    header(d, "内核镜像：从 boot.img 到 vmlinux 的每一层", "同一份内核，被包装、压缩、重定位了三次")
    layers = [
        ("boot.img", "boot header + kernel + ramdisk + dtb + cmdline", BLUE),
        ("kernel（压缩）", "gzip / lz4 压缩过的 Image，解压后才是可执行内容", INK),
        ("Image / vmlinux", "ELF 或裸镜像：.text .rodata .data .bss 各就各位", INK),
        ("运行时内存", "按 ELF 段映射 + KASLR 整体平移后的虚拟地址", GREEN),
    ]
    for i, (t, desc, col) in enumerate(layers):
        y = 132 + i * 118
        card(d, 120, y, 840, 92, t, desc, accent=col, bg=(255, 255, 255) if i % 2 == 0 else CARD, num="①②③④"[i])
        if i < 3:
            arrow(d, 540, y + 92, 540, y + 116, color=col)
    band(d, 616, 46, "解包工具：unpack_bootimg / magiskboot / mkbootimg；分析用 vmlinux-to-elf 还原符号。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 672, 46, "常见坑：kernel 段压缩格式与头里声明的不一致，解包后是乱码——先看前 4 字节魔数。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_kr01_layers.png"), optimize=True)
    print("saved f_kr01_layers.png")


# ── KR-2：符号与地址 ───────────────────────────────────────────────
def fig_symbols():
    img, d = new_canvas()
    header(d, "拿到内核地址的几条路", "静态符号表、运行时表、泄露、以及从结构里反推")
    rows = [
        ("vmlinux / System.map", "编译产物里的静态符号地址（未加 KASLR）", BLUE),
        ("/proc/kallsyms", "运行时符号表，权限收紧后常被清零或过滤", INK),
        ("kallsyms 内存表", "压缩存放，需解压；有 KASLR 时仍要加偏移", INK),
        ("指针泄露", "/proc、日志、驱动 ioctl 返回值里带出的内核指针", ORANGE),
        ("结构反推", "从 task_struct、file、cred 等对象里顺指针找", GREEN),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 128 + i * 104
        card(d, 36, y, 640, 84, t, desc, accent=col, bg=(255, 255, 255), num=str(i + 1))
        arrow(d, 676, y + 42, 730, y + 42, color=col)
        card(d, 730, y, 314, 84, ["静态地址", "运行时地址", "需 + 偏移", "反推基址", "横向遍历"][i],
             ["直接可用（无 KASLR）", "可直接用", "偏移 = 泄露 - 静态", "基址 = 泄露 - 偏移", "沿链表找目标"][i],
             accent=col, bg=CARD)
    band(d, 656, 44, "KASLR 只平移、不加密：拿到任意一个内核指针，就能算出全部符号的真实地址。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 710, 44, "自检：你的偏移算出来是不是 2MB 对齐？不是的话，泄露的不是内核指针。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    img.save(os.path.join(OUT, "f_kr02_symbols.png"), optimize=True)
    print("saved f_kr02_symbols.png")


# ── KR-3：利用链总览 ───────────────────────────────────────────────
def fig_exploit_chain():
    img, d = new_canvas()
    header(d, "内核漏洞利用的通用链", "从一个 bug 到一次提权，中间每一步都在换「原语」")
    steps = [
        ("漏洞触发", "越界 / UAF / 类型混淆", BLUE),
        ("获得原语", "读、写、或控制流", BLUE),
        ("地址泄露", "绕过 KASLR 与随机化", INK),
        ("内存布局", "把目标对象摆到可控位置", INK),
        ("改写目标", "cred、modprobe_path、页表", ORANGE),
        ("提权 / 逃逸", "拿到 root 或突破沙箱", GREEN),
    ]
    for i, (t, desc, col) in enumerate(steps):
        r, c = divmod(i, 3)
        x = 36 + c * 336
        y = 140 + r * 196
        card(d, x, y, 312, 150, t, desc, accent=col, bg=(255, 255, 255), num="①②③④⑤⑥"[i])
        if c < 2:
            arrow(d, x + 312, y + 75, x + 332, y + 75, color=col)
    arrow(d, 540, 290, 540, 334, color=ORANGE)
    band(d, 520, 48, "卡住的时候先问：我现在手里是什么原语？缺的是地址、是布局，还是触发时机？", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 580, 48, "每一步都要能单独验证：先证明能泄露，再证明能写，最后才谈提权。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 646, 48, "内核 panic 是常态：在虚拟机里做，保留串口日志与 qemu -s 调试口。", ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_kr03_chain.png"), optimize=True)
    print("saved f_kr03_chain.png")


# ── KR-4：堆布局与跨缓存 ───────────────────────────────────────────
def fig_heap():
    img, d = new_canvas()
    header(d, "内核堆：对象是怎么被摆到一起的", "SLUB 的每个 kmalloc 缓存按大小分桶，只有同桶的对象才可能相邻")
    d.rounded_rectangle([36, 126, 1044, 300], radius=12, fill=CARD, outline=LINE)
    d.text((52, 136), "kmalloc-192 缓存（简化）", font=F_SEC, fill=INK)
    blocks = [("对象 A", "msg_msg", BLUE), ("对象 B", "pipe_buffer", INK), ("对象 C", "tty_struct", INK),
              ("对象 D", "msg_msg", BLUE), ("对象 E", "空闲", GREEN)]
    for i, (t, sub, col) in enumerate(blocks):
        x = 60 + i * 194
        fill = GREEN_BG if sub == "空闲" else ((238, 244, 255) if col == BLUE else (255, 255, 255))
        d.rounded_rectangle([x, 180, x + 178, 272], radius=8, fill=fill, outline=col, width=2)
        d.text((x + 14, 194), t, font=F_CARD_T, fill=INK)
        d.text((x + 14, 226), sub, font=F_CARD_D, fill=MUTED)
    arrow(d, 60, 286, 1020, 286, color=ORANGE)
    d.text((430, 292), "同一缓存内的分配顺序 = 地址顺序", font=F_CARD_D, fill=ORANGE)

    d.text((36, 330), "越界读能读到什么，取决于邻居是谁", font=F_SEC, fill=INK)
    left = [
        ("先占位", "用可控对象填满空闲槽，制造确定性布局"),
        ("再释放", "释放目标对象，留下一个空洞"),
        ("再占位", "用同尺寸、内容可控的对象填回空洞"),
        ("触发", "对旧指针操作，读或写落到新对象上"),
    ]
    for i, (t, de) in enumerate(left):
        y = 376 + i * 92
        card(d, 36, y, 470, 78, t, de, accent=BLUE, bg=(255, 255, 255), num=str(i + 1))
    right = [
        ("msg_msg", "可控制长度与内容，常做「占位」与「读」"),
        ("pipe_buffer", "页引用 + flags，常做「写只读页」"),
        ("setxattr / seq_operations", "函数指针密集，常做「控制流」"),
        ("sk_buff / timerfd", "大小可控，跨缓存占位"),
    ]
    for i, (t, de) in enumerate(right):
        y = 376 + i * 92
        card(d, 574, y, 470, 78, t, de, accent=INK, bg=CARD)
    band(d, 748, 0, "", LINE, LINE, INK)
    img.save(os.path.join(OUT, "f_kr04_heap.png"), optimize=True)
    print("saved f_kr04_heap.png")


# ── KR-5：提权目标 ────────────────────────────────────────────────
def fig_priv_esc():
    img, d = new_canvas()
    header(d, "提权的几条常见落点", "拿到写原语之后，改哪里最稳")
    items = [
        ("cred 结构", "直接改 uid/gid 与 cap，最干净；但要先找到当前进程的 cred", BLUE),
        ("modprobe_path", "触发未知格式执行，让内核帮你跑脚本；需要写全局变量", INK),
        ("core_pattern", "崩溃时由内核执行的程序；常配合 coredump 触发", INK),
        ("页表", "改 PTE 把物理页映射成可写；权限最高，风险也最大", ORANGE),
        ("函数指针", "替换某个 ops 里的回调，跳到提权 gadget 或伪造对象", GREEN),
    ]
    for i, (t, de, col) in enumerate(items):
        y = 128 + i * 100
        card(d, 36, y, 1008, 84, t, de, accent=col, bg=(255, 255, 255) if i % 2 == 0 else CARD, num="①②③④⑤"[i])
    band(d, 644, 46, "改 cred 前：先确认当前进程的 cred 地址怎么拿——通常顺着 task_struct → cred 指针。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 700, 46, "改完立刻验证：id 是否变了、能否读 root 文件、再跑一次是否还活着（有些结构会被复用）。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_kr05_priv.png"), optimize=True)
    print("saved f_kr05_priv.png")


# ── KR-6：内核加固与对抗 ───────────────────────────────────────────
def fig_hardening():
    img, d = new_canvas()
    header(d, "内核加固：每一层在拦什么", "知道每道墙拦的是哪一步，才知道自己卡在哪")
    rows = [
        ("KASLR", "地址随机化", "泄露一个指针即可算偏移", ORANGE),
        ("KPTI", "内核页表隔离", "需要单独的页表操作或 gadget", INK),
        ("PAC / BTI", "指针认证与跳转校验", "找未签名指针，或改数据不改控制流", INK),
        ("CFI", "间接调用类型校验", "只能跳合法目标，走数据篡改", INK),
        ("SMEP / SMAP", "禁止内核执行/访问用户页", "用内核内 gadget 与内核数据", INK),
        ("SELinux", "强制访问控制", "策略层，改 cred 后仍受域限制", GREEN),
        ("dm-verity / AVB", "完整性校验", "分区层，改镜像前先处理签名", GREEN),
    ]
    for i, (t, desc, fix, col) in enumerate(rows):
        y = 126 + i * 84
        card(d, 36, y, 220, 68, t, desc, accent=col, bg=CARD)
        arrow(d, 262, y + 34, 300, y + 34, color=col)
        card(d, 300, y, 744, 68, "常见应对", fix, accent=col, bg=(255, 255, 255))
    band(d, 726, 28, "", LINE, LINE, INK)
    img.save(os.path.join(OUT, "f_kr06_hardening.png"), optimize=True)
    print("saved f_kr06_hardening.png")


if __name__ == "__main__":
    fig_kernel_image()
    fig_symbols()
    fig_exploit_chain()
    fig_heap()
    fig_priv_esc()
    fig_hardening()
