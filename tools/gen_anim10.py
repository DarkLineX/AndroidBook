# -*- coding: utf-8 -*-
"""第十批动图：条件码、汇编还原、动静验证、A/B 槽位、SLUB 空闲链表、系统 APK 替换。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_ar_nzcv": {
        "title": "CMP 之后：四个标志位怎么决定走哪条路",
        "sub": "CMP 只做一次减法 → 更新 NZCV → 后面的 B.cond / CSEL 才用得上",
        "delay": 880,
        "note": "读汇编先找 CMP/TST，再看紧跟其后的跳转，条件链就清楚了。",
        "cards": [
            ("CMP X0, X1", "等价于 SUBS XZR, X0, X1"),
            ("更新 NZCV", "负、零、进位、溢出四个标志"),
            ("B.cond 跳转", "EQ/NE/LT/GT 各看不同的位"),
            ("CSEL 选择", "无分支：条件成立取一个寄存器"),
            ("还原语义", "对照源码，判断是 if 还是循环"),
        ],
        "labels": [
            "CMP X0, X1 做一次减法，结果丢弃，只更新标志位",
            "减法结果决定 N（负）、Z（零）、C（进位）、V（溢出）",
            "B.EQ / B.NE / B.LT 等条件跳转根据标志位决定是否跳",
            "CSEL 不做跳转，按条件从两个寄存器里挑一个写入目标",
            "把条件链对回源码，判断这一段是 if 分支还是循环条件",
        ],
    },
    "a_ar_recover": {
        "title": "从汇编还原一个函数：四步拼回原意",
        "sub": "找入口与参数 → 认栈帧 → 顺数据流 → 命名变量",
        "delay": 880,
        "note": "目标不是逐条翻译，而是能说出“这个函数在干什么”。",
        "cards": [
            ("找入口", "X0–X7 是参数，X0 是返回值"),
            ("认栈帧", "SUB SP / STP X29,X30 开栈并保存"),
            ("顺数据流", "跟踪寄存器被谁写、被谁读"),
            ("认模式", "循环、分支、结构体偏移"),
            ("命名与复述", "给变量起名，用一句话概括函数"),
        ],
        "labels": [
            "函数入口先看 X0–X7 谁被用到，那就是入参；返回值一般在 X0",
            "开头常见 SUB SP, SP, #N 与 STP X29, X30 保存帧指针和返回地址",
            "顺着每条指令看寄存器被谁写入、又传给谁，画出数据流",
            "识别循环（回跳）、分支（条件跳转）与结构体访问（基址 + 固定偏移）",
            "给关键变量起名，用一句话概括函数职责，再和调用点对照验证",
        ],
    },
    "a_ar_verify": {
        "title": "静态结论要用动态验证：一轮完整闭环",
        "sub": "静态读出假设 → 下断点 → 看实际值 → 修正结论",
        "delay": 880,
        "note": "静态告诉你“可能是什么”，动态告诉你“运行时到底是什么”。",
        "cards": [
            ("静态读代码", "反汇编 + 交叉引用，提出假设"),
            ("下断点", "frida / gdb 在关键函数或地址"),
            ("看实际值", "寄存器、内存、调用栈"),
            ("修正假设", "参数类型错、路径没走到"),
            ("记录下来", "结论 + 证据 + 复现步骤"),
        ],
        "labels": [
            "先静态读反汇编与交叉引用，写下“这个函数接收什么、返回什么”的假设",
            "在关键函数入口或某条指令上下断点，准备观察运行时状态",
            "触发调用后读取寄存器、内存与调用栈，和假设逐项对比",
            "不一致就回头修正：参数类型判断错，或者这条路径根本没走到",
            "把结论、证据（寄存器/内存快照）与复现步骤一起记录下来",
        ],
    },
    "a_r_ab_slot": {
        "title": "A/B 槽位：升级时另一套系统在后台写",
        "sub": "当前槽在跑 → 另一槽写入新系统 → 改元数据 → 重启切换",
        "delay": 880,
        "note": "A/B 的核心不是“双系统”，而是“启动时按元数据选槽”。",
        "cards": [
            ("当前槽 A", "系统正常运行在 slot a"),
            ("后台写 B", "OTA 把新镜像写进 slot b"),
            ("标记成功", "bootloader 记录 b 可启动"),
            ("重启切换", "按元数据从 b 启动"),
            ("失败回滚", "启动失败自动回到 a"),
        ],
        "labels": [
            "设备当前从 slot a 启动，system、boot、vbmeta 都在 a 上",
            "升级包在后台把新镜像写进 slot b，不影响正在运行的系统",
            "写入完成后更新元数据，把 slot b 标记为下次启动目标",
            "重启后 bootloader 读元数据，从 slot b 启动新系统",
            "若新系统连续启动失败，bootloader 自动回退到 slot a",
        ],
    },
    "a_kr_slub": {
        "title": "SLUB 空闲链表：堆利用为什么要“先占位再释放”",
        "sub": "分配 → 释放进 freelist → 再分配拿到同一块 → 写坏指针",
        "delay": 880,
        "note": "同尺寸对象的分配与释放顺序，决定了你能不能拿到同一块内存。",
        "cards": [
            ("分配对象", "kmalloc 从对应 cache 取一块"),
            ("释放", "对象挂回 freelist 头部"),
            ("再分配", "同尺寸请求拿到同一块"),
            ("制造重叠", "UAF / 越界写覆盖邻近对象"),
            ("控制数据", "改函数指针或长度字段"),
        ],
        "labels": [
            "kmalloc 按请求大小选一个 slab cache，从空闲链表取一块内存",
            "kfree 把对象挂回该 cache 的 freelist，通常插在头部",
            "紧接着同尺寸的分配会拿到刚释放的那一块，这是 UAF 的基础",
            "若还有指针指向已释放对象，或写越过边界，就能覆盖邻近对象",
            "覆盖目标对象的函数指针或长度字段，把一次写变成任意读写",
        ],
    },
    "a_r_apk_replace": {
        "title": "替换一个系统 APK：从编译到能开机",
        "sub": "改源码或换 APK → 签名 → 进镜像 → 刷入 → 验证",
        "delay": 880,
        "note": "改完 APK 一定要重签；平台签名不对，开机就起不来。",
        "cards": [
            ("准备产物", "源码编译或用预编译 APK"),
            ("签名", "用平台或测试密钥重签"),
            ("放进镜像", "PRODUCT_PACKAGES / 预编译声明"),
            ("刷入", "fastboot flash system 或 super"),
            ("验证", "开机后看包名与版本、查日志"),
        ],
        "labels": [
            "从源码编译出 APK，或准备好要替换的预编译 APK",
            "用对应密钥重新签名，签名不匹配会被 PackageManager 拒绝",
            "在 Android.bp 或 PRODUCT_PACKAGES 里声明，让产物进镜像",
            "刷入对应分区；动态分区设备需要重打 super 或只刷逻辑分区",
            "开机后确认包名、版本与行为符合预期，并检查 logcat 有无签名错误",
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
