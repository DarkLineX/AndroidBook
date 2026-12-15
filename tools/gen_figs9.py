# -*- coding: utf-8 -*-
"""第九批原理图：提权落点、内核调试、模块加载、super 分区、SELinux 判定、A/B OTA。"""
import os, sys, math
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

def font(p, s): return ImageFont.truetype(p, s)
F_TITLE = font(FB, 34)
F_SUB = font(FR, 18)
F_CARD_T = font(FB, 16)
F_CARD_D = font(FR, 13.5)
F_NOTE = font(FR, 16)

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
    if cur: lines.append(cur)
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
        if dy + 18 > y + h - 2: break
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

# ── 1. cred 结构与提权路径 ──────────────────────────────────────
def fig_cred_chain():
    img, d = new_canvas()
    header(d, "从任意写到 uid=0：cred 这条最短路径", "拿到写原语后，顺着 current → task_struct → cred 改几个字段")
    rows = [
        ("current", "ARM64 通过 SP_EL0 或 per-cpu 变量拿到当前 task_struct", BLUE),
        ("task_struct", "按 BTF 查到的偏移读出 cred 指针", INK),
        ("cred", "uid / euid / gid / egid 改成 0，cap_effective 全 1", INK),
        ("验证", "用户态 getuid() 返回 0，能读 /data 下的 root 文件", GREEN),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 132 + i * 104
        card(d, 90, y, 900, 84, t, desc, accent=col,
             bg=(255, 255, 255) if i % 2 == 0 else CARD, num="①②③④"[i])
        if i < 3:
            arrow(d, 540, y + 84, 540, y + 102, color=col)
    band(d, 560, 44, "关键字段：uid、euid、suid、fsuid 是四个独立字段，只改一个可能仍被拒。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 616, 44, "改完先保存原值：出问题时能原样写回去，避免系统进入半死状态。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 672, 44, "注意引用计数：cred 通常只读共享，直接改共享对象会污染其他进程。",
         RED_BG, (240, 190, 185), (140, 40, 30))
    img.save(os.path.join(OUT, "f_kr07_cred.png"), optimize=True)
    print("saved f_kr07_cred.png")

# ── 2. 内核调试三件套 ────────────────────────────────────────────
def fig_kr_debug():
    img, d = new_canvas()
    header(d, "内核调试三件套：QEMU、ftrace、kprobe", "一个用来造环境，一个看函数调用，一个在任意指令打点")
    cols = [
        ("QEMU + gdb", "起一台可暂停的虚拟设备，-s -S 开 gdb 端口，断点、单步、看寄存器都靠它", BLUE),
        ("ftrace", "挂 debugfs，按函数名或事件过滤，记录谁在什么时候调了谁", GREEN),
        ("kprobe", "在任意指令地址插探针，打印寄存器与内存，不需要重编内核", ORANGE),
    ]
    for i, (t, desc, col) in enumerate(cols):
        x = 36 + i * 340
        card(d, x, 140, 316, 150, t, desc, accent=col, bg=(255, 255, 255), num="①②③"[i])
    arrow(d, 352, 290, 352, 330, color=BLUE)
    arrow(d, 692, 290, 692, 330, color=GREEN)
    card(d, 36, 330, 996, 96, "统一的落点：vmlinux 符号",
         "三样工具打印的都是地址；只有配上带符号的 vmlinux，地址才能翻译成函数名与源码行。",
         accent=INK, bg=CARD)
    band(d, 452, 44, "调试内核时加 nokaslr：地址固定，符号才对得上。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 508, 44, "ftrace 看「谁调了谁」，kprobe 看「那一刻寄存器里是什么」。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 564, 44, "崩溃日志用 pstore / ramoops 保存，重启后还能拿到上一次的堆栈。", ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_kr08_debug.png"), optimize=True)
    print("saved f_kr08_debug.png")

# ── 3. 内核模块加载 ──────────────────────────────────────────────
def fig_ko_load():
    img, d = new_canvas()
    header(d, "insmod 之后：一个 .ko 是怎么进入内核的", "校验 → 解析符号 → 重定位 → 调 init → 挂进模块链表")
    rows = [
        ("读入与校验", "检查 ELF 头与 vermagic，确认模块与当前内核版本匹配", BLUE),
        ("解析符号", "未定义符号逐个在 kallsyms 中查找，找不到就加载失败", INK),
        ("重定位", "按内核实际地址修正代码与数据段里的引用", INK),
        ("调用 init", "执行 module_init 注册的函数，设备、钩子在这里挂上", GREEN),
        ("常驻内核", "模块挂入模块链表，导出自己声明的符号", INK),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 130 + i * 88
        card(d, 36, y, 600, 72, t, desc, accent=col, bg=(255, 255, 255) if i % 2 == 0 else CARD, num=str(i + 1))
        if i < 4:
            arrow(d, 336, y + 72, 336, y + 86, color=col)
    right = [
        ("签名失败", "dmesg 里有 module verification failed", RED),
        ("符号缺失", "Unknown symbol in module", ORANGE),
        ("版本不符", "version magic 不匹配", INK),
        ("SELinux 拦截", "avc denied kernel_load_module", GREEN),
    ]
    for i, (t, desc, col) in enumerate(right):
        y = 130 + i * 100
        card(d, 668, y, 376, 84, t, desc, accent=col, bg=CARD)
    band(d, 606, 44, "四类失败对应四个检查点：签名、符号、版本、策略。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 662, 44, "逆向厂商 .ko 时，先 readelf -s 看导入符号，就知道它依赖内核哪些接口。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_kr09_module.png"), optimize=True)
    print("saved f_kr09_module.png")

# ── 4. super 动态分区 ────────────────────────────────────────────
def fig_super():
    img, d = new_canvas()
    header(d, "super 动态分区：一个容器，多个逻辑分区", "静态布局每个分区固定大小；动态布局共享一块空间")
    card(d, 36, 132, 460, 92, "静态分区", "boot / system / vendor / product 各自独立，大小写死在分区表里", accent=INK, bg=CARD)
    card(d, 584, 132, 460, 92, "动态分区", "只有一个 super，system / vendor / product 是它里面的子分区", accent=BLUE, bg=(255, 255, 255))
    # super 容器示意
    d.rounded_rectangle([36, 250, 1044, 360], radius=12, fill=(247, 249, 252), outline=LINE, width=2)
    d.text((52, 262), "super.img", font=F_CARD_T, fill=INK)
    segs = [("lpmetadata", 120, INK), ("system", 300, BLUE), ("vendor", 220, GREEN), ("product", 200, ORANGE)]
    x = 180
    for name, w, col in segs:
        d.rounded_rectangle([x, 286, x + w, 344], radius=8, fill=col, outline=col, width=1)
        d.text((x + 12, 306), name, font=F_CARD_T, fill=(255, 255, 255))
        x += w + 8
    band(d, 384, 44, "lpmetadata 记录每个子分区的名字、大小与偏移——改大小就是改这张表。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 440, 44, "lpdump super.img 看布局；lpmake 按新表重打包；fastboot flash super 刷入。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 496, 44, "A/B 设备有两套槽位（_a / _b），super 里也各有一份，别刷错槽。", ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_r07_super.png"), optimize=True)
    print("saved f_r07_super.png")

# ── 5. SELinux 判定流程 ──────────────────────────────────────────
def fig_sepolicy():
    img, d = new_canvas()
    header(d, "一次访问是怎么被 SELinux 判定通过的", "进程域 × 文件标签 × 访问类型 → 查规则表")
    card(d, 36, 140, 300, 96, "进程（域）", "scontext：u:r:my_daemon:s0\n进程启动时由 init 转换得到", accent=BLUE, bg=(255, 255, 255))
    card(d, 372, 140, 300, 96, "文件（类型）", "tcontext：u:object_r:my_config_file:s0\n由 file_contexts 打标签", accent=GREEN, bg=CARD)
    card(d, 708, 140, 336, 96, "访问类型", "class=file  permission=read", accent=ORANGE, bg=(255, 255, 255))
    arrow(d, 186, 236, 522, 300, color=BLUE)
    arrow(d, 522, 236, 522, 300, color=GREEN)
    arrow(d, 876, 236, 522, 300, color=ORANGE)
    card(d, 300, 300, 440, 84, "查 allow 规则表", "avc_has_perm：把三个输入拼成一条查询", accent=INK, bg=CARD, num="④")
    arrow(d, 520, 384, 520, 424, color=INK)
    card(d, 300, 424, 210, 72, "匹配", "放行，访问继续", accent=GREEN, bg=GREEN_BG)
    card(d, 530, 424, 210, 72, "不匹配", "EACCES + avc denied", accent=RED, bg=RED_BG)
    band(d, 528, 44, "看日志里 scontext 与 tcontext，判断该改标签还是补 allow 规则。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 584, 44, "audit2allow 只是把日志翻译成规则，不是“自动修好”——要确认权限最小。", ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_r08_sepolicy.png"), optimize=True)
    print("saved f_r08_sepolicy.png")

# ── 6. A/B OTA 更新 ──────────────────────────────────────────────
def fig_ota():
    img, d = new_canvas()
    header(d, "A/B 无缝更新：为什么重启一次就升级完了", "当前槽在跑，后台往另一槽写，写完切槽重启")
    steps = [
        ("当前槽 A", "系统正常运行在 slot A", BLUE),
        ("后台写入 B", "下载并写入 slot B，A 不受影响", INK),
        ("标记 B 可启动", "在 misc / 元数据里把 B 标为 active", ORANGE),
        ("重启进 B", "bootloader 按标记加载 slot B", GREEN),
        ("验证成功", "启动完成后把 B 标记为成功", BLUE),
    ]
    for i, (t, desc, col) in enumerate(steps):
        x = 36 + i * 202
        card(d, x, 140, 186, 100, t, desc, accent=col, bg=(255, 255, 255) if i % 2 == 0 else CARD, num=str(i + 1))
        if i < 4:
            arrow(d, x + 186, 190, x + 200, 190, color=col)
    band(d, 268, 44, "OTA 包是整包，不是补丁：A 槽还在跑，B 槽是完整的一份系统。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 324, 44, "启动失败会自动回滚到 A：因为 A 仍标记为可启动。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 380, 44, "手动刷机时注意 fastboot flash boot_a 与 boot_b 的区别，别刷错槽。", ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 436, 44, "只有一套槽位的设备没有无缝更新，升级期间系统会停用一段时间。", RED_BG, (240, 190, 185), (140, 40, 30))
    img.save(os.path.join(OUT, "f_r09_ota.png"), optimize=True)
    print("saved f_r09_ota.png")

if __name__ == "__main__":
    fig_cred_chain()
    fig_kr_debug()
    fig_ko_load()
    fig_super()
    fig_sepolicy()
    fig_ota()
