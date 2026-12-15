# -*- coding: utf-8 -*-
"""第五批新增动图：Unicorn / unidbg 章节。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_unicorn_loop": {
        "title": "Unicorn 的执行循环：一条指令怎么被跑起来",
        "sub": "取指 → 译码 → 执行 → 更新寄存器与内存 → 回调检查",
        "delay": 860,
        "note": "Unicorn 是纯 CPU 模拟器，它只认识指令与内存，不认识「系统调用」是什么。",
        "cards": [
            ("取指", "从 PC 指向的地址读出指令字节"),
            ("译码", "按目标架构把字节翻成中间表示"),
            ("执行", "更新寄存器、标志位与内存"),
            ("回调检查", "命中 CODE / MEM Hook 就先回调"),
            ("下一条", "PC 推进，回到取指继续"),
        ],
        "labels": [
            "从 PC 指向的地址读出当前指令字节",
            "按目标架构把字节翻译成中间表示",
            "执行这条指令：更新寄存器、标志位与内存",
            "如果地址命中 CODE 或 MEM Hook，先回调再继续",
            "PC 推进到下一条指令，回到取指重新开始",
        ],
    },
    "a_unidbg_call": {
        "title": "unidbg 调一次 so 函数：六步走完",
        "sub": "加载 ELF → 映射内存 → 重定位 → 设栈与参数 → emu_start → 读返回值",
        "delay": 860,
        "note": "每一步都有对应的数据结构；卡住时按这六步逐段核对，比盲改代码快得多。",
        "cards": [
            ("加载 ELF", "解析头与 program header"),
            ("映射内存", "按段 mem_map，写初值"),
            ("重定位", "解析导入符号，回填 GOT"),
            ("设栈与参数", "SP、x0–x7、LR 哨兵"),
            ("emu_start", "逐条执行，Hook 拦截系统行为"),
            ("读返回值", "PC 到哨兵即结束，读 x0"),
        ],
        "labels": [
            "解析 ELF 头与 program header，拿到每个段的地址、长度、权限",
            "按段调用 mem_map 映射内存，.data 写初值，.bss 清零",
            "解析导入符号并回填 GOT 与重定位表",
            "设置 SP、x0–x7 参数，把 LR 指向哨兵地址",
            "emu_start 开始执行，Hook 拦截 syscall 与外部调用",
            "PC 到达哨兵地址即结束，读 x0 拿到返回值",
        ],
    },
    "a_unidbg_env": {
        "title": "补环境：unidbg 里缺什么就补什么",
        "sub": "JNI 表、syscall、dlopen、属性与 /proc，都是模拟器自己补出来的",
        "delay": 860,
        "note": "遇到「Unsupported syscall」或空指针，先看是哪个调用没接住，再补对应 handler。",
        "cards": [
            ("JNI 调用", "RegisterNatives 与 FindClass"),
            ("syscall", "openat、read、write、stat"),
            ("dlopen / dlsym", "加载依赖 so，查导出符号"),
            ("属性与 /proc", "系统属性、maps、cpuinfo"),
            ("异常与线程", "signal、pthread、errno"),
        ],
        "labels": [
            "JNI 调用：RegisterNatives、FindClass、GetMethodID 由 DalvikVM 模拟",
            "系统调用：openat、read、write、stat 被拦截后转发到本地文件",
            "dlopen 与 dlsym：加载依赖 so 并返回导出符号地址",
            "属性与 /proc：补上系统属性、maps、cpuinfo 等虚拟内容",
            "异常与线程：signal、pthread 与 errno 按需补齐，避免跑飞",
        ],
    },
    "a_unidbg_debug": {
        "title": "unidbg 排错：PC 跑飞了先看哪里",
        "sub": "PC 非法 → 查符号解析；空指针 → 查 JNIEnv；死循环 → 查回调",
        "delay": 860,
        "note": "排错的顺序是「先定位停在哪，再判断为什么停」，不要一上来就改环境。",
        "cards": [
            ("打印 PC", "看停在哪个模块、哪条指令"),
            ("查符号", "导入符号没解析就跳 0"),
            ("查栈与参数", "SP 越界或参数错位"),
            ("查 JNIEnv", "空指针多半是没给 env"),
            ("查回调", "Hook 没返回或死循环"),
        ],
        "labels": [
            "先打印 PC 与寄存器，确认停在哪个模块、哪条指令",
            "PC 跳到 0 或非法地址：多半是导入符号没解析、GOT 没回填",
            "SP 越界或参数错位：检查栈分配与 x0–x7 的赋值顺序",
            "空指针崩溃：确认 JNIEnv、JavaVM 与对象句柄都传进去了",
            "卡死或死循环：检查 Hook 回调是否返回、是否漏了 PC 推进",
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
