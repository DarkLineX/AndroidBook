# -*- coding: utf-8 -*-
"""第十一部（ROM 编译与定制）原理图生成：6 幅 1080x760 扁平风格图。"""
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
ORANGE_BG = (255, 248, 235)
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


def card(d, x, y, w, h, title, desc, accent=BLUE, bg=CARD, num=None):
    d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=bg, outline=LINE, width=1)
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
    import math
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


def canvas():
    img = Image.new("RGB", (1080, 760), (255, 255, 255))
    return img, ImageDraw.Draw(img)


# ── R-1：AOSP 构建流水线 ───────────────────────────────────────────
def fig_aosp_pipeline():
    img, d = canvas()
    header(d, "AOSP 构建流水线：从源码到镜像", "repo sync → lunch → soong → ninja → 打包")
    steps = [
        ("repo sync", "拉齐数百个 git 仓库"),
        ("lunch", "选 product 与变体"),
        ("Soong", "Android.bp → ninja"),
        ("ninja", "并行编译与链接"),
        ("打包", "system/vendor/boot"),
    ]
    for i, (t, de) in enumerate(steps):
        x = 36 + i * 202
        card(d, x, 140, 188, 118, t, de, accent=BLUE, bg=(255, 255, 255), num="①②③④⑤"[i])
        if i < 4:
            arrow(d, x + 188, 199, x + 200, 199, color=BLUE)
    d.text((36, 292), "产物都落在 out/target/product/<device>/", font=F_SEC, fill=INK)
    outs = [
        ("system.img", "system 分区：framework、应用、库"),
        ("vendor.img", "厂商闭源库与配置"),
        ("boot.img", "内核 + ramdisk + dtb"),
        ("super.img", "动态分区容器，包含上面几块"),
    ]
    for i, (t, de) in enumerate(outs):
        x = 36 + i * 254
        card(d, x, 336, 238, 110, t, de, accent=INK, bg=CARD)
    band(d, 480, 46, "第一次全编要几小时；之后增量编只重编改动的模块，几分钟就能出镜像。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 540, 46, "环境：Ubuntu 20.04/22.04 + 至少 16GB 内存 + 200GB 磁盘；用 cgroups 限制 ninja 并发。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 600, 46, "常见错误：repo 拉取超时、ccache 未配置、Java 版本不对——先看 out/ 里的 last 日志。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_r01_pipeline.png"), optimize=True)
    print("saved f_r01_pipeline.png")


# ── R-2：设备树与产品配置 ──────────────────────────────────────────
def fig_device_tree():
    img, d = canvas()
    header(d, "设备配置：一台机器怎么被描述出来", "设备树、BoardConfig、产品 mk、vendor blobs 四件套")
    items = [
        ("device/<vendor>/<codename>/", "设备树：BoardConfig.mk、AndroidProducts.mk、init 脚本", BLUE),
        ("vendor/<vendor>/<codename>/", "vendor blobs 与厂商配置", INK),
        ("hardware/", "HAL 实现，常来自设备树或厂商", INK),
        ("kernel/", "内核源码或预编译 Image", GREEN),
    ]
    for i, (t, de, col) in enumerate(items):
        y = 130 + i * 110
        card(d, 36, y, 560, 92, t, de, accent=col, bg=(255, 255, 255), num="①②③④"[i])
    d.rounded_rectangle([640, 130, 1044, 522], radius=12, fill=CARD, outline=LINE)
    d.text((660, 144), "编译时谁读谁", font=F_SEC, fill=INK)
    chain = ["AndroidProducts.mk", "product.mk", "BoardConfig.mk", "device tree .dts", "vendor.mk"]
    for i, t in enumerate(chain):
        y = 190 + i * 62
        d.rounded_rectangle([664, y, 1020, y + 44], radius=8, fill=(255, 255, 255), outline=LINE)
        d.text((680, y + 11), t, font=F_CARD_D, fill=INK)
        if i < len(chain) - 1:
            arrow(d, 842, y + 44, 842, y + 60)
    band(d, 552, 46, "移植的第一步不是改代码，而是让这套配置能被 lunch 选中并编过。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 610, 46, "设备树里的内存地址、中断号写错，内核会在早期启动时静默挂掉——先对原厂 dts 逐项比。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_r02_device.png"), optimize=True)
    print("saved f_r02_device.png")


# ── R-3：GKI 与 vendor 模块 ────────────────────────────────────────
def fig_gki():
    img, d = canvas()
    header(d, "GKI：内核与厂商代码的边界", "通用内核镜像 + vendor 模块，靠符号表对齐")
    card(d, 36, 132, 470, 150, "GKI 内核（boot.img）", "通用镜像：调度、内存、文件系统、驱动框架\n同版本多设备共用，签名与 AVB 一起走", accent=BLUE, bg=(255, 255, 255), num="①")
    card(d, 574, 132, 470, 150, "vendor 分区", "厂商 .ko 模块、设备树、固件、HAL\n与内核通过导出符号交互", accent=INK, bg=CARD, num="②")
    arrow(d, 506, 200, 572, 200, color=BLUE)
    arrow(d, 572, 240, 506, 240, color=ORANGE)
    d.text((508, 172), "符号", font=F_CARD_D, fill=BLUE)
    d.text((508, 244), "加载", font=F_CARD_D, fill=ORANGE)
    d.text((36, 320), "对齐靠三样东西", font=F_SEC, fill=INK)
    three = [
        ("符号列表", "内核导出哪些符号给模块，名单写在 kernel symbol list"),
        ("ABI 检查", "模块引用的符号必须与内核导出的一致"),
        ("modules.load", "启动时按顺序加载 vendor 模块"),
    ]
    for i, (t, de) in enumerate(three):
        x = 36 + i * 336
        card(d, x, 362, 316, 112, t, de, accent=GREEN, bg=GREEN_BG)
    band(d, 500, 46, "自己编内核时：必须用对应版本的 GKI 源码与预编译符号列表，否则模块加载失败。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 558, 46, "排查加载失败：dmesg 里搜 \"Unknown symbol\" 与 \"version magic\"，两条分别对应符号与版本。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    img.save(os.path.join(OUT, "f_r03_gki.png"), optimize=True)
    print("saved f_r03_gki.png")


# ── R-4：AVB 校验链 ───────────────────────────────────────────────
def fig_avb():
    img, d = canvas()
    header(d, "AVB 与 dm-verity：两道完整性闸门", "启动时校验一次，运行时按块校验")
    card(d, 36, 132, 300, 120, "vbmeta", "分区哈希、描述符、签名", accent=BLUE, bg=(255, 255, 255), num="①")
    card(d, 390, 132, 300, 120, "boot / system / vendor", "被校验的分区", accent=INK, bg=CARD, num="②")
    card(d, 744, 132, 300, 120, "设备内置公钥", "信任根，写死在只读区", accent=GREEN, bg=GREEN_BG, num="③")
    arrow(d, 336, 192, 388, 192, color=BLUE)
    arrow(d, 744, 192, 692, 192, color=GREEN)
    d.text((36, 284), "启动时：", font=F_SEC, fill=INK)
    boot_steps = ["读 vbmeta → 验签", "算各分区哈希 → 比对", "不通过 → 停机或进 recovery"]
    for i, t in enumerate(boot_steps):
        x = 36 + i * 336
        card(d, x, 322, 316, 76, t, ["用内置公钥验证 vbmeta 签名", "逐分区计算哈希并与记录比较", "失败时根据标志决定停机或回退"][i],
             accent=BLUE, bg=(255, 255, 255))
    d.text((36, 426), "运行时：dm-verity", font=F_SEC, fill=INK)
    rt = ["哈希树：每块数据的哈希逐层汇总", "根哈希写进 vbmeta", "读块时按树校验，对不上就 I/O 错"]
    for i, t in enumerate(rt):
        x = 36 + i * 336
        card(d, x, 464, 316, 76, t, ["块大小通常 4KB，逐层建树", "根哈希是信任起点", "篡改当场暴露"][i],
             accent=GREEN, bg=GREEN_BG)
    band(d, 570, 46, "改镜像想让它启动：要么重新签 vbmeta 并刷入公钥（需解锁），要么在启动链上绕过校验。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 628, 46, "userdebug 版本允许 adb root 与关闭 verity（adb disable-verity），这是调试的常用入口。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    img.save(os.path.join(OUT, "f_r04_avb.png"), optimize=True)
    print("saved f_r04_avb.png")


# ── R-5：分区布局 ─────────────────────────────────────────────────
def fig_partitions():
    img, d = canvas()
    header(d, "Android 分区布局：东西都装在哪", "静态分区与动态分区（super）两种布局")
    d.text((36, 128), "静态分区（老设备）", font=F_SEC, fill=INK)
    names = [("boot", 120, BLUE), ("dtbo", 90, INK), ("vbmeta", 100, GREEN), ("system", 170, BLUE),
             ("vendor", 140, INK), ("product", 120, BLUE), ("userdata", 160, ORANGE)]
    x = 36
    for t, w, col in names:
        d.rounded_rectangle([x, 170, x + w - 6, 230], radius=8, fill=(255, 255, 255), outline=col, width=2)
        d.text((x + 12, 190), t, font=F_CARD_D, fill=INK)
        x += w
    d.text((36, 268), "动态分区（Android 10+，super.img 内）", font=F_SEC, fill=INK)
    d.rounded_rectangle([36, 310, 1044, 400], radius=12, fill=CARD, outline=LINE, width=2)
    x = 52
    for t, w, col in [("system_a", 220, BLUE), ("vendor_a", 180, INK), ("product_a", 160, BLUE),
                      ("odm_a", 120, GREEN), ("system_b", 220, (150, 170, 200)), ("空闲", 140, (200, 208, 220))]:
        d.rounded_rectangle([x, 326, x + w - 8, 384], radius=8, fill=(255, 255, 255), outline=col, width=2)
        d.text((x + 12, 346), t, font=F_CARD_D, fill=INK)
        x += w
    band(d, 430, 46, "super 是容器：内部再切出 system/vendor/product/odm，用 lpmetadata 描述边界。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 488, 46, "A/B 设备有两套槽位：改坏一个槽，还能从另一个槽启动。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 546, 46, "定制时最常动的是 system（应用、框架）与 vendor（驱动、配置），product 放品牌定制。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_r05_partitions.png"), optimize=True)
    print("saved f_r05_partitions.png")


# ── R-6：定制与回滚闭环 ───────────────────────────────────────────
def fig_custom_loop():
    img, d = canvas()
    header(d, "定制闭环：改 → 编 → 刷 → 验 → 回滚", "每一步都要能退回去，才敢继续往下改")
    steps = [
        ("改", "替换 APK、so、脚本、配置"),
        ("编", "增量编译，只出受影响的镜像"),
        ("刷", "fastboot / Odin / recovery 刷入"),
        ("验", "开机、服务、日志、功能"),
        ("回滚", "失败切回旧槽或旧镜像"),
    ]
    for i, (t, de) in enumerate(steps):
        ang = -90 + i * 72
        rad = 200
        cx, cy = 540, 380
        import math
        x = cx + rad * math.cos(math.radians(ang)) - 100
        y = cy + rad * math.sin(math.radians(ang)) - 55
        card(d, int(x), int(y), 200, 110, t, de, accent=BLUE if i < 4 else ORANGE, bg=(255, 255, 255), num="①②③④⑤"[i])
    d.ellipse([cx - 90, cy - 40, cx + 90, cy + 40], outline=LINE, width=2)
    d.text((cx - 62, cy - 12), "小步迭代", font=F_CARD_T, fill=MUTED)
    band(d, 630, 46, "回滚是设计的一部分：刷之前先确认旧镜像在手，或确认设备支持 A/B 回退。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 688, 46, "每改一处只改一件事，否则出了问题不知道是哪一步引起的。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    img.save(os.path.join(OUT, "f_r06_loop.png"), optimize=True)
    print("saved f_r06_loop.png")


if __name__ == "__main__":
    fig_aosp_pipeline()
    fig_device_tree()
    fig_gki()
    fig_avb()
    fig_partitions()
    fig_custom_loop()
