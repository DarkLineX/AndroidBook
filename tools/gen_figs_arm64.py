# -*- coding: utf-8 -*-
"""第十二部（ARM64 汇编）原理图生成：6 幅 1080x760 扁平风格图。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_figs_kr import (new_canvas, header, card, arrow, band, wrap,
                         INK, MUTED, BLUE, BLUE_BG, ORANGE, ORANGE_BG, LINE, CARD,
                         GREEN, GREEN_BG, RED, RED_BG, F_TITLE, F_SUB, F_SEC,
                         F_CARD_T, F_CARD_D, F_NOTE, F_MONO, OUT)


def fig_regs():
    img, d = new_canvas()
    header(d, "ARM64 寄存器全景：31 个通用寄存器 + SP + PC", "每个寄存器都是 64 位；Wn 是 Xn 的低 32 位，写 Wn 会把 Xn 的高 32 位清零")
    d.rounded_rectangle([36, 126, 1044, 386], radius=12, fill=CARD, outline=LINE)
    d.text((52, 136), "通用寄存器 X0 – X30", font=F_SEC, fill=INK)
    roles = {
        0: ("X0", "返回值 / 参数1", BLUE), 1: ("X1", "参数2", INK), 2: ("X2", "参数3", INK),
        3: ("X3", "参数4", INK), 4: ("X4", "参数5", INK), 5: ("X5", "参数6", INK),
        6: ("X6", "参数7", INK), 7: ("X7", "参数8", INK),
        8: ("X8", "syscall 号", ORANGE), 9: ("X9", "临时", MUTED),
        29: ("X29", "帧指针 FP", GREEN), 30: ("X30", "链接 LR", GREEN),
    }
    for i in range(31):
        r, c = divmod(i, 8)
        x = 52 + c * 124
        y = 162 + r * 58
        t, role, col = roles.get(i, ("X%d" % i, "被调者保存" if i >= 19 else "临时", MUTED))
        d.rounded_rectangle([x, y, x + 114, y + 50], radius=8, fill=(255, 255, 255), outline=col, width=2)
        d.text((x + 10, y + 4), t, font=F_CARD_T, fill=INK)
        d.text((x + 10, y + 27), role, font=F_CARD_D, fill=col if col != MUTED else MUTED)
    d.text((36, 400), "特殊寄存器", font=F_SEC, fill=INK)
    specials = [
        ("SP", "栈指针，16 字节对齐", BLUE),
        ("PC", "当前指令地址，不直接可读写", ORANGE),
        ("NZCV", "条件标志：负/零/进位/溢出", INK),
        ("V0–V31", "128 位向量/浮点寄存器", GREEN),
    ]
    for i, (t, desc, col) in enumerate(specials):
        x = 36 + i * 254
        card(d, x, 434, 244, 74, t, desc, accent=col, bg=(255, 255, 255))
    band(d, 532, 46, "调用约定（AAPCS64）：X0–X7 传参，X0 返值；X19–X28、X29、X30 被调者保存；X9–X15 调用者保存。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 590, 46, "写 W0 等于把 X0 高 32 位清零——这是 32 位与 64 位混用时最常见的 bug。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 648, 46, "读汇编先问三件事：参数在哪、返回值在哪、哪个寄存器是循环变量。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_ar01_regs.png"), optimize=True)
    print("saved f_ar01_regs.png")


def fig_loadstore():
    img, d = new_canvas()
    header(d, "加载与存储：ARM64 是 Load/Store 架构", "运算只发生在寄存器之间，内存只能通过 ldr / str 系列读写")
    left = [
        ("ldr x0, [x1]", "从地址 x1 读 8 字节到 x0"),
        ("ldr w0, [x1]", "读 4 字节，零扩展到 64 位"),
        ("ldrb / ldrh", "读 1 / 2 字节"),
        ("ldr x0, [x1, #8]", "基址 + 立即数偏移"),
        ("ldr x0, [x1, x2, lsl #3]", "基址 + 变址 × 8（指针数组）"),
        ("ldr x0, [x1], #8", "后变址：读完后 x1 += 8"),
        ("ldr x0, [x1, #8]!", "前变址：先 x1 += 8 再读"),
    ]
    for i, (t, de) in enumerate(left):
        y = 126 + i * 62
        card(d, 36, y, 560, 54, t, de, accent=BLUE, bg=(255, 255, 255), num=str(i + 1))
    d.text((628, 126), "寻址模式一眼看懂", font=F_SEC, fill=INK)
    d.rounded_rectangle([628, 158, 1044, 310], radius=10, fill=CARD, outline=LINE)
    lines = [
        "x1       -> [  8 字节数据  ]",
        "x1+8     -> [  下一项  ]",
        "",
        "[x1]        偏移 = 0",
        "[x1, #8]    偏移 = +8",
        "[x1], #8    用完后自增",
        "[x1, #8]!   先自增再用",
    ]
    for i, ln in enumerate(lines):
        d.text((646, 170 + i * 20), ln, font=F_MONO, fill=INK)
    d.text((628, 330), "成对指令：ldp / stp 一次搬两个寄存器", font=F_SEC, fill=INK)
    d.rounded_rectangle([628, 362, 1044, 510], radius=10, fill=CARD, outline=LINE)
    pairs = [
        "stp x29, x30, [sp, #-16]!   ; 压栈并分配 16 字节",
        "mov x29, sp                 ; 建立帧指针",
        "ldp x29, x30, [sp], #16     ; 恢复并弹栈",
    ]
    for i, ln in enumerate(pairs):
        d.text((646, 380 + i * 36), ln, font=F_MONO, fill=INK)
    band(d, 580, 46, "函数开头那三行 stp / mov / sub 就是栈帧建立；结尾 ldp + ret 是收尾。看多了会条件反射。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 638, 46, "ARM64 不支持直接对内存做算术：add [x1], x0 这种指令不存在。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 696, 46, "遇到 ldr x0, [x0] 这种自引用，通常是在解引用结构体里的第一个指针。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_ar02_loadstore.png"), optimize=True)
    print("saved f_ar02_loadstore.png")


def fig_branch():
    img, d = new_canvas()
    header(d, "分支与调用：b / bl / blr / ret 与条件码", "PC 的改写只有几种形式：直接跳、带链接跳、寄存器跳、返回")
    rows = [
        ("b label", "无条件跳转，不改 LR", BLUE),
        ("bl func", "跳过去并把返回地址写进 X30", BLUE),
        ("blr x8", "跳到寄存器里的地址，同样写 X30", BLUE),
        ("br x8", "跳到寄存器地址，不写 X30（尾调用）", INK),
        ("ret", "跳到 X30（或指定寄存器）", GREEN),
        ("cbz x0, label", "x0 == 0 时跳转（非标志位）", ORANGE),
        ("tbz x0, #3, label", "测试第 3 位是否为 0", ORANGE),
    ]
    for i, (t, de, col) in enumerate(rows):
        y = 122 + i * 64
        card(d, 36, y, 480, 60, t, de, accent=col, bg=(255, 255, 255))
    d.text((548, 126), "条件分支：cmp 之后跟 b.cond", font=F_SEC, fill=INK)
    conds = [
        ("b.eq", "相等 (Z=1)"), ("b.ne", "不等 (Z=0)"),
        ("b.lt", "有符号小于"), ("b.ge", "有符号大于等于"),
        ("b.lo / b.cc", "无符号小于（进位=0）"),
        ("b.hs / b.cs", "无符号大于等于（进位=1）"),
        ("b.gt", "有符号大于"), ("b.le", "有符号小于等于"),
        ("b.mi", "负数 (N=1)"), ("b.vs", "溢出 (V=1)"),
    ]
    for i, (t, de) in enumerate(conds):
        r, c = divmod(i, 2)
        x = 548 + c * 254
        y = 160 + r * 62
        d.rounded_rectangle([x, y, x + 240, y + 52], radius=8, fill=(255, 255, 255), outline=LINE, width=1)
        d.text((x + 10, y + 6), t, font=F_CARD_T, fill=BLUE)
        d.text((x + 10, y + 28), de, font=F_CARD_D, fill=MUTED)
    band(d, 586, 44, "if / else 编译出来通常是：cmp → b.cond → 两个分支块 → 汇合点。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 642, 44, "switch 编译成跳转表时，会看到 adrp / add + ldrb + add + br xN 这一串。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 698, 44, "调用的目标地址靠 adrp + add 拼出来（PC 相对 4KB 页 + 页内偏移）。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_ar03_branch.png"), optimize=True)
    print("saved f_ar03_branch.png")


def fig_stack():
    img, d = new_canvas()
    header(d, "栈帧布局：从 sp 到 x29 的一条链", "栈向低地址增长；每个函数先分配、再保存、后恢复")
    d.text((36, 126), "一个典型函数的栈帧（高地址在上）", font=F_SEC, fill=INK)
    d.rounded_rectangle([36, 156, 620, 470], radius=10, fill=CARD, outline=LINE)
    cells = [
        ("调用者的栈帧", "…", MUTED),
        ("保存的 x29（旧帧指针）", "上一帧的位置", GREEN),
        ("保存的 x30（返回地址）", "ret 跳回这里", GREEN),
        ("局部变量 / 溢出参数", "每个函数自己分配", BLUE),
        ("sp 当前值", "始终 16 字节对齐", ORANGE),
    ]
    for i, (t, de, col) in enumerate(cells):
        y = 170 + i * 56
        d.rounded_rectangle([56, y, 600, y + 46], radius=6, fill=(255, 255, 255), outline=col, width=2)
        d.text((70, y + 4), t, font=F_CARD_T, fill=INK)
        d.text((400, y + 10), de, font=F_CARD_D, fill=MUTED)
    d.text((648, 126), "函数头尾三件套", font=F_SEC, fill=INK)
    code = [
        "; 序言",
        "stp x29, x30, [sp, #-32]!",
        "mov x29, sp",
        "str x19, [sp, #16]",
        "",
        "; 函数体 …",
        "",
        "; 尾声",
        "ldr x19, [sp, #16]",
        "ldp x29, x30, [sp], #32",
        "ret",
    ]
    d.rounded_rectangle([648, 156, 1044, 470], radius=10, fill=(255, 255, 255), outline=LINE)
    for i, ln in enumerate(code):
        d.text((664, 170 + i * 26), ln, font=F_MONO, fill=INK if not ln.startswith(";") else MUTED)
    band(d, 500, 46, "crash 时把 sp、x29、x30 打出来，就能顺着 x29 链把整条调用栈走一遍。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 558, 46, "栈溢出常来自数组越界写局部变量，或者是递归没有收敛。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 616, 46, "x29 链是调试的绳子：栈回溯、frida Stalker、unwind 表都靠它。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_ar04_stack.png"), optimize=True)
    print("saved f_ar04_stack.png")


def fig_syscall():
    img, d = new_canvas()
    header(d, "系统调用：svc #0 是怎么进内核的", "用户态把号放进 X8，把参数放进 X0–X5，然后 svc 陷入 EL1")
    steps = [
        ("1 准备", "X8 = 系统调用号；X0–X5 = 参数", BLUE),
        ("2 陷入", "svc #0 触发同步异常，切到 EL1", BLUE),
        ("3 查表", "内核用 X8 在 sys_call_table 里取函数指针", INK),
        ("4 执行", "copy_from_user 取参数，执行内核实现", INK),
        ("5 返回", "结果放回 X0，eret 回到用户态", GREEN),
        ("6 错误", "返回值 < 0 表示错误（-errno）", ORANGE),
    ]
    for i, (t, de, col) in enumerate(steps):
        r, c = divmod(i, 3)
        x = 36 + c * 336
        y = 136 + r * 190
        card(d, x, y, 312, 140, t, de, accent=col, bg=(255, 255, 255))
        if c < 2:
            arrow(d, x + 312, y + 70, x + 332, y + 70, color=col)
    band(d, 520, 46, "用 strace / 内核日志 / Frida 看 svc 指令，就能知道 App 到底在向内核要什么。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 578, 46, "Android 上 App 走的是 bionic 的 syscall 封装：最终都是 svc #0，或者被 seccomp 拦。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 636, 46, "svc 是唯一从用户态主动进内核的正规入口；信号和页错误是被动的。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_ar05_syscall.png"), optimize=True)
    print("saved f_ar05_syscall.png")


def fig_neon():
    img, d = new_canvas()
    header(d, "NEON / 浮点：128 位向量寄存器怎么用", "V0–V31 每个 128 位，可以按 B / H / S / D / Q 五种宽度来用")
    d.rounded_rectangle([36, 126, 1044, 250], radius=12, fill=CARD, outline=LINE)
    d.text((52, 136), "同一个 V0 的五种看法", font=F_SEC, fill=INK)
    views = [("Q0", "128 位，1 个整体"), ("D0", "64 位双精度 / 2×32"), ("S0", "32 位单精度 / 4×32"),
             ("H0", "16 位 / 8×16"), ("B0", "8 位 / 16×8")]
    for i, (t, de) in enumerate(views):
        x = 52 + i * 196
        d.rounded_rectangle([x, 170, x + 180, 232], radius=8, fill=(255, 255, 255), outline=BLUE, width=2)
        d.text((x + 10, 176), t, font=F_CARD_T, fill=INK)
        d.text((x + 10, 200), de, font=F_CARD_D, fill=MUTED)
    left = [
        ("fadd s0, s1, s2", "单精度加法"),
        ("fadd d0, d1, d2", "双精度加法"),
        ("add v0.4s, v1.4s, v2.4s", "4 条 32 位并行加法"),
        ("ldr q0, [x0]", "一次读 16 字节进向量寄存器"),
        ("fcmp s0, s1", "浮点比较，结果进 NZCV"),
        ("fmov w0, s0", "浮点寄存器搬到通用寄存器"),
    ]
    for i, (t, de) in enumerate(left):
        y = 270 + i * 66
        card(d, 36, y, 560, 56, t, de, accent=GREEN, bg=(255, 255, 255))
    d.text((628, 270), "怎么认出来", font=F_SEC, fill=INK)
    d.rounded_rectangle([628, 302, 1044, 530], radius=10, fill=CARD, outline=LINE)
    tips = [
        "看到 s / d / q / v 前缀就是浮点或向量",
        "v0.4s 这种写法：寄存器.通道数+宽度",
        "movi / dup 用于初始化常量向量",
        "NEON 常出现在图像、哈希、加密、CRC",
        "浮点比较后接 b.cond 就是 if (a < b)",
    ]
    for i, t in enumerate(tips):
        d.text((646, 316 + i * 40), "· " + t, font=F_CARD_D, fill=INK)
    band(d, 548, 46, "不熟悉向量指令时，先按标量方式读：它只是在一次做 4 份同样的运算。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 606, 46, "加密 / 校验算法里的常量表，经常以 ldr qN 的形式整块搬进向量寄存器。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 664, 46, "浮点参数走 s0–s7 / d0–d7，和整数参数 X0–X7 是两套寄存器。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_ar06_neon.png"), optimize=True)
    print("saved f_ar06_neon.png")


if __name__ == "__main__":
    fig_regs()
    fig_loadstore()
    fig_branch()
    fig_stack()
    fig_syscall()
    fig_neon()
