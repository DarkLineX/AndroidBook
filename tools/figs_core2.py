# -*- coding: utf-8 -*-
"""核心原理图：f02–f07（APatch / TEE / 检测矩阵 / App 启动 / linker / ptrace）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import Fig, CARD, WHITE, INK, LINE, BAND, MUTED


def f02():
    f = Fig('APatch：patch 一个 boot.img 为什么就能拿到 root',
            '核心不是“改内核源码”，而是“往内核里塞进一段能被合法调用的代码”')
    f.section(36, 122, 'boot.img 的组成（简化）')
    parts = [
        ('boot header', 'magic / 版本 / 各段大小 / 命令行'),
        ('kernel', '压缩的 Image（gzip / lz4）'),
        ('ramdisk', 'cpio.gz，init 与 rc 文件所在'),
        ('second / dtb', '部分机型存在，传递硬件描述'),
        ('AVB footer', '64 字节：只存 vbmeta 的偏移与大小'),
    ]
    y = 156
    for i, (t, d) in enumerate(parts):
        f.card(36, y, 440, 66, t, d, accent=LINE, bg=WHITE, sw=1)
        y += 78
    f.box(36, y + 6, 440, 66, fill='#f7f7f7', stroke='#444444', sw=1.2, r=8)
    f.text(52, y + 14, '改动后 AVB 必然失败 → 必须同时处理 vbmeta（禁用校验或重签）。', 13.5, fill='#222222')

    steps = [
        ('1. 解包', 'magiskboot unpack boot.img，得到 kernel / ramdisk'),
        ('2. 打桩', '在 kernel 里定位稳定调用点，写入跳转或预留 hook 槽'),
        ('3. 装 KPM', '把 .kpm（ELF 内核模块）通过自己的 loader 加载'),
        ('4. 提权', '改写当前进程 cred → uid=0，进入 su 域'),
    ]
    y2 = 156
    for t, d in steps:
        f.card(500, y2, 268, 104, t, d, accent=INK if t.endswith('桩') else LINE,
               bg=WHITE, sw=1.4 if t.endswith('桩') else 1)
        y2 += 118

    f.section(796, 122, '与 Magisk 对比')
    f.table(796, 152, [62, 96, 96], ['维度', 'Magisk', 'APatch'], [
        ['位置', 'ramdisk', 'kernel'],
        ['方式', 'magiskd', 'KPM'],
        ['策略', '改 policy', '内核放行'],
        ['痕迹', '进程 · mount', '内核内存'],
    ])
    f.box(796, 300, 254, 84, fill='#fafafa', stroke=LINE, sw=1, r=8)
    f.text(812, 310, '用户态 root 靠“骗”，', 13.5, fill='#333333')
    f.text(812, 334, '内核态 root 靠“本来就是”。', 13.5, fill='#333333')
    f.save('f02_apatch')


def f03():
    f = Fig('硬件证明：从 TEE 到 Google 三绿',
            '三绿不是“root 检测通过”，而是“密钥证明链闭合”')
    f.section(36, 122, '信任链：越往下越不可伪造')
    chain = [
        ('Google 服务器', '校验证书链与 attestation 扩展'),
        ('Key Attestation 证书', '含 verifiedBootState / deviceLocked / osVersion'),
        ('Keystore / Keymaster', '由 TEE 内的 TA 执行密钥操作，私钥不可导出'),
        ('TEE (TrustZone)', '独立安全世界，独立内存与执行环境'),
        ('硬件根（eFuse）', '一次性烧写，物理不可更改'),
    ]
    y = 156
    for i, (t, d) in enumerate(chain):
        f.card(36, y, 500, 70, t, d, accent=INK if i in (0, 4) else LINE,
               bg=WHITE if i % 2 == 0 else CARD, sw=1.5 if i in (0, 4) else 1)
        if i < len(chain) - 1:
            f.arrow(286, y + 70, 286, y + 86)
        y += 86

    f.section(576, 122, '三绿 = 三个相互独立的判定')
    checks = [
        ('① BASIC_INTEGRITY', '设备通过 CTS 兼容性测试'),
        ('② DEVICE_INTEGRITY', '设备指纹未被篡改（机型、厂商、build 号）'),
        ('③ STRONG_INTEGRITY', '硬件级证明：verifiedBootState=GREEN 且 deviceLocked=true'),
    ]
    y2 = 152
    for t, d in checks:
        f.card(576, y2, 468, 92, t, d, accent=INK, bg=WHITE, sw=1.4)
        y2 += 104
    f.box(576, y2 + 4, 468, 132, fill='#fafafa', stroke=LINE, sw=1, r=8)
    lines = [
        'Tricky Store 并不“伪造 TEE”，而是接管 keystore 的证书返回路径：',
        '把真实生成的证明换成一组与目标设备指纹一致的合规证书链，',
        '并配合拦截 boot 状态读取，让上层同时看到 GREEN + locked。',
        '检测方于是转向“证书内容与运行时状态是否自相矛盾”的差分。',
    ]
    cy = y2 + 14
    for ln in lines:
        f.text(592, cy, ln, 13, fill='#333333')
        cy += 24
    f.save('f03_tee')


def f04():
    f = Fig('root 检测的分层矩阵：检测方到底在看什么',
            '所有检测 = 在某一层找到“不该存在的差异”，再交叉验证')
    cols = [
        ('应用层', '· su / which busybox\n· 包名与 Activity 可见\n· 开发者选项开关'),
        ('Java / ART 层', '· ClassLoader 数量\n· 方法是否被改 native\n· 栈帧调用者异常'),
        ('Native 层', '· maps 异常段\n· so 列表与 linker\n· 函数头字节比对'),
        ('系统服务层', '· Binder 服务表\n· PackageManager 查询\n· ro.* 属性集合'),
        ('内核层', '· task cred 与 caps\n· mount 视图\n· 内核符号与模块'),
        ('硬件层', '· TEE 证明与证书\n· eFuse 熔断状态\n· AVB 校验结果'),
    ]
    w = 158
    gap = 10
    x = 36
    for i, (head, body) in enumerate(cols):
        f.box(x, 128, w, 44, fill='#efefef', stroke=LINE, sw=1, r=8)
        f.text(x + 12, 138, head, 14, bold=True, fill=INK)
        cy = 186
        for ln in body.split('\n'):
            f.text(x + 12, cy, ln, 12.5, fill='#333333')
            cy += 34
        f.box(x, 128, w, 236, fill='none', stroke=LINE, sw=1, r=8)
        x += w + gap

    cards = [
        ('单点不可信', '任何单一信号都能被伪造，所以要“看信号之间是否矛盾”。'),
        ('差分优于特征', '特征会被改，关系很难改：数量、时序、布局、高水位。'),
        ('先排除自污染', '检测代码自己会加载 so、开 FD、建线程，先测基线。'),
    ]
    y = 392
    for i, (t, d) in enumerate(cards):
        f.card(36 + i * 344, y, 328, 94, t, d, accent=INK, bg=WHITE, sw=1.3)
    f.band(510, '实战用法：把这张矩阵抄成检查表。每拿到一个新样本，逐层打勾——'
                '“查过且正常”“查过且异常”“还没查”。混淆与遗漏，往往就藏在那几个空格里。')
    f.save('f04_matrix')


def f05():
    f = Fig('App 启动：从 zygote fork 到 Activity 可见',
            '理解了这条时序，Java Hook 的注入点就全部暴露出来了')
    f.seq(['zygote', 'system_server', 'ActivityThread', '主线程'], [
        (0, 1, 'socket 收到 AMS 请求'),
        (1, 0, 'startProcessLocked(uid, gids, selinfo)'),
        (0, 0, 'fork() → 继承预加载的 framework'),
        (0, 2, 'handleChildProc → RuntimeInit'),
        (2, 2, 'main() → Looper.prepareMainLooper'),
        (2, 1, 'attachApplication(mAppThread)'),
        (1, 2, 'bindApplication → makeApplication'),
        (2, 3, 'scheduleLaunchActivity → onCreate'),
    ])
    f.band(f.maxy + 14, 'Hook 时机速查：拦 Application 创建 → bindApplication；'
                        '拦类加载 → LoadedApk.getClassLoader；拦 Activity 跳转 → Instrumentation.execStartActivity。')
    f.save('f05_app_launch')


def f06():
    f = Fig('linker：一次 dlopen 到底做了什么',
            'so 的生命周期 = 映射 → 重定位 → init_array → JNI_OnLoad')
    steps = [
        ('dlopen("libx.so")', '查 solist 缓存；未命中则打开文件、读 ELF 头'),
        ('mmap 各 PT_LOAD', '按 p_offset / p_vaddr / p_memsz 建立映射'),
        ('解析 DT_NEEDED', '递归加载 libc、liblog 等依赖并排序'),
        ('重定位', 'R_AARCH64_RELATIVE / GLOB_DAT / JUMP_SLOT'),
        ('init_array', '按优先级执行构造函数（so 初始化）'),
        ('JNI_OnLoad', '注册 native 方法，返回 JNI 版本号'),
    ]
    y = 130
    for t, d in steps:
        f.card(36, y, 508, 68, t, d, accent=INK if t in ('重定位', 'init_array') else LINE,
               bg=WHITE if t not in ('重定位', 'init_array') else CARD, sw=1.3)
        if t != 'JNI_OnLoad':
            f.arrow(290, y + 68, 290, y + 82)
        y += 82

    f.section(576, 118, 'linker_soinfo.h（节选）')
    f.code(576, 146, 468, [
        'struct soinfo {',
        '    const char* soname;',
        '    uintptr_t   base;    // 加载基址',
        '    size_t      size;',
        '    ElfW(Phdr)* phdr;',
        '    soinfo*     next;    // solist',
        '};',
    ])
    f.box(576, 330, 468, 92, fill='#fafafa', stroke=LINE, sw=1, r=8)
    f.text(592, 340, '检测视角：注入的 so 常常在 solist 里“有名字没爹”，', 13, fill='#333333')
    f.text(592, 364, '或落在匿名段。L06 讲怎么把账本做平。', 13, fill='#333333')
    f.box(576, 436, 468, 72, fill='#fafafa', stroke=LINE, sw=1, r=8)
    f.text(592, 446, '加固视角：自定义 linker（F09）自己维护一本账，', 13, fill='#333333')
    f.text(592, 470, 'agent 完全进 solist。', 13, fill='#333333')
    f.band(660, '顺序不能乱：映射先于重定位，重定位先于 init_array，init_array 先于 JNI_OnLoad。')
    f.save('f06_linker')


def f07():
    f = Fig('ptrace 注入：把 so 塞进别人的进程',
            '合法性来自“同 uid + Yama 等级”，痕迹来自“谁在当 tracer”')
    f.seq(['注入器', '内核 ptrace', '目标进程'], [
        (0, 1, 'PTRACE_ATTACH → 目标进入 T (stopped)'),
        (1, 2, '保存寄存器现场，等待 tracer 读写'),
        (0, 2, 'PTRACE_GETREGS 读 PC / SP'),
        (0, 2, '远程 mmap + POKEDATA 写入 shellcode 与 so 路径'),
        (0, 2, 'SETREGS 跳 dlopen，稍后恢复现场'),
        (2, 1, '命中断点 → SIGTRAP 交回 tracer'),
        (0, 1, 'PTRACE_DETACH，抹掉停靠痕迹'),
    ])
    f.band(f.maxy + 14, '检测点：/proc/<pid>/status 的 TracerPid≠0、State=T、maps 新增匿名可执行段、'
                        '线程数突变、dlopen 后 solist 多出无名项。顺序永远是：先看得见，再能判断，最后才谈隐藏。')
    f.save('f07_ptrace')


if __name__ == '__main__':
    f02(); f03(); f04(); f05(); f06(); f07()