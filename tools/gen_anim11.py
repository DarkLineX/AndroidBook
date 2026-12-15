# -*- coding: utf-8 -*-
"""第十一批动图：读汇编、动静闭环、VMP 还原、定制 ROM、Hook 四层、三层排障。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_ar_readasm": {
        "title": "读一个陌生函数：五步骨架法",
        "sub": "找边界 → 找调用 → 找循环 → 找分支 → 核对细节",
        "delay": 880,
        "note": "别从第一行开始逐条啃：骨架比细节重要得多。",
        "cards": [
            ("找边界", "stp x29,x30 开头，ret 结尾"),
            ("找调用", "BL 后面的符号暴露意图"),
            ("找循环", "往回跳的 B.cond 是循环"),
            ("找分支", "往前跳跳过一小段的是 if"),
            ("核对细节", "回到寄存器与寻址模式逐条验证"),
        ],
        "labels": [
            "函数开头通常是 stp x29, x30 压栈，结尾是 ret，范围立刻确定",
            "看 BL 调用了谁：malloc/free 管内存，memcmp 做比较，strlen 处理字符串",
            "往回跳的分支就是循环；循环里计数器每次加一，那就是 for",
            "往前跳跳过一小段的是 if；一串相邻的 B 跳转就是 switch 跳转表",
            "回到寄存器与寻址模式，逐条核对前面猜出来的意图",
        ],
    },
    "a_ar_toolchain": {
        "title": "静态与动态的闭环：互相指路",
        "sub": "静态提假设 → 动态看数值 → 回到静态理解算法 → 再验证",
        "delay": 880,
        "note": "静态告诉你“可能是什么”，动态告诉你“运行时到底是什么”。",
        "cards": [
            ("静态读结构", "objdump / readelf / Ghidra"),
            ("动态下断点", "Frida 在函数入口打印参数"),
            ("看返回值", "onLeave 打印 ret 与内存"),
            ("回到静态", "用实际值理解算法"),
            ("再验证一次", "改输入看输出是否一致"),
        ],
        "labels": [
            "静态工具告诉你代码长什么样、调用了谁、常量是多少",
            "在可疑函数入口用 Frida attach，打印 args[0..7] 的实际值",
            "在 onLeave 里打印返回值与关键内存，和静态猜测对比",
            "带着真实数值回到反汇编，理解每一步运算的含义",
            "换一组输入再跑一次，确认结论稳定、不是巧合",
        ],
    },
    "a_d_vmp": {
        "title": "VMP 还原：四步拆开虚拟化",
        "sub": "定位解释器 → 提取字节码 → 识别 handler → 重建语义",
        "delay": 900,
        "note": "VMP 不是不可还原，而是成本高：先确认哪些函数真的被虚拟化。",
        "cards": [
            ("定位解释器", "大循环 + 分发跳转表"),
            ("提取字节码", "从数据段抠出并解密"),
            ("识别 handler", "每个 opcode 对应一段代码"),
            ("重建语义", "按执行顺序串成伪代码"),
            ("回原程序验证", "输入相同，输出必须相同"),
        ],
        "labels": [
            "VM 入口通常是一个大循环加一张分发跳转表，找到它就知道解释器在哪",
            "把加密的字节码从数据段里抠出来，确认它的解密方式",
            "逐个标注每个 opcode 对应的 handler 语义：读哪个寄存器、写哪个寄存器",
            "按执行顺序把 handler 串起来，还原成等价的伪代码或 IR",
            "把还原结果套回原程序验证：同样的输入必须得到同样的输出",
        ],
    },
    "a_r_customrom": {
        "title": "定制 ROM 的四类改动，各归各位",
        "sub": "加文件 → 改默认值 → 加权限 → 改行为",
        "delay": 880,
        "note": "改配方而不是改成品：让改动留在源码树里可复现。",
        "cards": [
            ("加文件", "PRODUCT_PACKAGES 里加模块"),
            ("改默认值", "overlay / 属性覆盖"),
            ("加权限", "sepolicy 与权限白名单"),
            ("改行为", "改源码或打补丁"),
            ("重新编译", "产物进镜像，验证生效"),
        ],
        "labels": [
            "新增 APK 或模块：写进 PRODUCT_PACKAGES，编译后自动进系统镜像",
            "改默认设置：用 overlay 或 PRODUCT_PROPERTY_OVERRIDES，而不是手改产物",
            "加权限：sepolicy 规则与 privapp-permissions 白名单一起写",
            "改行为：改源码或打补丁，重新编译，而不是解包镜像塞文件",
            "编译出镜像并刷入，确认包名、版本与行为符合预期",
        ],
    },
    "a_t_hook4": {
        "title": "Hook 的四层入口：从 Java 到系统调用",
        "sub": "Java → Native 导出 → Native 内部 → 系统调用",
        "delay": 880,
        "note": "越往下越底层，也越容易被检测到。",
        "cards": [
            ("Java 层", "Java.use / Xposed"),
            ("Native 导出", "Interceptor.attach"),
            ("Native 内部", "偏移 + inline hook"),
            ("系统调用", "seccomp / ptrace / Stalker"),
            ("选择层", "按目标与检测强度取舍"),
        ],
        "labels": [
            "Java 层：用 Frida Java.use 或 Xposed 替换 ArtMethod 入口",
            "Native 导出：Interceptor.attach 挂 so 的导出函数，看参数与返回值",
            "Native 内部：导出符号被藏起来时，用偏移加 inline hook",
            "系统调用：seccomp、ptrace、Stalker 观察底层行为",
            "按目标与检测强度选层：越底层能力越强，也越容易留下痕迹",
        ],
    },
    "a_a_triage": {
        "title": "排障三层：把问题锁在某一层",
        "sub": "系统层 → 应用层 → 代码层，每层只问一个是非题",
        "delay": 880,
        "note": "一上来就钻代码层，结果发现是设备没连上——这就是没分层。",
        "cards": [
            ("系统层", "adb devices / getprop"),
            ("应用层", "pidof / logcat"),
            ("代码层", "模块加载？函数调用？"),
            ("定位问题", "停在不通过的那一层"),
            ("修复并复验", "回到该层重新验证"),
        ],
        "labels": [
            "系统层：adb devices 看设备在不在，getprop 看系统版本对不对",
            "应用层：pidof 看进程起没起，logcat 看日志报什么错",
            "代码层：Frida 里看模块有没有加载、目标函数有没有被调用、返回值对不对",
            "哪一层不通过就停在哪一层排查，不跳层、不猜",
            "修复后回到同一层重新验证，确认通过再往上走",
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
