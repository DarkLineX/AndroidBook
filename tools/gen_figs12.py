# -*- coding: utf-8 -*-
"""第十二批原理图：寻址模式、栈回溯、NEON 通道、Soong 构建流水线。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_figs_kr import (new_canvas, header, card, arrow, band, wrap,
                         INK, MUTED, BLUE, BLUE_BG, ORANGE, ORANGE_BG, LINE, CARD,
                         GREEN, GREEN_BG, RED, RED_BG, OUT, F_CARD_T, F_CARD_D, F_MONO)


def fig_addr():
    img, d = new_canvas()
    header(d, "寻址模式：一条 ldr 的地址是怎么算出来的",
           "地址 = 基址 + 变址（移位/扩展）+ 立即数偏移")
    parts = [
        ("基址", "x1 / sp / pc", "数组或结构体的起始地址", BLUE),
        ("变址", "w2", "循环变量 i，可带 lsl / uxtw", ORANGE),
        ("偏移", "#4", "结构体字段偏移或数组下标", GREEN),
    ]
    for i, (t, reg, desc, col) in enumerate(parts):
        x = 36 + i * 340
        card(d, x, 130, 300, 120, t + "（" + reg + "）", desc, accent=col,
             bg=(255, 255, 255), num="①②③"[i])
        if i < 2:
            d.text((x + 306, 165), "+", font=F_CARD_T, fill=INK)
    d.line([36, 268, 1044, 268], fill=LINE, width=1)

    rows = [
        ("ldr w0, [x1, #16]", "基址 + 立即数", "结构体字段：*(int*)(x1 + 16)"),
        ("ldr w0, [x1, x2, lsl #2]", "基址 + 变址 << 2", "int 数组：x1[x2]"),
        ("ldrb w0, [x1, x2, uxtw]", "基址 + 无符号扩展变址", "字节数组：unsigned char 下标"),
        ("ldr x0, [x1, #8]!", "写回（pre-index）", "指针前进：x1 += 8 再取值"),
        ("ldr x0, [x1], #8", "后写回（post-index）", "先取值，再 x1 += 8"),
    ]
    for i, (ins, mode, mean) in enumerate(rows):
        y = 288 + i * 82
        card(d, 60, y, 960, 66, ins, mode + "  →  " + mean, accent=BLUE,
             bg=(255, 255, 255) if i % 2 == 0 else CARD)
    band(d, 700, 44, "看到 [基址, 变址, 移位] 就是数组；看到 [基址, #偏移] 就是结构体字段。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_ar15_addr.png"), optimize=True)
    print("saved f_ar15_addr.png")


def fig_unwind():
    img, d = new_canvas()
    header(d, "栈回溯：顺着 x29 链从崩溃点走回 main",
           "每一帧只存两样东西：上一帧的 x29 和本函数的返回地址")

    frames = [("main 帧", "x29 = 0x7ff00040", "返回地址 = 0（到顶）"),
              ("foo 帧", "x29 = 0x7ff00010", "返回地址 = main+0x38"),
              ("bar 帧", "x29 = 0x7fefff80", "返回地址 = foo+0x24"),
              ("崩溃现场", "x29 = 0x7fefff40", "x30 = bar+0x1c")]
    for i, (name, f, ret) in enumerate(frames):
        y = 128 + i * 108
        card(d, 60, y, 420, 88, name, f + "；" + ret, accent=BLUE if i else GREEN,
             bg=(255, 255, 255), num="①②③④"[i])

    # 右侧：内存里的链
    d.rounded_rectangle([540, 128, 1020, 560], radius=12, fill=(250, 250, 252),
                        outline=LINE, width=2)
    d.text((560, 138), "内存里的帧记录（每帧 16 字节）", font=F_CARD_T, fill=INK)
    cells = [("0x7fefff40", "x29 → 0x7fefff80", "返回地址 bar+0x1c"),
             ("0x7fefff80", "x29 → 0x7ff00010", "返回地址 foo+0x24"),
             ("0x7ff00010", "x29 → 0x7ff00040", "返回地址 main+0x38"),
             ("0x7ff00040", "x29 → 0x00000000", "返回地址 0（到顶）")]
    for i, (addr, a, b) in enumerate(cells):
        y = 180 + i * 92
        d.rounded_rectangle([560, y, 1000, y + 74], radius=8, fill=(255, 255, 255),
                            outline=LINE, width=1)
        d.text((572, y + 8), addr, font=F_CARD_D, fill=BLUE)
        d.text((572, y + 28), a, font=F_CARD_D, fill=(80, 92, 108))
        d.text((572, y + 48), b, font=F_CARD_D, fill=(80, 92, 108))
        if i < 3:
            arrow(d, 780, y + 74, 780, y + 90, color=ORANGE)

    band(d, 620, 44, "读 [x29] 得到上一帧，读 [x29+8] 得到返回地址，循环到 0 即调用链顶端。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 676, 44, "没有 x29 链的库（-fomit-frame-pointer）要走 .eh_frame unwind 表。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_ar16_unwind.png"), optimize=True)
    print("saved f_ar16_unwind.png")


def fig_neon():
    img, d = new_canvas()
    header(d, "NEON：一条指令同时算很多份",
           "128 位寄存器按元素宽度切成 16 / 8 / 4 / 2 个通道")
    lanes = [(".i8 / .b8", 16, "16 个 8 位通道", "字节处理、查表、位运算"),
             (".i16 / .h8", 8, "8 个 16 位通道", "音频采样、半字哈希"),
             (".i32 / .s4", 4, "4 个 32 位通道", "整型数组批量运算"),
             (".i64 / .d2", 2, "2 个 64 位通道", "双精度浮点")]
    for i, (suf, n, lanes_txt, use) in enumerate(lanes):
        y = 130 + i * 112
        card(d, 60, y, 460, 92, suf + "  ·  " + lanes_txt, use, accent=BLUE,
             bg=(255, 255, 255), num="①②③④"[i])
        # 画通道格子
        w = 460 // n
        for k in range(n):
            x = 560 + k * w
            d.rectangle([x, y + 20, x + w - 4, y + 72], fill=BLUE_BG, outline=BLUE)
        d.text((560, y + 76), "128 bit", font=F_CARD_D, fill=MUTED)

    band(d, 590, 44, "看到 v 寄存器 + 小元素宽度 + 批量访存：先想「一次处理一整块数据」。",
         GREEN_BG, (190, 230, 210), (20, 110, 80))
    band(d, 646, 44, "vadd.i8 v0, v1, v2 就是 16 组并行加法，循环被硬件一次干完。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_ar17_neon.png"), optimize=True)
    print("saved f_ar17_neon.png")


def fig_soong():
    img, d = new_canvas()
    header(d, "Soong 构建流水线：Android.bp 是怎么变成镜像的",
           "声明式描述 → 模块对象 → 依赖图 → 编译命令 → 安装规则")
    steps = [
        ("解析 Android.bp", "每个目录的 bp 被扫成模块声明"),
        ("生成模块对象", "cc_library / android_app 各由工厂创建"),
        ("排依赖", "按 deps 排出有向无环图，被依赖者先编"),
        ("拼编译命令", "源文件、头文件路径、宏拼成 clang 命令行"),
        ("安装进分区", "按 install 规则落进 system / vendor"),
    ]
    for i, (t, de) in enumerate(steps):
        y = 128 + i * 94
        card(d, 60, y, 480, 78, t, de, accent=BLUE, bg=(255, 255, 255),
             num="①②③④⑤"[i])
        if i < 4:
            arrow(d, 300, y + 78, 300, y + 92)

    d.rounded_rectangle([580, 128, 1020, 600], radius=12, fill=(250, 250, 252),
                        outline=LINE, width=2)
    d.text((600, 138), "一个最小模块", font=F_CARD_T, fill=INK)
    lines = [
        "cc_library_shared {",
        "    name: \"libfoo\",",
        "    srcs: [\"foo.c\"],",
        "    shared_libs: [\"liblog\"],",
        "    cflags: [\"-O2\"],",
        "}",
    ]
    for i, ln in enumerate(lines):
        d.text((600, 178 + i * 30), ln, font=F_MONO, fill=(60, 70, 85))
    d.text((600, 372), "产出", font=F_CARD_T, fill=INK)
    d.text((600, 404), "out/.../libfoo.so", font=F_CARD_D, fill=GREEN)
    d.text((600, 440), "→ 装进 system/lib64/", font=F_CARD_D, fill=GREEN)
    d.text((600, 500), "改一处 bp，只重编受影响的模块。", font=F_CARD_D, fill=MUTED)

    band(d, 640, 44, "Android.bp 只写「要什么」，怎么编、装哪里由 Soong 决定。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    img.save(os.path.join(OUT, "f_r10_soong.png"), optimize=True)
    print("saved f_r10_soong.png")


if __name__ == "__main__":
    fig_addr()
    fig_unwind()
    fig_neon()
    fig_soong()
