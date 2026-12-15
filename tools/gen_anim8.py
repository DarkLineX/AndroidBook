# -*- coding: utf-8 -*-
"""第八批动图：ARM64 汇编（AR）。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_ar_call": {
        "title": "ARM64 函数调用：寄存器怎么接力",
        "sub": "参数进 X0–X7 → bl 写 X30 → 被调方保存寄存器 → 结果回 X0 → ret 跳回 X30",
        "delay": 860,
        "note": "记住三件事：参数在 X0–X7，返回值在 X0，返回地址在 X30。",
        "cards": [
            ("放参数", "X0–X7 依次放前 8 个参数"),
            ("bl 跳转", "把下一条指令地址写进 X30"),
            ("保存现场", "被调方保存 X29、X30、X19–X28"),
            ("执行函数体", "结果算出来放进 X0"),
            ("ret 返回", "按 X30 跳回调用点"),
        ],
        "labels": [
            "调用方把参数放进 X0–X7，浮点参数放进 V0–V7",
            "执行 bl：把返回地址写进 X30，跳到被调函数",
            "被调方在序言里保存 X29、X30 和要用的 X19–X28",
            "函数体执行，计算结果放进 X0",
            "尾声恢复寄存器，ret 按 X30 跳回调用点",
        ],
    },
    "a_ar_struct": {
        "title": "结构体访问：偏移是怎么一层层套出来的",
        "sub": "对象指针 → 按偏移取字段 → 再顺着指针取下一层",
        "delay": 860,
        "note": "ldr x1, [x0, #0x10] 里的 #0x10 就是结构体字段偏移。",
        "cards": [
            ("对象指针", "x0 指向结构体起始地址"),
            ("取字段", "ldr x1, [x0, #0x10]"),
            ("解引用", "ldr w2, [x1, #0x8]"),
            ("写回字段", "str w3, [x0, #0x18]"),
        ],
        "labels": [
            "x0 是对象指针，指向结构体的起始地址",
            "ldr x1, [x0, #0x10] 取出偏移 0x10 处的指针字段",
            "ldr w2, [x1, #0x8] 再取这个指针指向对象的 4 字节字段",
            "str w3, [x0, #0x18] 把计算结果写回原对象偏移 0x18",
        ],
    },
    "a_ar_cond": {
        "title": "if / else 编译后的控制流",
        "sub": "cmp 设标志 → b.cond 选分支 → 两块在汇合点继续",
        "delay": 860,
        "note": "带 s 的运算和 cmp 会更新 NZCV，后面的 b.cond 靠它决定走哪边。",
        "cards": [
            ("cmp 比较", "计算差值并更新 NZCV"),
            ("条件跳转", "b.eq / b.lt 按条件码走"),
            ("执行分支", "只执行 then 或 else 其中一块"),
            ("汇合", "后续代码不关心走了哪边"),
        ],
        "labels": [
            "先执行 cmp / subs，把比较结果写进 NZCV 标志位",
            "b.cond 根据条件码跳到 then 或 else 分支",
            "执行其中一个分支的指令块",
            "两块在汇合点继续，后续代码不关心走了哪边",
        ],
    },
    "a_ar_switch": {
        "title": "switch 被编译成跳转表",
        "sub": "越界检查 → 查表 → 加基址 → 间接跳转",
        "delay": 860,
        "note": "看到 br xN 前面紧跟 ldr 和 add，基本就是 switch 跳转表。",
        "cards": [
            ("越界检查", "cmp + b.hi 跳 default"),
            ("取表基址", "adrp / add 算出跳转表地址"),
            ("查表", "ldrsw 读 32 位相对偏移"),
            ("算目标", "add 得到 case 块地址"),
            ("间接跳", "br x1 跳到对应 case"),
        ],
        "labels": [
            "cmp w0, #N；b.hi default 做越界检查",
            "adrp / add 取跳转表基址",
            "ldrsw x1, [table, w0, lsl #2] 读表项（32 位相对偏移）",
            "add x1, table, x1 算出目标地址",
            "br x1 间接跳到对应的 case 块",
        ],
    },
    "a_ar_svc": {
        "title": "一次 svc 的往返",
        "sub": "用户态准备 → 陷入 EL1 → 查表执行 → eret 返回",
        "delay": 860,
        "note": "系统调用号放 X8，参数放 X0–X5，结果回 X0。",
        "cards": [
            ("准备", "X8 = 调用号，X0–X5 = 参数"),
            ("陷入", "svc #0 触发同步异常，切到 EL1"),
            ("查表", "按 X8 在 sys_call_table 找函数"),
            ("执行", "内核实现，结果写回 X0"),
            ("返回", "eret 回到用户态下一条指令"),
        ],
        "labels": [
            "用户态把调用号放进 X8，参数放进 X0–X5",
            "执行 svc #0，触发同步异常，CPU 切到 EL1",
            "内核根据 X8 在 sys_call_table 里找到处理函数",
            "处理函数执行，结果写回 X0（负数是 -errno）",
            "eret 回到用户态下一条指令",
        ],
    },
    "a_ar_algo": {
        "title": "从指令形状猜用途",
        "sub": "先看数据宽度与指令类别，再定位常量与循环",
        "delay": 860,
        "note": "先认类别，再抠细节：AES、SHA、CRC、浮点，各有各的招牌指令。",
        "cards": [
            ("向量异或", "ldr qN + eor：块加密或校验"),
            ("加密指令", "aese / sha256h：AES / SHA"),
            ("除法取模", "sdiv / udiv：哈希表或编码"),
            ("浮点运算", "fadd / fmul：数学计算"),
            ("循环移位", "反复异或移位：CRC 或混淆"),
        ],
        "labels": [
            "大量 ldr qN + eor / add：块加密或校验",
            "出现 aese / sha256h：AES / SHA 硬件指令",
            "出现 sdiv / udiv 与取模：可能是哈希表或编码",
            "fadd / fmul / fsqrt：浮点数学或物理计算",
            "循环里对同一块数据反复异或移位：CRC 或简单混淆",
        ],
    },
    "a_ar_read": {
        "title": "读一个陌生函数的五步",
        "sub": "签名 → 结构体 → 循环 → 调用 → 语义",
        "delay": 860,
        "note": "不要从第一行硬读：先画数据流草图，再回头填细节。",
        "cards": [
            ("看签名", "X0–X7 哪些被读，X0 写了什么"),
            ("看访存", "ldr/str 偏移 → 结构体布局"),
            ("看循环", "往回跳的 b.cond / cbz"),
            ("看调用", "bl / blr 的目标是谁"),
            ("合并语义", "每段翻成一句话，拼出函数"),
        ],
        "labels": [
            "看入口：X0–X7 哪些被读、X0 最后写了什么 → 函数签名",
            "看访存：ldr/str 的偏移 → 结构体字段布局",
            "看回边：往回跳的 b.cond / cbz → 循环与数组遍历",
            "看 bl / blr：调用了哪些函数 → 它依赖什么",
            "合并：把每段翻译成一句话，拼出函数语义",
        ],
    },
    "a_ar_static": {
        "title": "静态与动态互相印证",
        "sub": "静态提假设 → 动态打点 → 回到静态修正",
        "delay": 860,
        "note": "静态告诉你可能怎么走，动态告诉你实际怎么走。",
        "cards": [
            ("静态定位", "反汇编找候选函数与分支"),
            ("提出假设", "这个函数在做什么、参数是什么"),
            ("动态打点", "Frida / gdb 记录真实值"),
            ("对照修正", "修正结构体偏移或控制流"),
            ("写回笔记", "验证过的结论继续下一个"),
        ],
        "labels": [
            "反汇编定位候选函数与关键分支",
            "提出假设：这个函数在做什么、参数是什么",
            "Frida / gdb 在入口与分支处打点，记录真实值",
            "对照假设，修正结构体偏移或控制流判断",
            "把验证过的结论写回笔记，继续下一个函数",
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
