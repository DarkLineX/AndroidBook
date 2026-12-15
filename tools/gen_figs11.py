# -*- coding: utf-8 -*-
"""第十一批原理图：读汇编、工具链闭环、VMP 还原、定制 ROM、Hook 四层、三层排障。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_figs_kr import (new_canvas, header, card, arrow, band, wrap,
                         INK, MUTED, BLUE, BLUE_BG, ORANGE, ORANGE_BG, LINE, CARD,
                         GREEN, GREEN_BG, RED, RED_BG, OUT)


def fig_readasm():
    img, d = new_canvas()
    header(d, "读一个陌生函数：五步骨架法",
           "先找边界、再找调用、最后才逐条核对")
    rows = [
        ("找边界", "stp x29,x30 开头，ret 结尾——函数范围立刻确定", BLUE),
        ("找调用", "BL 后面的符号暴露意图：malloc/free 管内存，memcmp 做比较", INK),
        ("找循环", "往回跳的 B.cond 是循环，计数器加一是 for", ORANGE),
        ("找分支", "往前跳跳过一小段的是 if，一串 B 是 switch 跳转表", GREEN),
        ("核对细节", "回到寄存器与寻址模式，逐条验证前面的猜测", MUTED),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 128 + i * 96
        card(d, 90, y, 900, 78, t, desc, accent=col,
             bg=(255, 255, 255) if i % 2 == 0 else CARD, num="①②③④⑤"[i])
        if i < 4:
            arrow(d, 540, y + 78, 540, y + 94, color=col)
    band(d, 620, 44, "别从第一行开始逐条啃：骨架比细节重要得多。", RED_BG, (240, 190, 185), (140, 40, 30))
    band(d, 676, 44, "猜出意图再验证，比从细节往上拼快十倍。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_ar13_readasm.png"), optimize=True)
    print("saved f_ar13_readasm.png")


def fig_toolchain():
    img, d = new_canvas()
    header(d, "静态与动态的闭环：互相指路",
           "静态看结构，动态看数值，回到静态理解算法")
    card(d, 36, 130, 450, 170, "静态：objdump / readelf / Ghidra",
         "告诉你代码长什么样、调用了谁、常量是多少；遇到运行时计算的地址就卡住。",
         accent=BLUE, bg=(255, 255, 255), num="①")
    card(d, 564, 130, 450, 170, "动态：Frida / strace / 调试器",
         "告诉你函数真的被调用了吗、参数和返回值是什么；但看不清全局结构。",
         accent=ORANGE, bg=(255, 255, 255), num="②")
    arrow(d, 486, 215, 560, 215, color=MUTED)
    arrow(d, 560, 260, 486, 260, color=MUTED)
    card(d, 36, 330, 996, 92, "闭环流程",
         "静态找可疑函数 → 动态下断点确认调用 → 打印参数与返回值 → 回到静态理解算法 → 再验证一次。",
         accent=GREEN, bg=GREEN_BG)
    band(d, 450, 44, "Frida 的 args[0..7] 已按调用约定取好，不用自己去读 X0–X7。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 506, 44, "动态会改变时序：反调试可能因此触发，日志要加条件过滤。", ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_ar14_toolchain.png"), optimize=True)
    print("saved f_ar14_toolchain.png")


def fig_vmp():
    img, d = new_canvas()
    header(d, "VMP 还原：从“看不懂”到“看得懂”的四步",
           "别指望一步到位，先把字节码和处理器拆开")
    steps = [
        ("定位解释器", "找到 VM 入口：通常是一个大循环 + 一张分发跳转表", BLUE),
        ("提取字节码", "把加密的字节码从数据段里抠出来，确认解密方式", INK),
        ("识别 handler", "每个 opcode 对应一段 handler，逐个标注语义", ORANGE),
        ("重建语义", "按执行顺序串起来，还原成等价的伪代码或 IR", GREEN),
    ]
    for i, (t, desc, col) in enumerate(steps):
        x = 36 + i * 252
        card(d, x, 140, 232, 150, t, desc, accent=col, bg=(255, 255, 255), num="①②③④"[i])
        if i < 3:
            arrow(d, x + 232, 215, x + 250, 215, color=col)
    card(d, 36, 320, 996, 92, "核心判断",
         "VMP 不是不可还原，而是成本高：先确认哪些函数真的被虚拟化，别把普通混淆当成 VMP。",
         accent=INK, bg=CARD)
    band(d, 440, 44, "一个函数只有一个大循环 + 间接跳转，基本就是解释器。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 496, 44, "handler 识别可以从“它读了哪个寄存器、写了哪个寄存器”入手。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 552, 44, "还原结果要能回到原程序上验证：输入相同，输出必须相同。", ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_d05_vmp.png"), optimize=True)
    print("saved f_d05_vmp.png")


def fig_customrom():
    img, d = new_canvas()
    header(d, "定制 ROM 的四类改动，各归各位",
           "改配方而不是改成品：让改动留在源码树里可复现")
    cols = [
        ("加文件", "PRODUCT_PACKAGES 里加模块，编译后自动进系统镜像", BLUE),
        ("改默认值", "overlay 或 PRODUCT_PROPERTY_OVERRIDES 改配置", GREEN),
        ("加权限", "sepolicy 与 privapp-permissions 白名单", ORANGE),
        ("改行为", "改源码或打补丁，重新编译", INK),
    ]
    for i, (t, desc, col) in enumerate(cols):
        x = 36 + i * 252
        card(d, x, 140, 232, 150, t, desc, accent=col, bg=(255, 255, 255), num="①②③④"[i])
    card(d, 36, 320, 996, 92, "最容易忽略的两件事",
         "签名：系统应用常用平台签名，换成自己的签名会导致权限被拒。权限白名单：特权应用必须在 etc/permissions 里声明允许的权限。",
         accent=ORANGE, bg=CARD)
    band(d, 440, 44, "直接解包 system.img 塞 APK 是改成品，快但不可重复。", RED_BG, (240, 190, 185), (140, 40, 30))
    band(d, 496, 44, "改动要能一键复现：补丁与配置都留在源码树里。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_r12_customrom.png"), optimize=True)
    print("saved f_r12_customrom.png")


def fig_hook4():
    img, d = new_canvas()
    header(d, "Hook 的四层入口：从 Java 到系统调用",
           "越往下越底层，也越容易被检测到")
    rows = [
        ("Java 层", "Frida Java.use / Xposed 替换 ArtMethod 入口", BLUE),
        ("Native 导出", "Interceptor.attach 挂 so 的导出函数", GREEN),
        ("Native 内部", "偏移 + inline hook，导出符号被藏起来时用", ORANGE),
        ("系统调用", "seccomp / ptrace / Stalker 观察底层行为", INK),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 132 + i * 104
        card(d, 90, y, 900, 84, t, desc, accent=col,
             bg=(255, 255, 255) if i % 2 == 0 else CARD, num="①②③④"[i])
        if i < 3:
            arrow(d, 540, y + 84, 540, y + 102, color=col)
    band(d, 560, 44, "Hook 前想清三件事：时机、位置、副作用。", BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 616, 44, "高频函数（strcmp 等）上打日志会拖慢应用，甚至 ANR。", RED_BG, (240, 190, 185), (140, 40, 30))
    img.save(os.path.join(OUT, "f_t05_hook4.png"), optimize=True)
    print("saved f_t05_hook4.png")


def fig_triage3():
    img, d = new_canvas()
    header(d, "排障三层：把问题锁在某一层",
           "系统层 → 应用层 → 代码层，每层只问一个是非题")
    rows = [
        ("系统层", "adb devices / getprop：设备通不通、系统版本对不对", BLUE),
        ("应用层", "pidof / logcat：进程起没起、日志报什么", GREEN),
        ("代码层", "模块加载了吗 / 函数被调用了吗 / 返回值对不对", ORANGE),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 150 + i * 124
        card(d, 120, y, 840, 96, t, desc, accent=col,
             bg=(255, 255, 255) if i % 2 == 0 else CARD, num="①②③"[i])
        if i < 2:
            arrow(d, 540, y + 96, 540, y + 122, color=col)
    band(d, 530, 44, "一上来就钻代码层，结果发现是设备没连上——这就是没分层。", RED_BG, (240, 190, 185), (140, 40, 30))
    band(d, 586, 44, "每层确认了再往下走，不跳层。", GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_a06_triage3.png"), optimize=True)
    print("saved f_a06_triage3.png")


if __name__ == "__main__":
    fig_readasm(); fig_toolchain(); fig_vmp(); fig_customrom(); fig_hook4(); fig_triage3()
