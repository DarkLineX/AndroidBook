# -*- coding: utf-8 -*-
"""第九批动图：内核漏洞与 ROM 定制（补齐薄弱章节的动图演示）。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_kr_privesc": {
        "title": "提权落点：改哪里最稳",
        "sub": "先找到 cred → 决定改哪个字段 → 改完验证 → 避免被校验打回",
        "delay": 880,
        "note": "落点选得好，系统还能继续跑；选得差，下一次调度就 panic。",
        "cards": [
            ("拿到写原语", "任意地址写一次或多次"),
            ("定位 cred", "current→cred，读 uid/euid/cap"),
            ("选落点", "cred 字段 / modprobe_path / 页表"),
            ("写入并回读", "确认字段真的变了"),
            ("验证与收尾", "id 变 0，恢复现场不崩"),
        ],
        "labels": [
            "先用漏洞拿到一次（或多次）内核内存写能力",
            "顺着 current 找到 task_struct，再读 cred 指针与 uid/euid 字段",
            "选择落点：cred 字段最干净，modprobe_path 最简单，页表能力最强也最危险",
            "写入目标值，立刻回读确认没有被写偏或被打回",
            "在用户态执行 id 验证 uid=0，并恢复被改动的现场避免后续崩溃",
        ],
    },
    "a_r_super": {
        "title": "super 动态分区：一个大容器里再切",
        "sub": "super.img 存元数据与各子分区 → 开机由 init 挂成逻辑分区",
        "delay": 880,
        "note": "动态分区让 system/vendor/product 共享一块空间，改大小要重算元数据。",
        "cards": [
            ("super.img", "一个镜像里装多个子分区"),
            ("元数据", "lpmetadata 记录每个分区的起止"),
            ("lpmake 重打包", "按新尺寸生成 super.img"),
            ("刷入设备", "fastboot flash super"),
            ("开机挂载", "init 按元数据映射为逻辑分区"),
        ],
        "labels": [
            "super.img 是一个容器，里面存放 system、vendor、product 等子分区",
            "镜像头部的 lpmetadata 记录每个子分区的大小与偏移",
            "用 lpmake 按新的分区表重新生成 super.img",
            "fastboot flash super super.img 把容器整体刷进设备",
            "开机时 init 读取元数据，把各子分区映射成 /system、/vendor 等挂载点",
        ],
    },
    "a_r_sepolicy": {
        "title": "SELinux 标签与规则：avc denied 是怎么来的",
        "sub": "文件有标签 → 进程有域 → 访问时查规则 → 不通过就打印 avc denied",
        "delay": 880,
        "note": "看到 avc denied，先看 scontext 和 tcontext，再决定打标签还是加规则。",
        "cards": [
            ("文件标签", "file_contexts 决定文件类型"),
            ("进程域", "init 启动服务时切到对应域"),
            ("访问检查", "内核查 allow 规则表"),
            ("拒绝", "不匹配则返回 EACCES 并记日志"),
            ("补规则", "加 allow 或改标签后重编 sepolicy"),
        ],
        "labels": [
            "file_contexts 决定每个路径被打上什么类型标签",
            "init 在启动服务时通过域转换，把进程切到指定 SELinux 域",
            "进程访问文件时，内核用 scontext、tcontext 与访问类型查规则表",
            "规则不匹配就返回 EACCES，并在 dmesg 里打印 avc: denied",
            "根据日志补 allow 规则，或者修正文件标签，重编 sepolicy 后再验证",
        ],
    },
    "a_kr_ko_load": {
        "title": "内核模块加载：insmod 之后发生了什么",
        "sub": "校验 ELF → 解析符号 → 重定位 → 调 init → 模块进入内核",
        "delay": 880,
        "note": "模块能加载的前提是：签名或版本匹配，且所需符号都被内核导出。",
        "cards": [
            ("读入 .ko", "校验 ELF 头与版本 magic"),
            ("解析符号", "未定义符号去 kallsyms 里找"),
            ("重定位", "按内核实际地址修正引用"),
            ("调用 init", "执行模块初始化函数"),
            ("常驻内核", "模块链表挂上，导出自己的符号"),
        ],
        "labels": [
            "insmod 把 .ko 读进内核，先校验 ELF 头与 vermagic 是否匹配当前内核",
            "解析未定义符号，逐个在 kallsyms 中查找内核导出的地址",
            "对代码与数据段做重定位，把符号引用改成实际内核地址",
            "调用模块的 init 函数，注册字符设备、钩子或其它结构",
            "初始化成功后模块挂入内核模块链表，并导出自己声明的符号",
        ],
    },
    "a_kr_panic": {
        "title": "内核 panic 之后：从崩溃到定位",
        "sub": "异常 → 打印调用栈 → 保存现场 → 回到源码对应行",
        "delay": 880,
        "note": "PC、LR、栈回溯三样东西，决定了你能不能找到那一行代码。",
        "cards": [
            ("触发异常", "非法访问或显式 panic"),
            ("打印现场", "PC、LR、寄存器与调用栈"),
            ("定位符号", "用 vmlinux 把地址翻成函数"),
            ("回看源码", "结合反汇编找对应指令"),
            ("复现验证", "改一处再跑同一用例"),
        ],
        "labels": [
            "非法内存访问、BUG_ON 或显式 panic 触发内核异常",
            "内核打印当前 PC、LR、各寄存器与调用栈回溯",
            "用带符号的 vmlinux 把打印出的地址翻译成函数名与偏移",
            "对照反汇编确认是哪条指令出错，回看对应源码逻辑",
            "修改后重跑同一复现用例，确认崩溃点消失",
        ],
    },
    "a_r_porting": {
        "title": "移植一条 ROM：从设备树到能开机",
        "sub": "设备树 → vendor blobs → 内核 → AVB → SELinux → 开机验证",
        "delay": 880,
        "note": "每一步都能单独验证，不要等整包编完才发现卡在第一步。",
        "cards": [
            ("设备树", "描述硬件，先让内核认得板子"),
            ("vendor blobs", "从原厂包提取闭源库与固件"),
            ("内核与 GKI", "对上版本与符号列表"),
            ("AVB 与分区", "重新签名并调整 super 尺寸"),
            ("SELinux 与开机", "补标签规则，直到进桌面"),
        ],
        "labels": [
            "先写对设备树，让内核能识别内存、中断与外设节点",
            "从原厂固件包里提取 vendor blobs，补齐闭源库与固件",
            "编译内核或匹配 GKI 版本，确认符号列表与模块 ABI 对齐",
            "重新签名 vbmeta，并按需调整 super 分区尺寸",
            "补全 SELinux 标签与规则，反复开机验证直到系统正常启动",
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
