# -*- coding: utf-8 -*-
"""第十二批动图：寻址模式、栈回溯、NEON 形状、Soong 流水线。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_ar_loadstore": {
        "title": "一条 ldr 的地址是怎么算出来的",
        "sub": "基址 → 变址 → 移位/扩展 → 加偏移 → 访存",
        "delay": 880,
        "note": "反汇编里 [x1, w2, uxtw #2] 这种写法，就是「数组下标 × 4」的地址计算。",
        "cards": [
            ("取基址", "x1 是数组起始地址"),
            ("取变址", "w2 是循环变量 i"),
            ("移位", "lsl #2 等于下标乘 4"),
            ("加偏移", "得到元素地址 base + i*4"),
            ("访存", "ldr w0, [..] 读出元素"),
        ],
        "labels": [
            "第一条操作数 x1 是基址：数组在内存里的起始地址",
            "第二个操作数 w2 是变址：通常是循环变量 i",
            "变址按元素大小移位：int 数组左移 2 位，等于乘 4",
            "基址加上变址就是元素地址，这就是「寻址模式」的全部含义",
            "ldr 从算出的地址读 4 字节到 w0；str 则是把寄存器写进去",
        ],
    },
    "a_ar_unwind": {
        "title": "栈回溯：顺着 x29 链一路走回 main",
        "sub": "读 [x29] → 读 [x29+8] → 换帧 → 直到 0",
        "delay": 880,
        "note": "开了 -fomit-frame-pointer 的库没有 x29 链，这时要靠 .eh_frame unwind 表。",
        "cards": [
            ("当前帧", "x29 指向本帧栈底"),
            ("读上一帧", "[x29] 存着上一帧的 x29"),
            ("读返回地址", "[x29+8] 是返回地址"),
            ("换帧", "frame = [x29] 继续走"),
            ("到顶", "frame 为 0 即 main"),
        ],
        "labels": [
            "崩溃现场给出 x29（帧指针）与 x30（返回地址），从当前帧开始",
            "[x29] 里存的是上一帧的 x29，这就是链表的 next 指针",
            "[x29+8] 里存的是本函数的返回地址，也就是调用者的下一条指令",
            "把 frame 换成读出来的上一帧，继续读下一层的 x29 与返回地址",
            "直到读出的 x29 为 0，说明已经回到调用链最顶层",
        ],
    },
    "a_ar_neon": {
        "title": "NEON 识别：从数据形状猜出算法",
        "sub": "看寄存器宽度 → 看指令后缀 → 看访存步长 → 猜算法",
        "delay": 880,
        "note": "一条 vadd.i8 同时算 16 组加法：看到宽寄存器 + 小元素宽度，先想「批量处理」。",
        "cards": [
            ("看寄存器", "v0–v31 是 128 位向量寄存器"),
            ("看元素宽度", ".i8 / .i16 / .i32 决定通道数"),
            ("看指令", "vadd / vmul / veor 是批量运算"),
            ("看访存步长", "vld1 一次搬 16 字节"),
            ("猜算法", "批量查表、哈希、加密轮函数"),
        ],
        "labels": [
            "先看是不是 v0–v31：128 位向量寄存器，一次能装很多个数据",
            "看指令后缀的元素宽度：.i8 是 16 通道，.i16 是 8 通道，.i32 是 4 通道",
            "vadd / vmul / veor / vshl 这些是按通道并行计算的批量运算",
            "vld1 / vst1 一次搬 16 字节，说明处理的是整块数据而不是单个变量",
            "宽寄存器 + 小元素宽度 + 批量访存，通常就是哈希、加密轮函数或图像滤镜",
        ],
    },
    "a_r_soong": {
        "title": "Soong：Android.bp 是怎么变成构建命令的",
        "sub": "解析 bp → 生成模块 → 依赖排序 → 调编译 → 装进镜像",
        "delay": 880,
        "note": "Android.bp 是声明式的：你只写「要什么」，怎么编译由 Soong 决定。",
        "cards": [
            ("解析 Android.bp", "声明式描述，不是脚本"),
            ("生成模块", "每种模块类型对应一个工厂"),
            ("依赖排序", "按 deps 排成有向无环图"),
            ("调用编译器", "拼出 clang / javac 命令"),
            ("装进镜像", "按 install 规则放进分区"),
        ],
        "labels": [
            "Soong 启动时扫描所有 Android.bp，把声明解析成内存里的模块对象",
            "每个模块类型（cc_library、android_app）对应一个工厂函数生成构建动作",
            "按 deps 关系排出依赖顺序，被依赖的先编译",
            "把源文件、头文件路径、宏定义拼成真实的 clang / javac 命令行",
            "编译产物按 install 规则装进 system / vendor 等分区，最后打进镜像",
        ],
    },
}


def main():
    for key, spec in NEW_ANIMS.items():
        G.build(key, spec)
    idx_path = os.path.join(G.ANIM_DIR, "index.json")
    data = json.load(open(idx_path, encoding="utf-8"))
    for key, spec in NEW_ANIMS.items():
        data[key] = {
            "key": key,
            "n": len(spec["labels"]),
            "labels": spec["labels"],
            "title": spec["title"],
            "sub": spec["sub"],
            "delay": spec["delay"],
        }
    json.dump(data, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("index.json updated, total", len(data))


if __name__ == "__main__":
    main()
