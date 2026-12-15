# -*- coding: utf-8 -*-
"""第六批新增动图：U01 章节补充（ARM64 调用约定、内存映射、JNI、syscall、回归）。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_arm64_call": {
        "title": "ARM64 函数调用约定：参数和返回值放在哪",
        "sub": "x0–x7 传参，x0 回值，LR 记住返回地址，SP 指向栈顶",
        "delay": 860,
        "note": "调 so 函数前，先把 x0–x7 和 SP 摆对；返回值只看 x0。",
        "cards": [
            ("x0–x7 传参", "前 8 个整型/指针参数依次放"),
            ("x8 间接结果", "返回大结构体时放地址"),
            ("LR 存返回地址", "bl 指令自动写入 x30"),
            ("SP 栈顶", "局部变量与保存的寄存器在栈上"),
            ("x0 返回", "函数结束时把结果放进 x0"),
        ],
        "labels": [
            "调用前：前 8 个整型或指针参数依次放进 x0–x7",
            "如果函数返回大结构体，x8 存放结果缓冲区地址",
            "bl 指令把下一条指令地址写进 LR（x30），函数返回时跳回",
            "SP 指向栈顶，栈帧里保存局部变量与被调用者保存寄存器",
            "函数返回时把结果放进 x0，调用方读 x0 拿返回值",
        ],
    },
    "a_unicorn_mem": {
        "title": "Unicorn 内存映射：一块内存怎么被管起来",
        "sub": "mem_map 按页建立映射并设权限，越界或越权都会触发异常",
        "delay": 860,
        "note": "先 mem_map 再 mem_write；地址没按页对齐或权限不对，都会当场报错。",
        "cards": [
            ("mem_map", "按 4KB 页对齐，申请一段虚拟内存"),
            ("设权限", "读 / 写 / 执行，可分别指定"),
            ("mem_write", "把代码或数据写进已映射区域"),
            ("执行与访问", "取指、读写都按权限检查"),
            ("越界处理", "未映射或越权触发 UC_HOOK_MEM_INVALID"),
        ],
        "labels": [
            "mem_map 按 4KB 页对齐申请一段虚拟内存",
            "为这段内存设置权限：可读、可写、可执行",
            "mem_write 把代码或数据写进已映射区域",
            "CPU 取指与读写时，按页权限检查每次访问",
            "访问未映射地址或越权，触发 UC_HOOK_MEM_INVALID 回调",
        ],
    },
    "a_unidbg_jni": {
        "title": "unidbg 模拟 JNI：Java 调用怎么被接住",
        "sub": "JNIEnv 函数表 → AbstractJni → Java 对象与反射",
        "delay": 860,
        "note": "JNI 调用不是「跑 Java」，而是 unidbg 按 JNIEnv 函数表逐项应答。",
        "cards": [
            ("FindClass", "按类名返回 jclass 句柄"),
            ("GetMethodID", "按方法名与签名返回 jmethodID"),
            ("NewObject / Call", "创建对象或调用方法，返回 jobject"),
            ("GetField / SetField", "读写 Java 字段值"),
            ("异常与释放", "ExceptionCheck、DeleteLocalRef"),
        ],
        "labels": [
            "so 调 FindClass，传入类名，unidbg 返回一个 jclass 句柄",
            "GetMethodID 按方法名与签名查到 jmethodID",
            "NewObject 或 CallXxxMethod 创建对象、调用方法",
            "GetField / SetField 读写 Java 字段值",
            "最后处理异常检查与局部引用释放，完成一次 JNI 往返",
        ],
    },
    "a_unidbg_syscall": {
        "title": "一次 openat 在 unidbg 里的旅程",
        "sub": "svc #0 → SyscallHandler → IOResolver → 本地文件",
        "delay": 860,
        "note": "路径映射对了，文件才读得到；返回值和 errno 要跟真机一致。",
        "cards": [
            ("svc #0", "指令触发系统调用陷入"),
            ("取 syscall 号", "x8 指定调用号，x0–x5 是参数"),
            ("SyscallHandler", "按调用号分发到对应处理函数"),
            ("IOResolver", "把设备路径映射到本地文件"),
            ("返回结果", "x0 放返回值或 -errno"),
        ],
        "labels": [
            "so 执行 svc #0，触发系统调用陷入",
            "x8 里是调用号（如 openat），x0–x5 是参数",
            "unidbg 的 SyscallHandler 按调用号分发处理",
            "IOResolver 把 /proc/self/maps 这类路径映射到本地文件",
            "把结果写回 x0，读不到就返回 -errno，与真机保持一致",
        ],
    },
    "a_unidbg_regress": {
        "title": "回归验证：拿真机样本给模拟器打分",
        "sub": "真机抓 N 组输入输出 → 模拟器批量跑 → 逐条比对",
        "delay": 860,
        "note": "能跑不等于算对；没有对照样本，补出来的环境只是在自说自话。",
        "cards": [
            ("真机抓样本", "记录输入、输出与调用参数"),
            ("整理用例", "写成 CSV/JSON，固定顺序"),
            ("模拟器批量跑", "循环调用，记录返回值"),
            ("逐条比对", "不一致的挑出来单独查"),
            ("定位差异", "回到补环境或算法细节"),
        ],
        "labels": [
            "在真机上用 Frida 记录 N 组输入、输出与参数",
            "把样本整理成固定格式的用例文件",
            "在 unidbg 里循环调用同一个函数，记录返回值",
            "逐条比对真机与模拟器的结果，标出不一致的用例",
            "对不一致的用例单独排查：是环境补错，还是算法没复现对",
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
