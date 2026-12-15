# -*- coding: utf-8 -*-
"""第二批新增动图：TEE 证书链、VFS 路径查找、ftrace/kprobe、ArtMethod trampoline、
单步调试、Chrome 多开隔离、GumJS 脚本时序、deopt 去优化。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_tee": {
        "title": "TEE 与 Key Attestation：证书链是怎么被签出来的",
        "sub": "私钥在 TEE 里生成，永不离开；证书由厂商密钥逐级签发",
        "delay": 860,
        "note": "设备证书链的根是 Google 根密钥，中间是厂商密钥，叶子是设备密钥。",
        "cards": [
            ("生成密钥对", "TEE 内生成，私钥不出安全世界"),
            ("构造证书请求", "把公钥、设备状态写进 challenge"),
            ("厂商签名", "厂商 Attestation Key 签出叶子证书"),
            ("串成证书链", "设备 → 厂商 → Google 根"),
            ("服务器验证", "逐级验签，核对 challenge 与状态"),
        ],
        "labels": [
            "App 请求在 TEE 内生成一对密钥，私钥永不离开安全世界",
            "构造 attestation challenge，把公钥与设备状态一起编码",
            "厂商的 Attestation Key 对请求签名，生成设备叶子证书",
            "叶子证书与厂商证书、Google 根证书串成完整证书链",
            "服务器逐级验签，并核对 challenge 与设备锁定状态",
        ],
    },
    "a_vfs": {
        "title": "VFS 路径查找：open 一个路径到底走了多少步",
        "sub": "从根目录逐级查 dentry 缓存，最后落到 inode 与 file 对象",
        "delay": 860,
        "note": "路径解析是“逐分量下钻”，dentry cache 命中就省一次磁盘查找。",
        "cards": [
            ("拿到路径字符串", "/data/local/tmp/x"),
            ("逐级下钻", "从根开始，按 / 拆分量"),
            ("查 dentry 缓存", "命中直接复用，未命中再查文件系统"),
            ("取 inode", "dentry 指向真实 inode"),
            ("生成 file 对象", "分配 fd，返回给调用方"),
        ],
        "labels": [
            "系统调用拿到路径字符串 /data/local/tmp/x",
            "路径解析器从根目录开始，按 / 逐级下钻",
            "每一级先查 dentry cache，命中就不用访问文件系统",
            "找到目标 dentry 后取得对应 inode",
            "创建 struct file 并分配 fd，返回给调用方",
        ],
    },
    "a_ftrace": {
        "title": "ftrace 与 kprobe：内核里的“断点”怎么下",
        "sub": "kprobe 在函数入口写一条断点指令，命中后走回调再恢复执行",
        "delay": 860,
        "note": "ftrace 用编译期预留的调用点，kprobe 则能在运行时任意函数下探针。",
        "cards": [
            ("注册探针", "把目标函数地址交给 kprobe"),
            ("写入断点", "入口处替换成 brk 指令，保存原指令"),
            ("命中陷入", "CPU 执行到此处触发异常"),
            ("执行回调", "调用 pre_handler，可读写寄存器"),
            ("恢复执行", "单步执行原指令，再继续正常流程"),
        ],
        "labels": [
            "向内核注册 kprobe，指定要探测的函数地址",
            "在函数入口写入断点指令，并保存被替换的原指令",
            "CPU 执行到入口时命中，触发调试异常",
            "异常处理器调用注册的 pre_handler，可读取寄存器与参数",
            "单步执行原指令后恢复现场，函数继续正常执行",
        ],
    },
    "a_trampoline": {
        "title": "LSPlant trampoline：替换入口后怎么调用原方法",
        "sub": "入口指针指向 trampoline，trampoline 再跳回原代码",
        "delay": 860,
        "note": "trampoline 的关键是保存原入口，并在自己的实现里能回调它。",
        "cards": [
            ("保存原入口", "记下 ArtMethod 原本的 entry_point"),
            ("分配 trampoline", "生成一小段可执行桩代码"),
            ("替换入口", "把 entry_point 指向 hook 实现"),
            ("hook 执行", "处理前后逻辑，需要时调原方法"),
            ("回调原入口", "跳进保存的原地址，执行原始代码"),
        ],
        "labels": [
            "保存 ArtMethod 原本的 entry_point 指针",
            "为 hook 分配一段可执行的 trampoline 桩代码",
            "把 ArtMethod 的 entry_point 替换为 hook 实现",
            "调用发生时进入 hook，先执行前后的处理逻辑",
            "需要调原方法时，经 trampoline 跳回保存的原入口",
        ],
    },
    "a_singlestep": {
        "title": "内核单步：为什么一条指令要停一次",
        "sub": "设置单步标志后，每条指令执行完都触发一次异常",
        "delay": 860,
        "note": "单步适合短路径追踪：每条指令都陷入一次，代价高但看得最细。",
        "cards": [
            ("设置单步位", "在 PSTATE 里置位单步标志"),
            ("执行一条指令", "CPU 正常取指执行"),
            ("触发异常", "执行完立即陷入调试异常"),
            ("记录现场", "读 PC 与寄存器，保存轨迹"),
            ("清除单步", "追踪结束，恢复正常执行"),
        ],
        "labels": [
            "在目标线程的 PSTATE 中设置单步标志位",
            "CPU 正常取指并执行一条指令",
            "每条指令执行完都会立即触发一次调试异常",
            "异常处理器读取 PC 与寄存器，记录下这条指令的轨迹",
            "追踪结束后清除单步标志，恢复正常执行",
        ],
    },
    "a_chrome": {
        "title": "Chrome 多开：每个实例怎么互不打扰",
        "sub": "独立 user profile + 独立数据目录 + 独立渲染进程",
        "delay": 860,
        "note": "多开隔离靠的是“数据目录 + 进程 + 应用身份”三层都分开。",
        "cards": [
            ("创建 user profile", "每个实例分配独立 Android user"),
            ("独立数据目录", "CE/DE 存储互不共享"),
            ("启动主进程", "带自己的 profile 参数启动"),
            ("派生渲染进程", "child process 继承该 profile"),
            ("CDP 端口隔离", "各实例调试端口互不冲突"),
        ],
        "labels": [
            "为每个 Chrome 实例创建一个独立的 Android user profile",
            "各自拥有独立的 CE/DE 数据目录，存储互不共享",
            "用各自的 profile 参数启动主进程",
            "主进程派生的渲染进程继承同一个 profile 上下文",
            "每个实例使用不同的 CDP 调试端口，互不冲突",
        ],
    },
    "a_gumjs": {
        "title": "GumJS 脚本时序：setImmediate 为什么总在下一拍",
        "sub": "脚本运行在独立线程，回调进入队列，由事件循环调度",
        "delay": 860,
        "note": "setImmediate 不是立刻执行，而是排到当前脚本执行完之后。",
        "cards": [
            ("脚本加载", "脚本被编译进 QuickJS 运行时"),
            ("同步执行", "顶层代码先跑完"),
            ("setImmediate 入队", "回调放进待执行队列"),
            ("事件循环取任务", "当前脚本让出后取下一个"),
            ("回调执行", "在 JS 线程上运行回调"),
        ],
        "labels": [
            "脚本被加载并编译进 QuickJS 运行时",
            "顶层同步代码先执行完",
            "setImmediate 把回调放入待执行队列，而不是立即调用",
            "事件循环在当前脚本让出后取出下一个任务",
            "回调在 JS 线程上执行，再回到事件循环",
        ],
    },
    "a_deopt": {
        "title": "去优化 deopt：为什么 hook 之后要把 JIT 代码丢掉",
        "sub": "已编译的代码里内联了旧入口，必须让 ART 回到解释执行",
        "delay": 860,
        "note": "改完 ArtMethod 不 deopt，已编译的调用点仍会走旧代码，hook 看似无效。",
        "cards": [
            ("方法已被 JIT", "调用点内联了旧入口地址"),
            ("修改 ArtMethod", "hook 替换了 entry_point"),
            ("触发 deopt", "标记方法需要去优化"),
            ("回退解释执行", "丢弃已编译代码，走解释器"),
            ("重新进入", "再次调用时经解释器进入 hook"),
        ],
        "labels": [
            "方法已被 JIT 编译，调用点内联了旧的入口地址",
            "hook 替换了 ArtMethod 的 entry_point",
            "标记该方法需要去优化，通知 ART 处理",
            "丢弃已编译的机器码，回退到解释执行",
            "再次调用时经解释器进入新的 hook 实现",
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
