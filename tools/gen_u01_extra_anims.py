# -*- coding: utf-8 -*-
"""U01 增补动图：加载真实 so、虚拟 /proc、固定不确定源、指令 trace、寄存器交接。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_unidbg_load": {
        "title": "加载一个真实 so：ELF 是怎么被搬进内存的",
        "sub": "读头 → 映射段 → 写初值 → 重定位 → 跑初始化 → 找导出",
        "delay": 880,
        "note": "只有把段、重定位、init_array 都走完，导出函数的地址才是「能调」的地址。",
        "cards": [
            ("读 ELF 头", "段表与虚拟地址"),
            ("映射 PT_LOAD", "逐段 mem_map"),
            ("写初值", ".data 初值、.bss 清零"),
            ("重定位", "回填 GOT 与桩"),
            ("跑初始化", "DT_INIT、init_array"),
            ("找导出符号", "按名字取地址"),
        ],
        "labels": [
            "读 ELF 头与 program header，拿到每段的文件偏移、虚拟地址与权限",
            "按 PT_LOAD 逐段 mem_map，把文件内容写进对应虚拟地址",
            ".data 写初值、.bss 清零，再按 p_memsz 补足尾部空间",
            "解析导入符号，回填 GOT 与重定位表，把外部函数地址写成桩",
            "依次执行 DT_INIT、init_array，让 so 自己完成初始化",
            "从动态符号表里按名字找到导出函数，拿到它在模拟内存中的地址",
        ],
    },
    "a_unidbg_proc": {
        "title": "虚拟文件：/proc 和系统属性是怎么编出来的",
        "sub": "拦路径 → 挑模板 → 写缓冲 → 回长度 → 保持自洽",
        "delay": 880,
        "note": "编出来的内容不必「真」，但必须与其它字段对得上，否则一致性检查会露馅。",
        "cards": [
            ("拦下路径", "openat /proc/self/maps"),
            ("挑模板", "预置虚拟内容"),
            ("写进缓冲", "按真实格式逐行填"),
            ("回长度与 errno", "read 到末尾返回 0"),
            ("保持自洽", "与 Build 字段对得上"),
        ],
        "labels": [
            "so 调 openat 打开 /proc/self/maps，unidbg 先拦下这个路径",
            "不走真实文件系统，直接从预置模板里挑出对应的虚拟内容",
            "把内容写进 so 提供的缓冲区，按真实文件的格式逐行填好",
            "read 返回字节数，读到末尾返回 0，errno 与真机保持一致",
            "这些内容还要和 maps、Build 字段对得上，否则一致性检查会露馅",
        ],
    },
    "a_unidbg_fix": {
        "title": "把不确定变成确定：固定时间、随机数与设备标识",
        "sub": "发现不确定 → 挂日志 → 抓真机值 → 固定返回 → 回归",
        "delay": 880,
        "note": "同一输入跑两遍结果不同，先别怀疑算法，先找是谁在「掷骰子」。",
        "cards": [
            ("发现不确定", "同输入两次结果不同"),
            ("挂日志", "时间、随机、标识调用"),
            ("抓真机值", "同输入的真实返回"),
            ("固定返回值", "每次运行完全一致"),
            ("回归比对", "全部样本对上才算数"),
        ],
        "labels": [
            "先跑两遍同一输入：结果不同，说明有随机数或时间参与了计算",
            "把 gettimeofday、clock_gettime、rand 这些调用都挂上日志",
            "在真机上抓一份同输入的真实返回值，作为基准",
            "在模拟器里把这些调用固定成抓到的值，让每次运行完全一致",
            "再跑回归：所有样本都对上，才说明算法本身被复现了",
        ],
    },
    "a_uc_trace": {
        "title": "指令 trace：从几万条指令里捞出算法",
        "sub": "挂 Hook → 记 PC → 归并模块 → 找热点 → 抽伪代码",
        "delay": 880,
        "note": "命中最高的地址通常就是循环体；循环里反复读写的内存就是查表点。",
        "cards": [
            ("挂 CODE Hook", "emu_start 之前"),
            ("记 PC", "环形缓冲防爆内存"),
            ("按模块归并", "剔除 libc 与桩"),
            ("找热点", "命中次数最高的地址"),
            ("看内存读写", "循环读写的表与密钥"),
            ("抽伪代码", "再用真机样本回归"),
        ],
        "labels": [
            "在 emu_start 前挂上 UC_HOOK_CODE，只记录 PC 与少量寄存器",
            "把每条指令的地址写进环形缓冲，避免日志把内存吃光",
            "执行结束后按所属模块与地址区间归并，剔除 libc 与桩函数",
            "统计每条地址的命中次数，命中最高的就是循环体与查表点",
            "对着循环体读内存 Hook，找出被反复读写的表与密钥",
            "把循环改写成伪代码，再用真机样本逐条回归验证",
        ],
    },
    "a_uc_calltrace": {
        "title": "一次 callFunction 的寄存器交接：x0 从哪来、到哪去",
        "sub": "写参数 → 设 LR → 设 PC → 执行 → 读 x0",
        "delay": 880,
        "note": "参数没写进 x0–x7、LR 没指向哨兵，函数要么算错，要么回不来。",
        "cards": [
            ("写参数", "args 依次进 x0–x7"),
            ("设 LR", "指向哨兵地址"),
            ("设 PC", "导出函数入口"),
            ("执行", "外部调用被 Hook 接住"),
            ("读 x0", "PC 到哨兵即停"),
        ],
        "labels": [
            "callFunction 把 args 依次写进 x0–x7，并记下调用前的寄存器",
            "把 LR 指向一块哨兵地址，函数执行 ret 就会跳到这里停下",
            "PC 指向导出函数入口，emu_start 开始执行",
            "函数内部读写栈与全局变量，调用外部符号时被 Hook 接住",
            "PC 到达哨兵地址，emu_start 返回，读 x0 拿到返回值",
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
