# -*- coding: utf-8 -*-
"""第七批动图：内核逆向与漏洞利用（KR）+ ROM 编译与定制（R）。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    # ── KR01 内核镜像拆解 ──
    "a_bootimg_unpack": {
        "title": "boot.img 拆包：一个镜像里装了什么",
        "sub": "boot header → kernel → ramdisk → dtb → 各自落到不同地址",
        "delay": 860,
        "note": "解包只是把几段字节分开；真正要看的是「谁校验谁」和「每一段最终被谁加载」。",
        "cards": [
            ("boot header", "魔数、版本、各段大小与地址"),
            ("kernel", "压缩过的内核镜像，常是 gzip/lz4"),
            ("ramdisk", "init 与第一阶段的挂载脚本"),
            ("dtb", "设备树，描述硬件布局"),
            ("命令行", "cmdline 与 bootconfig 参数"),
        ],
        "labels": [
            "读 boot header：确认魔数、版本、各段的大小与加载地址",
            "取出 kernel 段，通常是 gzip 或 lz4 压缩的内核镜像",
            "取出 ramdisk，里面是 init 与第一阶段挂载脚本",
            "取出 dtb 设备树，它描述内存、中断与设备节点",
            "读出 cmdline 与 bootconfig，它们决定内核启动参数",
        ],
    },
    "a_vmlinux_reloc": {
        "title": "内核解压与重定位：vmlinux 是怎么被摆好的",
        "sub": "解压 → 按段加载 → 重定位 → 处理绝对地址 → 跳到入口",
        "delay": 860,
        "note": "内核里的地址在链接时是「虚拟地址」，运行时还要叠加 KASLR 偏移。",
        "cards": [
            ("解压", "把压缩内核解到内存里"),
            ("段加载", "按 ELF 段把 .text/.data 放到目标地址"),
            ("重定位", "修正绝对地址与相对跳转"),
            ("KASLR 偏移", "整体平移，偏移量每次启动不同"),
            ("跳入口", "跳到 _stext / _head 开始执行"),
        ],
        "labels": [
            "解压压缩过的内核镜像，得到可执行的 ELF 内容",
            "按 ELF 段把 .text、.data、.bss 放到各自的虚拟地址",
            "处理重定位表：修正绝对地址与长跳转",
            "叠加 KASLR 随机偏移，整个内核在虚拟地址空间里平移",
            "跳到内核入口开始执行，随后建立页表、初始化子系统",
        ],
    },
    # ── KR02 符号与地址 ──
    "a_kallsyms_lookup": {
        "title": "kallsyms 查找：内核怎么把地址翻译成名字",
        "sub": "按名字二分 → 命中符号表 → 返回地址；反查则按地址定位最近符号",
        "delay": 860,
        "note": "kallsyms 是压缩存放的；拿到符号表就等于拿到了内核的「地图」。",
        "cards": [
            ("压缩符号表", "names 是一段压缩过的字符串表"),
            ("展开 names", "按顺序解压出每个符号名"),
            ("二分查找", "在按地址排序的表里定位"),
            ("地址 = 基址 + 偏移", "偏移来自 kallsyms_offsets"),
            ("反查", "给地址找最近的符号，用于栈回溯"),
        ],
        "labels": [
            "names 段是一段压缩过的字符串表，按符号顺序排列",
            "按 token 表逐字节展开，得到每个符号的名字",
            "在按地址排序的符号表里二分，定位目标符号",
            "用 kallsyms_offsets 里的相对偏移加上基址，得到运行地址",
            "反查时给一个地址，找最近的符号用于栈回溯与打印",
        ],
    },
    "a_kaslr_leak": {
        "title": "KASLR 与地址泄露：随机化怎么被绕开",
        "sub": "内核整体随机平移 → 泄露一个指针 → 算偏移 → 推出全部地址",
        "delay": 860,
        "note": "KASLR 不是加密，只是把「已知地址」变成「已知偏移」。",
        "cards": [
            ("内核基址随机", "启动时在范围内随机选一个偏移"),
            ("泄露一个指针", "/proc、日志、驱动返回值"),
            ("算偏移", "泄露地址 − 静态符号地址"),
            ("推出基址", "所有符号地址同步平移"),
            ("落点", "得到任意函数的运行地址"),
        ],
        "labels": [
            "启动时内核在允许范围内随机选一个偏移，整个镜像平移",
            "从 /proc、内核日志或某个驱动的返回值里拿到一个内核指针",
            "用泄露地址减去 vmlinux 里该符号的静态地址，得到偏移",
            "这个偏移对所有内核符号都一样，于是能推出整个基址",
            "基址已知后，任意内核函数的运行地址都能算出来",
        ],
    },
    # ── KR03 内核内存原语 ──
    "a_kernel_rw": {
        "title": "内核任意读写：三条常见路径",
        "sub": "/dev/mem、/proc/kcore、以及通过对象越界读写",
        "delay": 860,
        "note": "拿到任意读写不等于拿到 root；还要过 SELinux、权限与完整性校验。",
        "cards": [
            ("/dev/mem", "直接映射物理内存，常被禁用"),
            ("/proc/kcore", "以 ELF 形式暴露内核虚拟内存"),
            ("越界读写", "通过对象溢出读改相邻内存"),
            ("定位目标", "先找到 task_struct 或 cred"),
            ("修改并验证", "改完确认权限与行为"),
        ],
        "labels": [
            "/dev/mem 把物理内存映射出来，很多设备上默认不可用",
            "/proc/kcore 以 ELF 形式暴露内核虚拟内存，读取受权限约束",
            "通过对象越界读写，把相邻的内存当数据来读或改",
            "先用泄露的地址定位 task_struct 或 cred 结构",
            "改完要验证：权限是否真的变了，是否触发校验或崩溃",
        ],
    },
    "a_msg_msg": {
        "title": "msg_msg 堆布局：越界读是怎么读到别人的数据",
        "sub": "消息头 + 消息体连续分配 → 溢出长度 → 读到相邻对象",
        "delay": 860,
        "note": "堆利用的关键是「布局」：谁能和谁挨着，决定了溢出能读到什么。",
        "cards": [
            ("消息队列", "msgsnd 分配一个 msg_msg"),
            ("头部字段", "m_list、m_type、m_ts、next"),
            ("消息体", "紧跟头部，长度可控"),
            ("越界读", "改 m_ts 就能多读一截"),
            ("信息泄露", "读到相邻对象里的指针"),
        ],
        "labels": [
            "msgsnd 会为每条消息分配一个 msg_msg 结构",
            "结构头部有链表指针、类型、长度与 next 指针",
            "消息体紧跟在头部后面，长度由发送方控制",
            "如果能改掉长度字段，读消息时就会多读一截",
            "多读出来的部分落在相邻对象上，泄露里面的指针",
        ],
    },
    # ── KR04 内核漏洞利用 ──
    "a_uaf_chain": {
        "title": "UAF 利用链：释放之后怎么重新占住",
        "sub": "释放对象 → 用同类对象占位 → 触发回调 → 拿到控制流",
        "delay": 860,
        "note": "UAF 的本质是「还拿着指针」；利用的本质是「让这块内存变成你想要的样子」。",
        "cards": [
            ("触发释放", "对象被 free，指针还留着"),
            ("占位", "分配同尺寸对象，复用这块内存"),
            ("改写内容", "把回调函数指针换成目标"),
            ("触发回调", "让内核再调用一次那个指针"),
            ("提权 / 逃逸", "跳到 gadget 或伪造对象"),
        ],
        "labels": [
            "某个对象被释放，但还有地方保存着指向它的指针",
            "用同样大小的对象去分配，复用刚释放的那块内存",
            "往这块内存里写内容，把函数指针改成想要的值",
            "触发一次对旧指针的调用，内核跳到被改写的地址",
            "落到 gadget 或伪造的对象上，完成提权或逃逸",
        ],
    },
    "a_pipe_buffer": {
        "title": "pipe_buffer 覆盖：一块页引用能做什么",
        "sub": "pipe_buffer 描述页与偏移 → 改 flags → 释放或写脏页",
        "delay": 860,
        "note": "这类原语的威力在于「页」而不是「字节」：能改到页表，就能改一切。",
        "cards": [
            ("pipe_buffer", "page、offset、len、ops、flags"),
            ("写坏 flags", "把 PIPE_BUF_FLAG_CAN_MERGE 打开"),
            ("向只读页写", "往文件页里写数据"),
            ("改页表", "把物理页映射成可写"),
            ("完成改写", "覆写只读文件或内核数据"),
        ],
        "labels": [
            "每个 pipe_buffer 记录一段页、偏移、长度、操作表与标志位",
            "如果能改掉 flags，把可合并标志打开",
            "接下来向管道写数据，就会写进那块只读的文件页",
            "页表页如果能被改，就能把任意物理页映射成可写",
            "最后覆写只读文件或内核数据，完成提权或持久化",
        ],
    },
    # ── KR05 内核加固与对抗 ──
    "a_pac_bti": {
        "title": "PAC 与 BTI：指针认证与跳转目标校验",
        "sub": "PAC 在指针里塞签名，BTI 限制可以跳到哪些指令",
        "delay": 860,
        "note": "PAC 防的是「乱跳」，BTI 防的是「跳到中间」；两者一起把控制流劫持的成本抬高。",
        "cards": [
            ("PAC 签名", "用密钥给返回地址签名"),
            ("PAC 校验", "ret 前验证签名，不匹配就崩"),
            ("BTI 落点", "间接跳转只能落在 bti 指令上"),
            ("对 hook 的影响", "改写指令要处理认证与落点"),
            ("绕过思路", "找未签名指针或直接改数据"),
        ],
        "labels": [
            "PAC 用密钥对返回地址做签名，把签名塞进指针高位",
            "函数返回前验证签名，不匹配就触发异常",
            "BTI 要求间接跳转的目标必须以 bti 指令开头",
            "改指令做 hook 时要同时处理签名与落点，否则直接崩",
            "绕过通常不是硬碰，而是找没被签名的指针或直接改数据",
        ],
    },
    "a_seccomp": {
        "title": "seccomp 过滤：系统调用是怎么被拦下来的",
        "sub": "每个线程挂一个 BPF 程序 → 每次 syscall 先过它 → 允许/拒绝/杀死",
        "delay": 860,
        "note": "seccomp 不是权限系统，它是「白名单」：不在名单里的调用直接失败。",
        "cards": [
            ("挂载过滤器", "prctl 或 seccomp() 安装 BPF"),
            ("syscall 进入", "进入内核先跑 BPF"),
            ("匹配规则", "按调用号与参数判断"),
            ("动作", "ALLOW / ERRNO / KILL"),
            ("影响分析", "被拦的调用会返回 EPERM"),
        ],
        "labels": [
            "线程用 prctl 或 seccomp() 安装一段 BPF 过滤器",
            "每次进入系统调用，内核先执行这段 BPF",
            "BPF 按调用号与参数匹配规则",
            "返回动作：允许、返回错误码，或直接杀死进程",
            "被拦的调用会返回 EPERM，表现为「功能突然不可用」",
        ],
    },
    # ── R01 AOSP 构建 ──
    "a_aosp_build": {
        "title": "AOSP 构建：一条命令背后的流水线",
        "sub": "lunch → soong 生成 ninja → 编译 → 打包镜像",
        "delay": 860,
        "note": "第一次编要几小时，增量编只要几分钟；瓶颈通常在链接与镜像打包。",
        "cards": [
            ("repo sync", "拉齐所有 git 仓库"),
            ("lunch", "选 product 与 build variant"),
            ("soong", "把 Android.bp 变成 ninja 规则"),
            ("ninja", "并行编译与链接"),
            ("打包", "生成 system/vendor/boot 等镜像"),
        ],
        "labels": [
            "repo sync 把几百个 git 仓库同步到本地源码树",
            "lunch 选择产品与构建变体：user、userdebug 或 eng",
            "Soong 读取 Android.bp，生成 ninja 构建规则",
            "ninja 按依赖并行编译、链接，产出目标文件",
            "最后打包成 system.img、vendor.img、boot.img 等镜像",
        ],
    },
    "a_soong": {
        "title": "Soong 与 Blueprint：模块是怎么被描述的",
        "sub": "Android.bp 声明模块 → 生成 ninja → 产物进入镜像",
        "delay": 860,
        "note": "想往系统里加东西，先学会写 Android.bp；它决定了模块编成什么、装到哪里。",
        "cards": [
            ("cc_binary", "编译一个可执行文件"),
            ("cc_library", "编译静态库或动态库"),
            ("android_app", "编译 APK，可带 srcs 与 resource"),
            ("install 路径", "决定产物进 system 还是 vendor"),
            ("依赖", "static_libs、shared_libs、srcs"),
        ],
        "labels": [
            "cc_binary 声明一个可执行文件，写清 srcs 与依赖",
            "cc_library 声明静态库或动态库，供其他模块链接",
            "android_app 声明一个 APK，指定源码与资源目录",
            "install 相关属性决定产物装进 system 还是 vendor 分区",
            "static_libs、shared_libs、srcs 这些依赖决定链接顺序与产物",
        ],
    },
    # ── R02 Device Tree / Vendor ──
    "a_device_tree": {
        "title": "Device Tree 与 Vendor：让一台机器能被编出来",
        "sub": "device tree 描述硬件 → vendor blobs 提供闭源库 → 两者一起被加载",
        "delay": 860,
        "note": "移植 ROM 的第一步不是改代码，而是把这两样凑齐、能过编译。",
        "cards": [
            ("设备树", "内存、中断、引脚、外设节点"),
            ("BoardConfig", "分区大小、内核、AVB 参数"),
            ("Vendor blobs", "从原厂包提取的闭源 so"),
            ("init 脚本", "启动时挂载与配置"),
            ("编译验证", "product 能 lunch 通过"),
        ],
        "labels": [
            "设备树描述内存、中断、引脚与外设节点，内核按它初始化硬件",
            "BoardConfig.mk 定义分区大小、内核路径与 AVB 参数",
            "从原厂包提取 vendor blobs：闭源的 so 与固件",
            "init 脚本在启动时挂载分区、设置属性、拉起服务",
            "最后能 lunch 通过并编出完整镜像，移植才算起步",
        ],
    },
    "a_vendor_blobs": {
        "title": "提取 Vendor Blobs：从原厂包里把闭源部分挖出来",
        "sub": "解包原厂镜像 → 找 so 与固件 → 写 vendor.mk → 补齐依赖",
        "delay": 860,
        "note": "漏掉一个 so 或权限不对，开机就会卡在某个服务上。",
        "cards": [
            ("解包", "展开 system/vendor 镜像"),
            ("筛选", "挑出闭源 so 与固件"),
            ("写 makefile", "声明模块名与安装路径"),
            ("补依赖", "缺的库从别处找或自己编"),
            ("验证", "检查 init 与 SELinux 标签"),
        ],
        "labels": [
            "把原厂的 system.img、vendor.img 解开，得到文件树",
            "筛选出闭源的 so、固件与配置文件",
            "写 vendor.mk，为每个文件声明模块名与安装路径",
            "补齐依赖：缺的库要么从别处取，要么自己编一份",
            "验证 init 脚本与 SELinux 标签，确保开机时能被加载",
        ],
    },
    # ── R03 内核编译 / GKI ──
    "a_gki": {
        "title": "GKI 与 vendor 模块：内核被拆成了两部分",
        "sub": "通用内核镜像 + 厂商模块，接口靠 symbol list 对齐",
        "delay": 860,
        "note": "GKI 让内核与设备解耦：内核通用，厂商只提供模块与设备树。",
        "cards": [
            ("GKI 内核", "通用内核镜像，所有设备共用"),
            ("vendor 模块", "厂商驱动编成 .ko"),
            ("符号列表", "内核导出哪些符号给模块"),
            ("ABI 检查", "确保模块与内核接口一致"),
            ("boot 加载", "内核启动时加载 vendor 模块"),
        ],
        "labels": [
            "GKI 内核是通用镜像，同一版本可给多台设备使用",
            "厂商把驱动编成 .ko 模块，放在 vendor 分区",
            "内核通过符号列表决定哪些函数可以被模块调用",
            "ABI 检查确保模块引用的符号与内核导出的接口一致",
            "内核启动时按 modules.load 加载 vendor 模块",
        ],
    },
    "a_bootimg_pack": {
        "title": "boot.img 打包：改完内核怎么重新装回去",
        "sub": "vmlinux → Image → 与 ramdisk、dtb 一起按头打包 → 刷入",
        "delay": 860,
        "note": "打包参数必须与原来一致，否则设备会拒绝启动或直接变砖。",
        "cards": [
            ("编译内核", "得到 vmlinux，再压成 Image"),
            ("准备 ramdisk", "用原厂或自制的 init 与脚本"),
            ("拼 dtb", "设备树要与硬件匹配"),
            ("按头打包", "大小、地址、命令行对齐"),
            ("刷入验证", "fastboot 或 Odin 刷入后看日志"),
        ],
        "labels": [
            "编译内核得到 vmlinux，再按平台要求生成 Image",
            "准备 ramdisk：用原厂的，或自己改过的 init 与脚本",
            "拼接 dtb 设备树，确保与目标硬件匹配",
            "按 boot header 打包：各段大小、加载地址、命令行必须对齐",
            "用 fastboot 或 Odin 刷入，重启后看内核日志确认启动",
        ],
    },
    # ── R04 AVB 与签名 ──
    "a_avb": {
        "title": "AVB 校验链：设备为什么只认签过名的镜像",
        "sub": "vbmeta 存哈希与签名 → boot 时逐级校验 → 不通过就拒绝启动",
        "delay": 860,
        "note": "改镜像不难，难的是让 vbmeta 里的签名与哈希对得上。",
        "cards": [
            ("vbmeta", "记录各分区哈希与描述符"),
            ("签名", "用发布密钥对 vbmeta 签名"),
            ("boot 校验", "读取分区，算哈希"),
            ("比对", "与 vbmeta 记录的值比较"),
            ("结果", "通过继续启动，不通过停机"),
        ],
        "labels": [
            "vbmeta 分区记录各分区哈希、大小与描述符",
            "发布方用私钥对 vbmeta 签名，公钥内置在设备里",
            "开机时读入分区，计算其哈希",
            "把算出的哈希与 vbmeta 里记录的值比较",
            "匹配则继续启动；不匹配就停住，进入恢复或直接报错",
        ],
    },
    "a_vbmeta": {
        "title": "vbmeta 与 dm-verity：运行时也要验",
        "sub": "启动时校验一次，运行时按块校验；改一块数据就露馅",
        "delay": 860,
        "note": "dm-verity 是「按块哈希」：读哪块验哪块，所以运行时改文件会被发现。",
        "cards": [
            ("哈希树", "每块数据的哈希逐层汇总"),
            ("根哈希", "树根写进 vbmeta"),
            ("挂载", "dm-verity 设备挂成只读"),
            ("按块读", "每次读块都验哈希"),
            ("发现篡改", "校验失败，I/O 报错"),
        ],
        "labels": [
            "每块数据的哈希逐层汇总成一棵哈希树",
            "树的根哈希写进 vbmeta，作为信任起点",
            "dm-verity 把分区挂成只读设备",
            "每次读一个块，就按树校验一次它的哈希",
            "对不上就返回 I/O 错误，篡改当场暴露",
        ],
    },
    # ── R05 定制 / OTA ──
    "a_system_custom": {
        "title": "系统镜像定制：改哪些地方最安全",
        "sub": "分区布局 → 改文件 → 重新打包 → 刷入验证",
        "delay": 860,
        "note": "先改「不改签名也能生效」的部分（如 vendor、data），再碰系统分区。",
        "cards": [
            ("分区布局", "system/vendor/product/odm"),
            ("改文件", "替换 APK、so、脚本"),
            ("SELinux 标签", "file_contexts 要跟着改"),
            ("重新打包", "按原分区大小与格式"),
            ("验证", "开机、服务、日志"),
        ],
        "labels": [
            "先看分区布局：system、vendor、product、odm 各管什么",
            "替换 APK、so、脚本或配置文件",
            "文件改了，SELinux 标签也要跟着改，否则服务起不来",
            "按原分区的大小与文件系统格式重新打包",
            "刷入后验证：能否开机、服务是否正常、日志有没有报错",
        ],
    },
    "a_ota": {
        "title": "OTA 与回滚：把改好的系统安全送上去",
        "sub": "生成差分包 → 校验签名 → 写入 → 失败回滚",
        "delay": 860,
        "note": "OTA 的核心是「可回滚」：写坏了要能回到上一个能用的状态。",
        "cards": [
            ("打包", "生成 full 或 incremental 包"),
            ("签名", "用发布密钥签名"),
            ("校验", "设备端验签与版本"),
            ("写入", "写入非活动槽位"),
            ("回滚", "启动失败就切回旧槽"),
        ],
        "labels": [
            "生成 OTA 包：完整包，或基于旧版本的差分包",
            "用发布密钥给包签名，设备端用公钥验签",
            "设备端检查签名与版本是否匹配",
            "把新系统写入非活动的 A/B 槽位",
            "新槽启动失败时，自动切回旧槽，保证还能开机",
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
