# -*- coding: utf-8 -*-
"""第十批原理图：符号与地址、内核读写、堆对象、Soong 构建、ARM64 条件码、混淆还原。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_figs_kr import (new_canvas, header, card, arrow, band, wrap,
                         INK, MUTED, BLUE, BLUE_BG, ORANGE, ORANGE_BG, LINE, CARD,
                         GREEN, GREEN_BG, RED, RED_BG, F_TITLE, F_SUB, F_SEC,
                         F_CARD_T, F_CARD_D, F_NOTE, OUT)


def fig_symaddr():
    img, d = new_canvas()
    header(d, "一个内核地址怎么对上符号：三步换算",
           "静态偏移 + 运行时基址 + 泄露指针，三者缺一个地址就不可信")
    rows = [
        ("静态符号表", "vmlinux 的 System.map 里，每个符号是一个固定偏移", BLUE),
        ("运行时基址", "KASLR 让内核整体平移，偏移 = 实际地址 - 基址", INK),
        ("泄露一个指针", "任意一个内核指针，减去它的静态偏移就得到基址", ORANGE),
        ("反推全部", "基址 + 任意符号偏移 = 该符号的运行地址", GREEN),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 132 + i * 104
        card(d, 90, y, 900, 84, t, desc, accent=col,
             bg=(255, 255, 255) if i % 2 == 0 else CARD, num="①②③④"[i])
        if i < 3:
            arrow(d, 540, y + 84, 540, y + 102, color=col)
    band(d, 560, 44, "常见错误：把 System.map 的地址直接写进代码——KASLR 一开就全错。",
         RED_BG, (240, 190, 185), (140, 40, 30))
    band(d, 616, 44, "验证手段：读 /proc/kallsyms 与你的推算对比（受限设备里数值可能被打码）。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 672, 44, "偏移要用带符号的 vmlinux 算，别用被 strip 过的 Image。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_kr10_symaddr.png"), optimize=True)
    print("saved f_kr10_symaddr.png")


def fig_kernrw():
    img, d = new_canvas()
    header(d, "内核读写：三条路径，各有各的限制",
           "任意地址读写是漏洞利用的终点能力，不是起点")
    cols = [
        ("用户态拷入拷出", "copy_from_user / copy_to_user，受 access_ok 约束", BLUE),
        ("内核映射", "vmalloc / kmap，把物理页映射进内核虚拟地址", GREEN),
        ("直接改页表", "改 PTE 权限位，让只读页变可写——最危险也最有用", ORANGE),
    ]
    for i, (t, desc, col) in enumerate(cols):
        x = 36 + i * 340
        card(d, x, 140, 316, 150, t, desc, accent=col, bg=(255, 255, 255), num="①②③"[i])
    card(d, 36, 322, 996, 90, "共同前提：先有一个“能写”的对象",
         "漏洞给的不是任意写，而是对某个结构体字段的一次可控写；把它变成任意写，才是第二步。",
         accent=INK, bg=CARD)
    band(d, 444, 44, "读路径常见对象：msg_msg、seq_file、pipe_buffer。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 500, 44, "写路径常见对象：pipe_buffer.flags、cred、modprobe_path。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 556, 44, "先问“能不能稳定复现”，再问“能不能稳定不崩”。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_kr11_kernrw.png"), optimize=True)
    print("saved f_kr11_kernrw.png")


def fig_heap():
    img, d = new_canvas()
    header(d, "堆利用的两个常客：msg_msg 读、pipe_buffer 写",
           "结构体的字段布局决定了你能读到什么、能改到什么")
    card(d, 36, 130, 480, 240, "msg_msg：读的那一侧",
         "前 48 字节是链表与类型字段；m_ts 决定长度。越界读时，把长度改大就能把后面的对象读出来。",
         accent=BLUE, bg=(255, 255, 255))
    card(d, 564, 130, 480, 240, "pipe_buffer：写的那一侧",
         "page / offset / len / ops 四个字段；把 ops 换成可控地址，就能在一次 release 时调到你的目标。",
         accent=ORANGE, bg=(255, 255, 255))
    arrow(d, 520, 250, 560, 250, color=MUTED)
    band(d, 400, 44, "先做“哪个字段能改、改了会怎样”的推演，再动手写代码。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 456, 44, "内核堆有随机化与加固，别把某一次成功的偏移写死。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 512, 44, "复现前先记录：内核版本、配置、SLUB 状态、可用对象。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_kr12_heap.png"), optimize=True)
    print("saved f_kr12_heap.png")


def fig_soong():
    img, d = new_canvas()
    header(d, "Soong：一个 Android.bp 从声明到产物",
           "模块类型决定产物形态，属性决定装到哪里、依赖谁")
    steps = [
        ("Android.bp", "cc_binary / cc_library / android_app 等模块声明", BLUE),
        ("soong 解析", "解析 bp，合并 default、展开依赖图", INK),
        ("生成 ninja", "把每个模块变成若干条编译与链接规则", INK),
        ("ninja 执行", "并行编译，产物进 out/ 目录", GREEN),
        ("安装与镜像", "PRODUCT_PACKAGES 决定进 system 还是 vendor", ORANGE),
    ]
    for i, (t, desc, col) in enumerate(steps):
        y = 130 + i * 90
        card(d, 36, y, 600, 74, t, desc, accent=col,
             bg=(255, 255, 255) if i % 2 == 0 else CARD, num=str(i + 1))
        if i < 4:
            arrow(d, 336, y + 74, 336, y + 88, color=col)
    right = [
        ("vendor: true", "产物进 /vendor 分区", BLUE),
        ("relative_install_path", "装到子目录，方便分类", INK),
        ("srcs 与 deps", "漏写 deps 会在链接期才报错", ORANGE),
        ("prebuilts", "预编译 APK 用 android_app_import", GREEN),
    ]
    for i, (t, desc, col) in enumerate(right):
        y = 130 + i * 104
        card(d, 668, y, 376, 86, t, desc, accent=col, bg=CARD)
    band(d, 600, 44, "改完 bp 先跑单模块编译，不要一上来就整包。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 656, 44, "报错先看 ninja 的最后一条命令，它才是真正失败的那一步。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_r10_soong.png"), optimize=True)
    print("saved f_r10_soong.png")


def fig_alu():
    img, d = new_canvas()
    header(d, "ARM64 条件码：一次比较，四根标志位",
           "CMP 只做减法，真正的判断靠随后的 B.cond 或 CSEL")
    flags = [
        ("N", "负", "结果为负时置 1", BLUE),
        ("Z", "零", "结果为零时置 1", GREEN),
        ("C", "进位", "无符号借位/进位", ORANGE),
        ("V", "溢出", "有符号运算溢出", RED),
    ]
    for i, (t, name, desc, col) in enumerate(flags):
        x = 36 + i * 254
        card(d, x, 130, 240, 110, t + " · " + name, desc, accent=col, bg=(255, 255, 255))
    card(d, 36, 262, 996, 80, "CMP X0, X1  ==  SUBS XZR, X0, X1",
         "比较不保存结果，只更新 NZCV 四个标志位；后面跟 B.EQ / B.NE / CSEL 才真正用上它。",
         accent=INK, bg=CARD)
    band(d, 370, 44, "有符号比大小看 N、V；无符号看 C、Z。混用是最常见的读错原因。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 426, 44, "CSEL 是无分支选择：条件成立取一个寄存器，否则取另一个。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 482, 44, "读汇编时先找 CMP/TST，再看紧随其后的跳转，条件链就清楚了。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    img.save(os.path.join(OUT, "f_ar07_alu.png"), optimize=True)
    print("saved f_ar07_alu.png")


def fig_obf():
    img, d = new_canvas()
    header(d, "反混淆的顺序：先把“噪声”减掉，再谈“还原”",
           "顺序错了会越改越乱——化简是不可逆的，必须从最确定的一步开始")
    rows = [
        ("常量折叠", "把能在编译期算出来的表达式直接算掉", BLUE),
        ("死代码消除", "删掉不可达的基本块与无用的赋值", INK),
        ("不透明谓词", "用已知恒真/恒假的条件切掉分支", ORANGE),
        ("控制流平坦化", "识别 dispatcher，重建原始基本块图", INK),
        ("指令替换", "把等价序列还原成一条直观指令", GREEN),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 130 + i * 88
        card(d, 36, y, 620, 72, t, desc, accent=col,
             bg=(255, 255, 255) if i % 2 == 0 else CARD, num=str(i + 1))
        if i < 4:
            arrow(d, 346, y + 72, 346, y + 86, color=col)
    right = [
        ("为什么先折叠", "折叠后死代码才认得出来", BLUE),
        ("为什么先平坦化", "不重建 CFG，指令替换看不出模式", ORANGE),
        ("最后才做语义", "前四步都是结构活，语义最后补", GREEN),
    ]
    for i, (t, desc, col) in enumerate(right):
        y = 130 + i * 110
        card(d, 688, y, 356, 90, t, desc, accent=col, bg=CARD)
    band(d, 580, 44, "每做一步都保存中间产物，出错能回退到上一步。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 636, 44, "判断有没有做完：输出能重新编译通过，且行为与样本一致。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_p02_obf.png"), optimize=True)
    print("saved f_p02_obf.png")


def main():
    fig_symaddr()
    fig_kernrw()
    fig_heap()
    fig_soong()
    fig_alu()
    fig_obf()


if __name__ == "__main__":
    main()
