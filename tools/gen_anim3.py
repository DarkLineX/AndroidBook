# -*- coding: utf-8 -*-
"""第三批新增动图：root/注入检测、Frida 系列、内核进程、侧信道等。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_rootdetect": {
        "title": "root 检测：一个 App 到底在查什么",
        "sub": "路径、属性、进程、挂载点，四类线索拼出设备画像",
        "delay": 860,
        "note": "检测不是单一信号，而是多条弱信号互相印证；隐藏也要成体系地应对。",
        "cards": [
            ("查路径", "su、magisk、busybox 是否可访问"),
            ("读属性", "ro.debuggable、ro.secure 等"),
            ("扫进程", "/proc 下有没有异常进程"),
            ("看挂载", "mountinfo 里有没有可疑挂载"),
            ("综合判定", "多条信号加权得出风险分"),
        ],
        "labels": [
            "检测方先检查常见 root 路径是否存在或可执行",
            "读取系统属性，看是否处于可调试或非安全状态",
            "扫描 /proc 下的进程列表，寻找已知的 root 进程",
            "检查挂载信息，寻找可疑的 overlay 或 bind 挂载",
            "把多条弱信号加权汇总，得出设备的风险评分",
        ],
    },
    "a_injectdetect": {
        "title": "注入检测：怎么发现“有人在看我”",
        "sub": "maps 里的陌生模块、线程名、TracerPid、断点指令，都是痕迹",
        "delay": 860,
        "note": "注入方留下痕迹的地方，就是检测方下手的入口；两边是同一份地图。",
        "cards": [
            ("读 maps", "扫描已加载的 so，找陌生模块"),
            ("看线程名", "gum-js-loop、gmain 等特征名"),
            ("查 TracerPid", "/proc/self/status 里是否被 ptrace"),
            ("查断点", "代码段首字节是否为 brk"),
            ("综合判定", "任一命中即标记为被注入"),
        ],
        "labels": [
            "读取 /proc/self/maps，寻找不在白名单里的陌生 so",
            "检查线程名列表，匹配 gum-js-loop 等已知特征",
            "查看 TracerPid 是否为非零，判断是否被 ptrace",
            "检查关键函数首字节是否被替换成断点指令",
            "任一信号命中就标记为被注入，触发后续处置",
        ],
    },
    "a_fridajava": {
        "title": "Java.perform：为什么要在类加载之后才执行",
        "sub": "等 ART 起来、等目标类加载，再挂 Java 层 hook",
        "delay": 860,
        "note": "Java.perform 的 fn 不是立刻跑，而是等 Java 运行时与类加载器就绪。",
        "cards": [
            ("脚本加载", "native 层先执行初始化"),
            ("等待 Java 就绪", "ART 运行时尚未完成启动"),
            ("Java.perform 入队", "回调挂到 Java 线程的待执行队列"),
            ("类加载器就绪", "目标类可以被查找"),
            ("执行 fn", "在 Java 线程上挂 hook"),
        ],
        "labels": [
            "脚本被加载，native 层的初始化先执行",
            "此时 ART 运行时还没完全就绪，不能直接操作 Java 对象",
            "Java.perform 把回调挂到 Java 线程的待执行队列上",
            "等待类加载器就绪，目标类已经可以被查找",
            "在 Java 线程上执行回调，挂上 Java 层 hook",
        ],
    },
    "a_fridaipc": {
        "title": "Frida server IPC：脚本和注入器怎么对话",
        "sub": "控制通道 + 会话 + 消息，组成一条双向管道",
        "delay": 860,
        "note": "host 侧发指令，server 侧执行并把结果回传，靠的是同一条连接。",
        "cards": [
            ("建立连接", "host 连到设备上的 frida-server"),
            ("创建会话", "attach 到目标进程，建立 session"),
            ("加载脚本", "脚本源码下发到目标进程"),
            ("收发消息", "script 与 host 双向通信"),
            ("销毁会话", "detach，释放资源"),
        ],
        "labels": [
            "host 通过 adb 端口连接到设备上的 frida-server",
            "attach 到目标进程，创建一个会话",
            "把脚本源码下发给目标进程，在 JS 线程上编译执行",
            "脚本与 host 之间通过消息通道双向通信",
            "会话结束时 detach，释放注入的资源与线程",
        ],
    },
    "a_fridaselinux": {
        "title": "Frida 与 SELinux：avc denied 之后怎么办",
        "sub": "先看拒绝日志定位被拦的动作，再决定是补规则还是换路径",
        "delay": 860,
        "note": "SELinux 拒绝不是“坏了”，而是一条可读的日志：谁在什么上下文里做了什么。",
        "cards": [
            ("触发拒绝", "进程执行了策略不允许的操作"),
            ("avc denied", "内核记录一条 AVC 拒绝日志"),
            ("读日志", "看 scontext、tcontext、tclass、perm"),
            ("判断策略", "确认是缺规则还是越权"),
            ("处置", "补规则、换上下文，或调整路径"),
        ],
        "labels": [
            "进程在某个上下文中执行了策略不允许的操作",
            "内核在审计日志里记下一条 avc denied",
            "读取日志中的源上下文、目标上下文、类别与权限",
            "判断是策略缺失还是确实越权",
            "选择补规则、切换上下文或调整访问路径",
        ],
    },
    "a_fridahook": {
        "title": "Frida 默认 Hook：Interceptor 是怎么改代码的",
        "sub": "改写入口指令跳到 trampoline，再跳回原函数",
        "delay": 860,
        "note": "Interceptor 在内存里改指令，目标函数入口被换成跳转，原指令搬到 trampoline。",
        "cards": [
            ("定位函数", "拿到目标函数地址"),
            ("改写入口", "写入跳转，指向 trampoline"),
            ("进入回调", "onEnter 先执行"),
            ("执行原函数", "经 trampoline 跑原始指令"),
            ("onLeave", "返回前执行 onLeave，处理返回值"),
        ],
        "labels": [
            "拿到目标函数的入口地址",
            "把入口指令改写为跳转，指向分配好的 trampoline",
            "调用发生时先进入 JS 侧的 onEnter 回调",
            "onEnter 返回后，经 trampoline 执行原始函数代码",
            "原函数返回时执行 onLeave，可修改返回值",
        ],
    },
    "a_fork": {
        "title": "fork：为什么子进程是父进程的复制品",
        "sub": "页表复制 + 写时复制，子进程一开始和父进程共享物理页",
        "delay": 860,
        "note": "fork 不是“把内存拷一遍”，而是复制页表，把物理页标成只读共享。",
        "cards": [
            ("调用 fork", "父进程发起系统调用"),
            ("复制页表", "子进程拿到一份相同的页表"),
            ("标记只读", "共享页设为只读 + COW"),
            ("任一方写", "触发缺页，复制该页"),
            ("各自运行", "此后两进程地址空间独立"),
        ],
        "labels": [
            "父进程调用 fork，请求创建一个子进程",
            "内核为子进程复制一份与父进程相同的页表",
            "共享的物理页被标记为只读，并打上写时复制标记",
            "任一方尝试写入时触发缺页，内核复制这一页",
            "此后两个进程拥有各自独立的地址空间",
        ],
    },
    "a_binder_ipc": {
        "title": "Binder 一次调用：参数怎么跨进程传过去",
        "sub": "ioctl 进内核 → 找到目标进程 → 拷贝数据 → 唤醒线程",
        "delay": 860,
        "note": "Binder 的核心是“一次拷贝”：数据从发送方直接进目标进程的地址空间。",
        "cards": [
            ("ioctl 进入", "客户端调 transact"),
            ("内核查节点", "按 handle 找到目标 binder_node"),
            ("拷贝数据", "写入目标进程的映射区"),
            ("唤醒线程", "目标进程的线程被唤醒"),
            ("返回结果", "处理完写回，客户端继续"),
        ],
        "labels": [
            "客户端通过 ioctl 发起一次 Binder transact",
            "内核按 handle 查表，找到目标 binder_node 与进程",
            "把参数数据拷贝进目标进程的 mmap 映射区",
            "唤醒目标进程里等待的 Binder 线程",
            "目标处理完把结果写回，客户端继续执行",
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
