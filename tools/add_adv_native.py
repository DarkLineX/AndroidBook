# -*- coding: utf-8 -*-
"""新增：Native / ELF 与反编译工具链（8 讲）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from advlib import P, UL, OL, TBL, CODE, NOTE, PLAIN, FLOW, chapter

H = 'https://darklinex.github.io/AndroidBook/'

# ── NE01 ─────────────────────────────────────────────
chapter(
    "ne01-elf.html", "NE01", "ELF 文件结构：段、节、符号与重定位",
    "从文件头到重定位表，建立 so 的静态结构模型",
    '一个 Android so 不是“二进制黑盒”，而是一份有严格布局的 ELF 文件：文件头告诉系统怎么加载，程序头描述运行时映射哪些段，节表与符号表服务于链接和调试。逆 so 之前先把这层结构看懂，后面看 linker、Hook 和 dump 才不会迷路。',
    '把 so 想成一份搬家清单：程序头是“哪些箱子必须搬到内存、搬到哪”，节表是“箱子里分类标签”，符号和重定位是“哪些地址到了新家要重新填”。',
    [
        ("先分清节与段", [
            P('ELF 里有两种“分区”视角：<strong>节（section）</strong>偏链接与调试，例如 <code>.text</code>、<code>.data</code>、<code>.symtab</code>；<strong>段（segment）</strong>偏运行时加载，由程序头表描述，例如 <code>PT_LOAD</code>、<code>PT_DYNAMIC</code>、<code>PT_INTERP</code>。ld.so 只看程序头和动态段，不看节表；IDA、Ghidra 和 readelf 则依赖节表与符号做展示。'),
            P('这解释了一个常见现象：有些加固 so 被抹掉了节表头，但 App 仍能正常运行，因为动态链接器并不需要它。逆向前先确认自己看到的是文件视图还是内存视图。'),
            NOTE('判断一个 so 是否被“动过”：节表缺失、节名异常、可执行段与文件大小不一致、入口点落在非常规位置，都是信号。'),
        ]),
        ("ELF 头与程序头", [
            P('用 <code>readelf -h</code> 看文件头，重点关注 <code>Class</code>（ELF32/ELF64）、<code>Machine</code>（AArch64/ARM）、<code>Type</code>（DYN 共享库）、<code>Entry point</code> 和程序头数量。Android 的 so 大多是 <code>ET_DYN</code>，也就是位置无关的共享对象。'),
            CODE('常用查看命令', '''readelf -h libtarget.so
readelf -lW libtarget.so
readelf -SW libtarget.so
readelf -dW libtarget.so'''),
            TBL(['程序头类型', '作用', '逆向时关注什么'], [
                ['PT_LOAD', '把文件区间映射进内存', '权限 R/W/X、偏移、vaddr、memsz 与 filesz 差异'],
                ['PT_DYNAMIC', '指向动态段', '依赖库、符号表、重定位、init_array'],
                ['PT_NOTE', '厂商/构建备注', 'Build ID、ABI 标记、加固痕迹'],
                ['PT_TLS', '线程局部存储', 'TLS 变量与线程相关逻辑'],
            ]),
        ]),
        ("节、符号表与字符串表", [
            P('<code>.dynsym</code> 是运行时动态符号表，<code>.symtab</code> 是链接期符号表（经常被 strip）。每个符号都指向 <code>.dynstr</code> 里的名字，未导出的内部函数在 strip 后往往连名字都没有，只剩地址。'),
            P('定位入口时优先找三类符号：<code>JNI_OnLoad</code>、<code>Java_包名_类名_方法名</code>，以及 C++ 的导出包装函数。找不到名字时，从 <code>.init_array</code>、<code>JNI_OnLoad</code> 的交叉引用和字符串引用倒推。'),
            CODE('符号查看', '''readelf -sW libtarget.so | head -40
nm -D --defined-only libtarget.so
objdump -T libtarget.so'''),
        ]),
        ("重定位：地址是怎么被填回去的", [
            P('so 被映射到内存时并不在固定地址，所有绝对地址都需要修正，这就是重定位。AArch64 上常见类型：<code>R_AARCH64_RELATIVE</code> 用于基址加偏移，<code>R_AARCH64_GLOB_DAT</code> 用于全局变量/函数地址，<code>R_AARCH64_JUMP_SLOT</code> 用于 PLT 跳转槽。'),
            P('看 <code>readelf -rW</code> 时把每个重定位理解成“在 offset 处写入 symbol + addend 的结果”。很多壳或混淆会在运行时解密后手动补重定位，若重定位表被破坏，静态反汇编会出现大量指向 0 或错误地址的调用。'),
            CODE('查看重定位', '''readelf -rW libtarget.so | head -40'''),
        ]),
        ("动态段：依赖、初始化与导出", [
            P('<code>readelf -d</code> 里的 <code>NEEDED</code> 列出依赖库，<code>SONAME</code> 是本库名字，<code>RUNPATH/RPATH</code> 影响搜索路径，<code>INIT_ARRAY</code>/<code>INIT_ARSIZE</code> 指向构造数组，<code>INIT</code>/<code>FINI</code> 是旧式入口。<code>DT_FLAGS</code> 里的 BIND_NOW 决定是否立即绑定 PLT 槽位。'),
            P('Android 还有 <code>DT_ANDROID_REL</code>/<code>DT_ANDROID_RELA</code>（APS2 压缩重定位格式）和 <code>DT_ANDROID_RELR</code>。较新的系统与 NDK 构建默认使用打包重定位，readelf 旧版本可能显示不完整，分析时注意工具版本。'),
        ]),
        ("加固与混淆下的异常特征", [
            UL([
                '<strong>节表被清空</strong>：<code>readelf -S</code> 报错或只剩少数节，但 <code>readelf -l</code> 仍能列出 PT_LOAD。',
                '<strong>段权限异常</strong>：可写又可执行（W+X）的段，常见于自修改代码或壳。',
                '<strong>入口与调用异常</strong>：<code>.init_array</code> 指向 decrypt stub，或者 JNI_OnLoad 先跳到一段没有符号的代码。',
                '<strong>大小异常</strong>：文件中某个段 filesz 很小，但 memsz 很大，说明运行时可能解压或解密到 BSS 区。',
                '<strong>重定位异常</strong>：<code>.rela.plt</code> 缺失但存在大量 PLT 调用，或重定位目标落在可写数据区。',
            ]),
        ]),
        ("最小 ELF 解析脚本", [
            P('逆向前用十几行 pyelftools 就能批量统计 so 的段、节、符号和依赖，比挨个打开 GUI 更适合样本筛选。下面脚本输出基础信息，便于在批量分析时打标签。'),
            CODE('elf_summary.py', '''from elftools.elf.elffile import ELFFile

def summarize(path):
    with open(path, "rb") as f:
        elf = ELFFile(f)
        print("class", elf.elfclass, "machine", elf.header.e_machine)
        for seg in elf.iter_segments():
            if seg["p_type"] == "PT_LOAD":
                print("LOAD", hex(seg["p_vaddr"]), hex(seg["p_memsz"]), seg["p_flags"])
        dyn = elf.get_section_by_name(".dynamic")
        if dyn:
            for tag in dyn.iter_tags():
                if tag.entry.d_tag in ("DT_NEEDED", "DT_SONAME"):
                    print(tag.entry.d_tag, tag.needed)
        symtab = elf.get_section_by_name(".dynsym")
        if symtab:
            names = [s.name for s in symtab.iter_symbols() if s.name]
            print("exports", names[:20])'''),
        ]),
    ],
    [
        '节和段有什么区别？为什么删掉节表 so 还能运行？',
        'PT_LOAD 的 filesz 与 memsz 不相等通常意味着什么？',
        'R_AARCH64_RELATIVE 与 R_AARCH64_JUMP_SLOT 分别解决什么问题？',
        '如何快速判断一个 so 是否被加固或混淆过？',
        'strip 掉 .symtab 后，还有哪些途径定位内部函数？',
    ],
    '逆 so 的第一课是分清“文件视图”和“内存视图”：程序头决定加载，节表服务分析，重定位和动态段决定运行时行为。看到异常段权限、缺失节表或异常重定位时，先怀疑壳与混淆，再决定静态还是动态路线。',
    ("ne01_elf_map", "ELF 加载与分析的观察顺序", "文件头 → 段 → 节/符号 → 重定位 → 动态段 → 选择静态或动态路线",
     ["readelf -h/-l 确认架构、类型与 PT_LOAD 权限", "检查节表、.dynsym 与字符串寻找入口线索", "查看重定位与动态段，确认 PLT/GOT 和 init_array", "结合 JNI_OnLoad、字符串交叉引用定位关键函数", "发现节表缺失或 W+X 段时转入动态验证"])
)

# ── NE02 ─────────────────────────────────────────────
chapter(
    "ne02-linker.html", "NE02", "动态链接：linker、PLT/GOT 与 init_array",
    "从 exec 到 JNI_OnLoad，看清 so 是怎么被装起来的",
    '第一篇的 linker 章节回答了“启动时发生了什么”，这一讲把镜头拉近：linker 如何解析依赖、分配地址、处理重定位、调用 init_array，以及 PLT/GOT 和命名空间如何影响 Hook 与调试。',
    'linker 像搬家公司的调度员：先按清单找齐家具（依赖库），再安排房间（地址空间），最后把需要接线的电器（重定位）逐个接好，最后才让主人进门（init_array / JNI_OnLoad）。',
    [
        ("从映射到 soinfo", [
            P('linker 为每个已加载 so 维护一个 <code>soinfo</code> 结构，记录加载基址、程序头、动态段、符号表、重定位表、依赖列表和 init 状态。Android 的 bionic linker 与 glibc ld.so 实现不同，但概念一致：先按名字解析依赖，再递归加载，全部就绪后按依赖顺序执行初始化。'),
            P('加载基址（load bias）是理解一切地址的钥匙：文件里的虚拟地址 vaddr 加上 base，才是运行时地址。Frida 里 <code>Module.findBaseAddress("libx.so")</code>、IDA 的 rebase 都是这个偏移。'),
        ]),
        ("依赖解析与搜索路径", [
            P('动态段中的 <code>NEEDED</code> 是直接依赖；linker 按搜索路径找库，Android 上包括 App 的 native 库目录、系统库目录、vendor 目录和 <code>classloader-namespace</code> 提供的路径。API 23 之后引入命名空间隔离：普通 App 只能看到白名单系统库和自己目录下的库，避免乱加载私有库。'),
            UL([
                '<strong>DT_RUNPATH / DT_RPATH</strong>：库自身声明的搜索路径，会影响依赖解析顺序。',
                '<strong>DT_SONAME</strong>：库的正式名字，依赖方按这个名字找，不是按文件名。',
                '<strong>ClassLoader namespace</strong>：不同 ClassLoader 有不同命名空间，常导致 dlopen 失败或同一 so 被加载两份。',
                '<strong>LD_LIBRARY_PATH</strong>：调试时可临时指定路径，但在 Android 上受 linker 配置和权限限制。',
            ]),
        ]),
        ("PLT/GOT：延迟绑定的机关", [
            P('位置无关代码不能把外部函数地址写死，于是编译器生成 PLT 桩：调用先跳到 PLT，PLT 通过 GOT 槽位取真实地址。首次调用时 GOT 槽仍指向解析桩，由 linker 找到符号并回填，这就是延迟绑定（lazy binding）。'),
            P('Android 较新版本和 RELRO 构建默认启用立即绑定（BIND_NOW），启动时就把 GOT 全部填好。Hook 导入函数有两种思路：改 GOT 槽（对已绑定调用有效）或改 PLT 桩；但 RELRO 保护会让 GOT 只读，需要先改内存权限，且容易被完整性检测发现。'),
            CODE('观察 PLT/GOT 的常用方法', '''# 静态看 PLT 调用与重定位
objdump -d libtarget.so | grep -A3 "<.*@plt>"
readelf -rW libtarget.so | grep JUMP_SLOT

# Frida 运行时看导入函数地址
# Interceptor.attach(Module.getExportByName("libtarget.so", "open"))'''),
        ]),
        ("init_array、JNI_OnLoad 与初始化顺序", [
            P('加载完成后 linker 先执行依赖库的初始化，再执行自身的 <code>.init_array</code> 中的函数指针，随后 <code>JNI_OnLoad</code> 在 <code>System.loadLibrary</code> 时由 ART 调用。许多壳把解密、反调试、符号修复放在 <code>.init_array</code> 或 JNI_OnLoad 前半段。'),
            P('逆向时可以按顺序下断：<code>linker</code> 的加载完成点 → 目标 so 的 init_array 函数 → JNI_OnLoad → 业务函数。若 JNI_OnLoad 里有注册 natives（<code>RegisterNatives</code>），可以用 Frida 打印注册表，快速拿到 Java 方法与 native 实现的映射。'),
        ]),
        ("符号解析、可见性与 interposition", [
            P('全局符号默认可以被后续加载的库解析，这带来 interposition（符号抢占）：先加载的库导出同名函数会覆盖后面的。Android 命名空间和 <code>RTLD_LOCAL</code> 会限制可见性。分析 Hook 生效/失效时，要确认目标调用的是 PLT 导入、直接函数指针，还是被内联。'),
            TBL(['可见性/方式', '含义', '对 Hook 的影响'], [
                ['default', '可被外部解析', '可通过 GOT/PLT 或 inline 拦截'],
                ['hidden', '仅本库可见', '外部不能直接 dlsym，需按偏移定位'],
                ['RTLD_LOCAL', 'dlopen 后不进入全局符号表', 'dlsym 需要句柄，全局查找不到'],
                ['static / 内联', '编译期确定', '只能改调用点或 hook 目标函数本体'],
            ]),
        ]),
        ("命名空间与双份加载", [
            P('Android 的 ClassLoader 命名空间让同一个 so 可能在两个 ClassLoader 下各加载一份，基址不同、静态变量不共享。排查“Hook 了没反应”时先打印 <code>/proc/self/maps</code> 里目标 so 出现了几次、各自基址和路径；再用 <code>Process.findModuleByAddress</code> 确认你 Hook 的是哪一份。'),
            P('系统 WebView、Flutter、React Native 等场景常遇到命名空间问题。调试时可以通过 <code>dl_iterate_phdr</code> 枚举所有已加载对象，或读取 <code>maps</code> 后去重，确认模块列表和实际调用路径。'),
        ]),
        ("排查链接失败的清单", [
            OL([
                '确认 ABI：App 进程是 64 位还是 32 位，so 目录是否匹配。',
                '确认依赖：缺少 NEEDED 库、版本不匹配、符号未定义（<code>cannot locate symbol</code>）。',
                '确认命名空间：目标库是否在 App 可见路径，是否被系统命名空间隔离。',
                '确认权限：SELinux 拒绝、文件可执行位、data 分区 noexec 挂载。',
                '确认加载顺序：是否在依赖初始化前调用，或重复 dlopen 触发不同副本。',
            ]),
            NOTE('遇到 dlopen 失败，先用 logcat 看 linker 的完整报错，再用 readelf -d 和 readelf -s 对照符号，比盲猜快得多。'),
        ]),
    ],
    [
        'soinfo 和 load bias 分别是什么？为什么 Hook 前要算基址？',
        '延迟绑定与立即绑定有什么区别？RELRO 如何影响 GOT Hook？',
        'init_array 和 JNI_OnLoad 的调用时机有什么不同？',
        '什么情况下同一个 so 会在进程里出现两份？如何确认？',
        '排查 dlopen 失败的常见步骤有哪些？',
    ],
    '动态链接的核心就是“找到库、映射段、修地址、跑初始化”。理解 PLT/GOT、init_array 和命名空间后，很多 Hook 失效、dlopen 失败和双份加载问题都能快速定位。',
    ("ne02_link", "so 的装载与初始化链路", "解析依赖 → 映射段 → 重定位 → init_array → JNI_OnLoad",
     ["解析 NEEDED 与命名空间，确认依赖库路径", "mmap PT_LOAD 段，计算 load bias", "根据重定位表回填 GOT/数据指针", "按依赖顺序执行 init_array 与构造函数", "调用 JNI_OnLoad，必要时注册 native 方法"])
)

# ── NE03 ─────────────────────────────────────────────
chapter(
    "ne03-arm32.html", "NE03", "ARM32 / Thumb 汇编快速对照",
    "遇到 32 位 so 不再发怵，能和 ARM64 对上号",
    '尽管主流新机已是 64 位，但大量老 SDK、加固壳、游戏库和 CTF 题仍带 32 位 so。ARM32 与 Thumb 的寄存器、指令宽度、调用约定都和 ARM64 不同，这一讲用对照表把差异压缩到一眼能看懂。',
    'ARM32 像手动挡，Thumb 像省油模式：前者指令整齐、功能全，后者把常用指令压成 16 位省空间；两者可以随时切换，PC 的最低位和 BX 指令决定当前模式。',
    [
        ("寄存器、状态与模式", [
            P('ARM32 有 16 个 32 位寄存器 <code>r0–r15</code>：<code>r0–r3</code> 传参和返回值，<code>r4–r11</code> 保存变量，<code>r11</code> 常作帧指针 FP，<code>r12</code> 是临时寄存器 IP，<code>r13</code> SP，<code>r14</code> LR，<code>r15</code> PC。CPSR 保存条件码、中断屏蔽和 T 位（Thumb 状态）。'),
            TBL(['类别', 'ARM32', 'ARM64'], [
                ['参数寄存器', 'r0–r3（超出走栈）', 'x0–x7（超出走栈）'],
                ['返回地址', 'LR (r14)', 'LR (x30)'],
                ['程序计数', 'PC (r15)', 'PC (不可直接读)'],
                ['帧指针', 'r11 / r7 (Thumb)', 'FP (x29)'],
                ['栈指针', 'SP (r13)', 'SP'],
                ['指令宽度', 'ARM 4 字节，Thumb 2/4 字节', '固定 4 字节'],
            ]),
        ]),
        ("ARM 与 Thumb 的切换", [
            P('函数指针的最低有效位用于指示处理器状态：最低位为 1 表示 Thumb，跳转时通过 <code>BX</code>/<code>BLX</code> 切换；返回时 <code>BX LR</code> 读取 LR 的最低位。反汇编器如果模式判断错了，会把 Thumb 代码按 ARM 解码，结果就是满屏无效指令。'),
            P('IDA/Ghidra 里遇到跳转目标奇怪或指令乱码时，先看目标地址最低位和附近是否有 <code>PUSH {r7, lr}</code> 一类典型 Thumb 序言。必要时手动把对应区域设为 Thumb 或 ARM 模式。'),
        ]),
        ("常见指令模式", [
            UL([
                '<strong>函数序言/尾声</strong>：Thumb 常见 <code>PUSH {r7,lr}</code>/<code>POP {r7,pc}</code>，ARM 常见 <code>STMFD SP!, {r4,lr}</code>。',
                '<strong>PC 相对取数</strong>：ARM 的 PC 值通常为当前指令地址 +8，Thumb 为 +4（以实际流水线为准），反汇编器会显示 literal pool 引用。',
                '<strong>条件执行</strong>：ARM 指令可带条件后缀（EQ/NE/GT），Thumb 多数通过条件跳转实现。',
                '<strong>跳转与切换</strong>：<code>BX</code>/<code>BLX</code> 用于切模式，<code>BL</code> 保存返回地址到 LR。',
                '<strong>系统调用</strong>：ARM 用 <code>SVC #0</code>，调用号放在 r7，参数按 r0–r3 传递。',
            ]),
            CODE('ARM32 常见片段', '''PUSH {r4-r7, lr}
MOVS r0, #0
BLX r3
CMP r0, #1
BNE loc_fail
SVC #0
POP {r4-r7, pc}'''),
        ]),
        ("AAPCS32 调用约定与栈帧", [
            P('AAPCS32 规定 r0–r3 传参、r0 返回，r4–r11 为被调用者保存寄存器，栈按 8 字节对齐。浮点参数可能走 VFP 寄存器 s0–s31 或栈，取决于 ABI 变体（softfp/hardfp）。看到 <code>VMOV</code>、<code>VLDR</code>、<code>VSTR</code> 就要想到浮点和 NEON 运算。'),
            P('Thumb-2 里帧指针常是 r7，IDA 反编译时如果栈变量识别错，可以手动把 r7 标成帧指针，再重新反编译。'),
        ]),
        ("PIC、GOT 与地址计算", [
            P('Android so 是位置无关的，ARM32 通过 <code>adr</code>、<code>ldr rt, [pc, #imm]</code> 从 literal pool 取常量，通过 GOT 取外部函数/全局变量地址。看到一段跳转表（<code>LDR PC, [PC, r*, LSL #2]</code> 或 Thumb 的 <code>TBB</code>/<code>TBH</code>）通常是 switch 或混淆控制流。'),
            P('读 Thumb-2 的 <code>TBB</code>/<code>TBH</code> 时，把基址和偏移表长度记下来，手动建跳转表能还原 switch 的每个分支；这也是去平坦化时常见的手工步骤。'),
        ]),
        ("ARM32 与 ARM64 对照速查", [
            TBL(['场景', 'ARM32', 'ARM64'], [
                ['函数返回', 'POP {..., pc} / BX LR', 'RET'],
                ['栈对齐', '8 字节', '16 字节（调用边界）'],
                ['传递大参数', 'r0–r3 + 栈', 'x0–x7 + 栈'],
                ['64 位运算', '成对寄存器或 NEON', '原生 x 寄存器'],
                ['直接切换状态', '低位 1 表示 Thumb', '无 Thumb 概念'],
                ['常见帧指针', 'r11 / r7', 'x29'],
            ]),
        ]),
        ("实战：识别 32 位 so 中的目标函数", [
            OL([
                '用 <code>readelf -h</code> 确认 Machine 为 ARM，检查导出表找 JNI 入口。',
                '在 IDA/Ghidra 中确认 ARM/Thumb 模式，必要时手动切换。',
                '用字符串和导入函数交叉引用缩小范围，标记参数寄存器 r0–r3。',
                '对疑似分支用 Frida 32 位或 gdbserver 下断验证。',
                '记录地址时同时保存模块基址与偏移，避免 ASLR 影响复现。',
            ]),
        ]),
    ],
    [
        'ARM32 的 r13/r14/r15 分别是什么？Thumb 模式由哪个位表示？',
        '如何判断一段代码是 ARM 还是 Thumb？判断错了会怎样？',
        'AAPCS32 中 r0–r3 和 r4–r11 的职责是什么？',
        'Thumb-2 的 TBB/TBH 常见于什么结构？如何还原？',
        '为什么 32 位 so 里浮点参数可能出现在 VFP 寄存器？',
    ],
    'ARM32 与 ARM64 的最大差别在寄存器数量、指令宽度和模式切换。抓住 r0–r3 传参、LR/PC/SP 与 Thumb 最低位，再配合反汇编器手动切模式，32 位 so 的阅读门槛就低了很多。',
    ("ne03_arm32", "ARM32 / Thumb 分析流程", "确认架构 → 确认模式 → 找入口 → 识别约定 → 动态验证",
     ["readelf 确认 ARM 架构与位数", "在反汇编器中确认 ARM/Thumb 状态", "通过导出符号或字符串定位函数", "按 AAPCS32 标记参数与局部变量", "用调试器或 Frida 验证分支与参数"])
)

# ── NE04 ─────────────────────────────────────────────
chapter(
    "ne04-ida-ghidra.html", "NE04", "IDA / Ghidra：so 静态分析工作流",
    "从加载选项到结构体恢复，把工用成体系",
    '很多人用 IDA 只看反汇编、用 Ghidra 只看反编译，结果换一个样本就从零开始。这一讲给出一套可复用的 so 静态分析流程：怎么加载、怎么标符号、怎么用脚本批量处理，以及什么时候必须回到动态验证。',
    '工具不是越贵越好：IDA 强在交互和生态，Ghidra 强在免费、开源和脚本化。把两者组合成流水线，比争论谁更强更有价值。',
    [
        ("分析前的准备与加载选项", [
            P('拿到 so 先做三件事：确认位数/架构，检查是否 strip、是否有节表，记录文件哈希和大小。IDA 加载时处理器选 ARM Little-endian（AArch64 或 ARM），勾选 <code>Manually</code> 指定基址、关闭自动重定位分析前先核对入口；Ghidra 加载时选对 processor 后，用 <code>Auto Analyze</code> 运行基础分析即可。'),
            P('不要一上来就全自动分析大库：System.loadLibrary 的依赖库和壳的 so 往往很大，先关掉耗时的反编译器全量分析，只对目标区域按需分析，能省很多时间。'),
        ]),
        ("符号、命名与类型恢复", [
            P('优先导入调试符号或从 Java 层的 JNI 声明反推签名：Java 的 <code>native void foo(long p)</code> 对应 so 里的 <code>JNIEnv* env, jobject thiz, jlong p</code>，即 rdi/rsi（AArch64 为 x0/x1/x2）。手工把 <code>JNIEnv*</code>、<code>jobject</code> 类型设好，反编译结果可读性会立刻提升。'),
            P('内部函数命名遵循“入口 + 调用关系”策略：先命名 JNI_OnLoad、导出函数和 <code>Init</code>/<code>Check</code>/<code>Encrypt</code> 等语义明确的函数，再沿调用图反推。不要给未确认的函数起似是而非的名字，宁可保留 <code>sub_XXXX</code> 并在注释里写证据。'),
        ]),
        ("交叉引用、字符串与 JNI 入口", [
            P('JNI 动态注册的场景里，导出表可能只有 <code>JNI_OnLoad</code>，真正的 Java 方法名在 <code>RegisterNatives</code> 的 <code>JNINativeMethod</code> 表里。定位这张表：字符串窗口搜方法名，找交叉引用；或者在 JNI_OnLoad 里找 <code>RegisterNatives</code> 的调用，顺着参数找 <code>{name, sig, fnPtr}</code> 数组。'),
            P('Ghidra 里可以直接给 <code>JNINativeMethod</code> 建结构体，把 fnPtr 成员设成指针类型并执行 <code>Create Function</code>，就能批量让目标函数出现在函数列表。IDA 则用结构体视图和 <code>Make Name</code>（快捷键 N）。'),
        ]),
        ("反编译器使用要点", [
            UL([
                '<strong>先看控制流，再看变量名</strong>：反编译器的变量命名不可靠，先读分支、循环和调用关系。',
                '<strong>修正类型</strong>：看到 <code>(void*)(a1 + 8)</code> 时判断是结构体成员还是数组，改对类型反编译会明显变好。',
                '<strong>处理 ARM64 内联汇编/系统调用</strong>：遇到 <code>svc #0</code> 或 stub，回到反汇编确认调用号。',
                '<strong>不要相信“看不懂的优化”</strong>：OLLVM、间接跳转和异常表可能让反编译器产生错误控制流，必须对照汇编。',
                '<strong>保存数据库</strong>：每个样本保存 .i64/.gzf 和一份命名/类型脚本，方便复盘。',
            ]),
        ]),
        ("脚本化与批处理", [
            P('Ghidra 支持 Python(Java) 和 Java 脚本，适合批量识别导出函数、JNI 表和字符串引用。例如遍历函数、找出引用 <code>RegisterNatives</code> 的函数并打印参数；或者识别 ARM64 <code>BL</code> 调用图导出为 JSON，供后续图分析。'),
            CODE('Ghidra 脚本骨架（Python）', '''# 在 Script Manager 中运行
from ghidra.program.model.symbol import RefType

fm = currentProgram.getFunctionManager()
for f in fm.getFunctions(True):
    name = f.getName()
    if "RegisterNatives" in name:
        print("candidate", f.getEntryPoint())'''),
            P('IDA 用 IDAPython 同理：<code>idautils.XrefsTo</code> 找字符串引用，<code>ida_funcs</code> 遍历函数，<code>ida_typeinf</code> 导入头文件。把常用逻辑写成脚本，下一次换样本能省掉重复点击。'),
        ]),
        ("与动态验证配合", [
            P('静态分析给出假设，动态验证负责证实。常用组合：在 IDA/Ghidra 里找到函数偏移，用 Frida 在 <code>Module.findBaseAddress() + offset</code> 下 Hook，打印参数和返回值；或者在可疑分支下断，观察真实执行路径。若静态反编译看到大量不可达分支，很可能是运行时解密或自修改代码，必须动态看内存中的实际指令。'),
            NOTE('静态分析的结论要写成“地址 + 证据 + 验证方法”。例如：<code>0x1234 处疑似签名检查，参数 x1 指向 32 字节哈希，待 Frida 验证</code>。'),
        ]),
        ("一份可复用的分析记录模板", [
            TBL(['项目', '记录内容'], [
                ['样本信息', '文件名、SHA256、ABI、是否加壳、系统版本'],
                ['入口线索', 'JNI_OnLoad、Java_* 导出、init_array、动态注册表'],
                ['关键函数', '偏移、命名依据、参数/返回值、调用者'],
                ['数据结构', '已建结构体、偏移含义、来源证据'],
                ['待验证点', '动态 Hook 地址、预期结果、实际结果'],
            ]),
        ]),
    ],
    [
        'IDA 与 Ghidra 各适合什么场景？加载 so 时最容易选错什么？',
        '如何从 JNI 声明反推 native 函数参数类型？',
        'JNI_OnLoad 中没有 Java_* 导出时，怎么找业务函数？',
        '反编译结果明显错误时，应该回到哪一层确认？',
        '为什么分析结论要记录地址、证据和验证方法？',
    ],
    '静态分析不是“打开工具等反编译”，而是带着假设做定位和验证。先把架构/符号/入口搞清楚，再用类型和脚本提高效率，最后用动态 Hook 证实关键结论。',
    ("ne04_ida", "so 静态分析闭环", "准备 → 加载 → 定位入口 → 恢复类型 → 动态验证 → 记录",
     ["记录样本元信息与架构", "配置加载选项，确认节表与符号", "从导出/JNI/字符串定位入口", "恢复结构体与函数类型", "导出调用关系并用 Hook 验证", "把地址、证据和结论写入记录"])
)

# ── NE05 ─────────────────────────────────────────────
chapter(
    "ne05-cpp.html", "NE05", "C++ 逆向：RTTI、虚表与结构体恢复",
    "看懂 this、vptr、name mangling 和 STL 的常见长相",
    'C++ 编译器在二进制里留下大量元数据：名称修饰、RTTI、虚表、异常表，也同时做了大量内联和优化。逆 C++ so 的关键不是背语法，而是识别人工布局：对象里第一个指针是什么、调用虚函数走哪张表、STL 容器在内存里长什么样。',
    'C++ 对象像一张桌子：桌面上第一格放着“我属于哪个类、我有哪些方法”的说明书指针（vptr），后面才是成员变量。找到说明书，就能顺藤摸瓜把类还原出来。',
    [
        ("名称修饰：先让名字变回人话", [
            P('Itanium C++ ABI 的名称修饰规则把命名空间、类名、参数类型编码进符号，例如 <code>_ZN3Foo3barEi</code> 对应 <code>Foo::bar(int)</code>。<code>c++filt</code> 可以直接还原；IDA/Ghidra 通常会自动 demangle，但遇到模板和 lambda 时仍建议用命令行确认。'),
            CODE('名称还原', '''c++filt _ZN3Foo3barEi
# 查看导出符号的原始名与还原名
nm -D --defined-only libfoo.so | c++filt'''),
        ]),
        ("对象布局：vptr 与成员", [
            P('多态类对象开头通常是指向虚表（vtable）的指针 vptr；虚表里按声明顺序存放虚函数地址，前面常带 offset-to-top 和 RTTI 指针（Itanium ABI 下通常位于 vtable 负偏移）。单继承简单直接，多继承会有多个 vptr 和 this 指针调整，反编译里的 <code>this + 8</code> 等偏移就是调整后的子对象。'),
            P('识别对象时，先看构造函数：给对象前几个字段赋虚表地址、其余字段清零或赋值。找到 vtable 后，用交叉引用找所有“取 vtable 地址”的地方，通常就是该类的构造函数。'),
        ]),
        ("RTTI 与虚表恢复", [
            P('RTTI 包含 <code>type_info</code>（类名、继承信息）和虚表里的 typeinfo 指针。没有 strip RTTI 时，在字符串窗口搜类名或 <code>N10__cxxabiv1</code> 相关符号，能快速定位类及其虚表。strip 后仍可通过构造函数写入 vtable 的引用反推。'),
            P('Ghidra 里可以手动创建 vtable 结构体：把每个槽位定义成函数指针，应用后反编译器会把 <code>*(code **)(*obj + 0x10)</code> 显示成更直观的成员调用。IDA 里同样可以用结构体偏移和类型推断。'),
        ]),
        ("STL 容器的常见长相", [
            TBL(['容器', '典型内存布局', '逆向特征'], [
                ['std::string', '短串内联缓冲 + 指针/长度/容量（SSO）', '小字符串不额外分配，对象内含字符数组'],
                ['std::vector', 'begin/end/cap 三个指针', '连续内存，push_back 时可能出现 2 倍扩容'],
                ['std::map/set', '红黑树节点', '节点含父/左/右指针和颜色位，查找走循环'],
                ['std::unordered_map', '桶数组 + 链表节点', '哈希计算后取模桶数，遍历桶'],
                ['std::shared_ptr', '对象指针 + 控制块指针', '引用计数在控制块，析构时减计数'],
            ]),
            P('不要死记布局：libc++ 与 libstdc++ 实现不同，优化级别也会改变布局。结合构造函数/析构函数里的分配大小和循环特征判断更可靠。'),
        ]),
        ("模板、lambda 与内联", [
            P('模板在编译期实例化，符号里会出现 <code>IiE</code> 等实例化参数，函数体被复制多份；lambda 常变成匿名类或直接内联成代码。逆向上不要纠结“这是模板还是宏”，按实际逻辑读即可。'),
            P('大量 <code>std::</code> 模板与内联会让调用图很碎。建议先识别业务边界（JNI 入口、网络、加解密），把模板工具函数折叠成注释，避免在 STL 实现里迷路。'),
        ]),
        ("异常、RTTI 剥离与优化", [
            P('C++ 异常依赖 <code>.eh_frame</code>/LSDA 做栈展开，异常路径在正常流程里很少走，反编译器有时会把它显示成奇怪的分支。看到 <code>_Unwind_Resume</code>、<code>__cxa_throw</code> 可以暂时忽略。若编译时关闭 RTTI（<code>-fno-rtti</code>）或 strip 掉类型信息，就回到 vtable 写入点和构造函数反推类。'),
            P('优化会内联小函数、消除临时对象、把虚调用去虚化；这时静态看到的实现可能比源码更“散”，需要结合动态 trace 验证实际路径。'),
        ]),
        ("练习：从一个虚表还原类层次", [
            OL([
                '在字符串/符号里找候选类名，定位其 <code>typeinfo</code> 与 vtable。',
                '交叉引用找构造函数，记录 vptr 写入偏移和各成员初始化。',
                '在 vtable 中逐个创建函数，根据参数中的 this 偏移判断单/多继承。',
                '搜索 <code>dynamic_cast</code> 或析构调用，补全派生类关系。',
                '用 Frida 在构造函数下断，打印对象内存，验证字段偏移。',
            ]),
        ]),
    ],
    [
        'Itanium ABI 下 vptr 通常在对象什么位置？vtable 负数偏移常放什么？',
        '没有符号和 RTTI 时，如何找到某个类的虚表？',
        'std::string 的 SSO 优化会如何影响内存布局判断？',
        '多继承下为什么会出现 this 指针调整？',
        '优化后的 C++ 反编译为什么经常比源码“多”或“少”逻辑？',
    ],
    'C++ 逆向的抓手是对象布局而不是语法：先用名称修饰和 RTTI 找类，再从构造函数和 vtable 写入点恢复对象，最后用动态内存观察验证字段。STL 和模板只需识别常见模式，不必逐行抠实现。',
    ("ne05_cpp", "C++ 类与虚表还原", "符号/字符串 → 类名与 RTTI → 构造函数 → vtable → 成员与继承",
     ["demangle 导出符号，搜索类名与 typeinfo", "定位 vtable 与构造函数写入点", "恢复 vptr 与成员偏移", "从 vtable 槽位标记虚函数", "动态打印对象内存验证布局"])
)

# ── NE06 ─────────────────────────────────────────────
chapter(
    "ne06-native-hook.html", "NE06", "Native Hook 进阶：inline、PLT/GOT 与 DBI",
    "从“能 Hook”到“稳定 Hook”，理解每种方案的边界",
    'Frida 的 Interceptor 让 Hook 变得简单，但真正做对抗和工程化时，必须知道底层发生了什么：inline Hook 改的是指令还是地址？PLT/GOT Hook 为什么对某些调用无效？DBI 和 Stalker 的开销与风险在哪里？这一讲把三条路线拆开对比。',
    'Hook 的本质是“在函数执行前后插一脚”。三种做法分别是：改函数入口的指令（inline）、改调用方手里的地址（PLT/GOT）、或者把整段代码放到虚拟机/翻译器里跑（DBI）。',
    [
        ("三条技术路线总览", [
            TBL(['路线', '改动位置', '优点', '局限'], [
                ['Inline Hook', '目标函数入口指令', '拦截所有调用路径，粒度细', '指令重定位复杂，受 PAC/BTI/只读检测影响'],
                ['PLT/GOT Hook', '调用方的 PLT 或 GOT 项', '实现简单，恢复容易', '只对经过 PLT 的调用有效，需改页权限'],
                ['DBI / Stalker', '运行时代码翻译或插桩', '可做指令级 trace 与动态分析', '开销大，易被检测，稳定性要求高'],
                ['WX / 硬件断点', '调试寄存器或页异常', '不改目标代码', '断点数量有限，依赖内核/调试接口'],
            ]),
        ]),
        ("Inline Hook 的难点", [
            P('AArch64 指令定长 4 字节，但一条跳转指令装不下 64 位目标地址，通常需要在入口附近找一块空间放 trampoline：先保存被覆盖的原指令，再跳回原函数剩余部分。如果被覆盖的指令是 PC 相对寻址、条件分支或 <code>ADRP</code>+<code>ADD</code> 组合，直接搬走会算错地址，必须做指令重定位。'),
            P('此外还要考虑：指令缓存一致性（修改代码后刷新 I-cache）、并发线程正好执行到入口、目标页只读（需 <code>mprotect</code>）、以及 Android 新架构的 BTI/PAC 对合法跳转目标的要求。'),
        ]),
        ("PLT/GOT Hook 的适用边界", [
            P('PLT/GOT Hook 不改目标函数本体，而是让调用方跳到你的函数。它适合拦截库导入函数（<code>open</code>、<code>memcpy</code>、<code>strcmp</code>）或跨库调用，但有两种失效场景：一是调用被编译器内联或直接按相对地址调用；二是目标库启用了 RELRO 且你只改了 GOT 没处理权限/时机。'),
            P('实际操作时常配合“先 mprotect 改读写，再写 GOT，再恢复”的流程，或者改 PLT 桩代码页。注意多线程下改指令/指针的原子性，尽量在目标模块尚未被其他线程调用前完成，或者使用暂停线程/双字原子写。'),
        ]),
        ("DBI 与 Stalker 的定位", [
            P('DBI（动态二进制插桩）把基本块翻译成带回调的代码，能记录每条指令或每个基本块。Frida Stalker 属于此类，适合算法路径还原、控制流跟踪和反混淆；但翻译后的代码与原代码不同，容易被检测伪造代码执行，而且性能开销可能达到数倍到数十倍。'),
            P('使用 Stalker 时尽量限定范围：只 follow 目标线程、只开启一段短时间、及时 <code>unfollow</code>；对高频函数用 <code>Stalker.exclude</code> 排除，否则 App 很容易卡死或 ANR。'),
        ]),
        ("指令修复与 trampoline 细节", [
            P('以 4 字节指令为例，常见做法是覆盖入口前 1–3 条指令，把完整指令写进 trampoline 并补跳回原函数。修复 PC 相对指令时，要按“原指令所在地址 → 新指令地址”的差值重算偏移；遇到 128 位 <code>LDR</code> 字面量加载和 <code>B</code>/<code>BL</code> 范围限制，可能需要多条指令替换。'),
            P('如果不想自己写指令重定位器，可以研究 Frida Gum、Dobby、ShadowHook 等开源实现的处理策略：它们对常见序言模式和 PC 相对指令有针对性修复，但仍不能覆盖所有编译产物，遇到异常要先看反汇编确认入口指令。'),
        ]),
        ("并发、崩溃与稳定性", [
            UL([
                '<strong>线程竞争</strong>：写入入口时其他线程可能正在取指，需暂停线程或通过原子替换/断点过渡。',
                '<strong>指令缓存</strong>：AArch64 上修改代码后必须确保 I-cache 同步，否则可能执行旧指令。',
                '<strong>栈与寄存器</strong>：替换函数时要保存/恢复所有被调用者保存寄存器和调用约定；JNI 函数还要处理 <code>JNIEnv*</code> 与 local ref。',
                '<strong>异常与展开</strong>：覆盖入口会破坏栈回溯，崩溃日志可能不完整；调试时保留原始字节和 trampoline 映射。',
                '<strong>卸载/恢复</strong>：恢复原指令前确认没有线程停留在 trampoline 中，必要时延迟恢复。',
            ]),
        ]),
        ("如何选型", [
            OL([
                '只关心某个导出函数或跨库调用：优先 PLT/GOT Hook，改动小、恢复快。',
                '需要拦截内部函数、所有调用路径：用 inline Hook，并准备指令修复与并发处理。',
                '需要观察完整算法路径或反混淆：用 Stalker/DBI，限定线程与时间窗口。',
                '目标有强完整性检测：优先硬件断点/页异常或考虑内核态方案，并评估被检测风险。',
                '任何方案上线前都做多版本、多架构、并发场景回归。',
            ]),
        ]),
    ],
    [
        'Inline Hook 为什么要做指令重定位？举一个 PC 相对指令的例子。',
        'PLT/GOT Hook 在什么情况下会失效？RELRO 有什么影响？',
        'DBI/Stalker 的代价是什么？如何降低开销？',
        '修改代码后为什么需要处理 I-cache 与线程竞争？',
        '面对强完整性检测，选型时应该考虑哪些替代方案？',
    ],
    'Hook 方案没有银弹：inline 强在全覆盖但最复杂，PLT/GOT 简单却受调用方式限制，DBI 适合分析不适合长跑。理解入口指令、重定位、并发和检测面，才能把“能 Hook”变成“稳定 Hook”。',
    ("ne06_hook", "Native Hook 方案选择", "目标类型 → 调用路径 → 检测强度 → 选择方案 → 回归",
     ["确认目标是导出函数、内部函数还是导入调用", "评估调用是否经过 PLT 以及 RELRO 状态", "选择 PLT/GOT、inline 或 DBI 路线", "实现入口保护、指令修复与并发处理", "多版本、多线程与检测场景回归"])
)

# ── NE07 ─────────────────────────────────────────────
chapter(
    "ne07-so-pack.html", "NE07", "so 加固、ELF 混淆与内存 dump 修复",
    "当静态文件不可信时，如何从内存还原可分析的 so",
    '企业壳和 SDK 保护经常把 so 也一起加固：抹符号、压缩/加密段、运行时解密、甚至把关键逻辑搬到 VMP。此时磁盘上的文件只负责“启动”，真正代码在内存里才出现。这一讲讲常见保护形态和从内存 dump 到可分析 ELF 的修复流程。',
    '这就像收到一个上锁的工具箱：箱子里真正的工具要在运行时才展开。你要做的不是砸锁，而是等它展开后拍下布局，再把散落的零件重新装回一份能读的图纸。',
    [
        ("常见的 so 保护手段", [
            UL([
                '<strong>符号与节表剥离</strong>：strip 掉 <code>.symtab</code>、修改节名或删除 section header，增加静态定位成本。',
                '<strong>段加密/压缩</strong>：把 <code>.text</code> 或自定义段加密，运行时在 <code>.init_array</code>/JNI_OnLoad 中解密。',
                '<strong>自定义 linker / 壳 so</strong>：自己解析 ELF、映射段、处理重定位，绕过系统 linker 的可见性。',
                '<strong>OLLVM 与控制流混淆</strong>：平坦化、虚假控制流、间接跳转、字符串加密，让反编译难以阅读。',
                '<strong>VMP / 自定义字节码</strong>：关键函数翻译成私有指令，由解释器执行，native 指令里只剩 dispatcher。',
                '<strong>反调试与完整性校验</strong>：检测 tracer、断点、代码修改，校验自身段哈希。',
            ]),
        ]),
        ("内存里的真实布局", [
            P('运行时先看 <code>/proc/self/maps</code>：目标 so 的每个映射段（r-xp、rw-p）地址范围、偏移和权限。加固 so 常见现象是磁盘上 <code>.text</code> 很小而内存中可执行区域更大，或者出现匿名可执行映射（JIT/解密代码）。用 Frida <code>Process.enumerateRanges</code> 或 <code>Memory.scan</code> 可以定位。'),
            P('dump 前先确认解密已经完成：在 JNI_OnLoad 之后、业务函数调用前抓取；如果只 dump 了还没解密的段，得到的仍是密文。可以比对内存页与磁盘文件字节差异，差异大的段就是运行时改写过。'),
        ]),
        ("从内存 dump 到可解析 ELF", [
            P('直接 <code>dd</code>/Frida dump 一段内存得到的往往是“扁平镜像”，不是完整 ELF：文件头可能在，但程序头里的 <code>p_offset</code> 与文件偏移不再对应，节表可能被抹掉，BSS 段需要按 memsz 补零。修复目标是让 readelf/IDA/Ghidra 能重新解析：恢复 ELF 头与程序头、按 vaddr 对齐重建文件偏移、补上缺失的节表或至少保证段可映射。'),
            P('常用工具 SoFixer 等会读取 dump 的 ELF 头和 program header，按内存布局重排文件；但不同壳破坏方式不同，工具不是万能的。手工修复时先验证 ELF magic、<code>e_phoff/e_phnum</code>、各 PT_LOAD 的 <code>p_vaddr/p_offset/p_filesz/p_memsz</code> 是否自洽，再用 readelf 校验。'),
            CODE('检查 dump 的基本命令', '''xxd -l 64 dumped.bin
readelf -h dumped.bin
readelf -lW dumped.bin'''),
        ]),
        ("重定位与符号修复", [
            P('如果壳在加载时自行做了重定位或修复了 GOT，内存镜像里的指针已经是运行时地址，重新当静态文件分析会出现大量绝对地址。修复时需要区分：哪些是原始相对偏移、哪些是运行时回填的绝对地址。通常结合磁盘原文件的动态段（<code>DT_RELA</code>、<code>DT_JMPREL</code>）和内存内容，按重定位表把运行时地址减回基址或还原成符号引用。'),
            P('没有符号表时，导出表（<code>.dynsym</code>）通常还在，因为 ART 和 linker 需要它；内部函数只能靠字符串、调用图和动态 trace 命名。JNI 动态注册表也是恢复入口的好线索。'),
        ]),
        ("指令还原与反混淆", [
            P('如果只是段加密，解密后 dump 出来就是正常 ARM64 指令；如果是 OLLVM 或 VMP，dump 只能拿到混淆后的代码或解释器字节码。这时静态还原往往是“读指令 + 动态 trace + 符号执行”组合：用 Stalker 记录真实执行路径，把间接跳转目标收集起来，再回到反汇编器手工建跳转表。'),
            P('VMP 场景下，先定位 dispatcher（通常是一个大循环 + 跳转表 + 取指指针），再 dump 字节码数组和 handler 表，按指令格式逐条还原；这条路线与第十一部的 VMP 章节衔接，工具可复用。'),
        ]),
        ("反 dump 与检测", [
            P('壳会检测：<code>/proc/self/maps</code> 是否被读取、是否有 <code>ptrace</code>、自身内存页是否被改权限、代码段哈希是否变化、是否出现匿名可执行映射、调试寄存器是否被设置。对抗思路是减少可见痕迹：用系统调用直接读 maps、在目标进程内完成 dump 而不 attach、避免长时间保持可疑页权限，并在修改后恢复页属性。'),
            P('但也要评估投入产出：如果只是学习算法，动态 Hook 关键函数或 trace 调用往往比完整还原 ELF 更省时间；只有在需要批量静态分析或做离线研究时，完整 dump 修复才值得。'),
        ]),
        ("评估：什么时候值得静态还原", [
            TBL(['目标', '推荐路线', '原因'], [
                ['只取一个算法/密钥', '动态 Hook + trace', '成本低，不必修复整份 so'],
                ['批量分析多个样本', 'dump + ELF 修复 + 自动化', '一次投入可复用'],
                ['定位检测点', '动态插桩 + 行为差分', '检测常依赖运行时环境'],
                ['研究壳实现', 'dump + 自定义 linker/壳分析', '需要完整内存布局与加载流程'],
            ]),
        ]),
    ],
    [
        '常见 so 加固手段有哪些？哪些只影响静态分析，哪些影响动态行为？',
        '为什么内存 dump 出来不能直接当 ELF 打开？需要修复什么？',
        'dump 时机应该选在哪里？如何确认解密已经完成？',
        '壳如何检测被 dump？可以从哪些痕迹规避？',
        '什么场景下不值得做完整 so 还原？',
    ],
    'so 加固的核心是“让磁盘文件不真实”。先确认保护类型，再在解密完成后抓取内存镜像，修复 ELF 头和段映射；能动态解决的单点问题不必强行还原整库，投入产出比要算清楚。',
    ("ne07_dump", "so 内存 dump 与修复流程", "识别保护 → 选择时机 → dump 内存 → 修复 ELF → 验证可分析",
     ["用 maps 与段权限判断保护形态", "在初始化完成后定位解密后的可执行段", "dump 内存并记录各段基址与大小", "重建 ELF 头、程序头与文件偏移", "用 readelf/IDA 验证并做动态交叉验证"])
)

# ── NE08 ─────────────────────────────────────────────
chapter(
    "ne08-native-debug.html", "NE08", "Native 调试与反调试：gdb/lldb、断点与信号",
    "用调试器看清运行时状态，也看清别人怎么阻止你调试",
    '静态分析告诉你“代码可能怎么走”，调试器告诉你“实际怎么走”。Android native 调试有两条主线：通过 gdbserver/lldb-server 连上进程，以及在应用内用 Frida/自研工具做动态观测。与此同时，App 也会用各种方式检测调试器。这一讲把调试流程和常见反调试放到同一张图上。',
    '调试器像给奔跑的人装慢动作摄像机：能在某个瞬间暂停、看寄存器、单步、改内存；反调试则是在路上放镜子、数脚步，试图发现这台摄像机。',
    [
        ("调试方式与准备", [
            P('常见三种：<code>gdbserver :5039 --attach PID</code> 配合 host 的 gdb/IDA remote；<code>lldb-server</code> 配合 lldb；以及 Frida 的 attach/spawn 做脚本化调试。真机需要 adb forward 端口，userdebug/eng 版本或 root 权限更方便；商用设备可能限制 ptrace。'),
            P('附加前先确认 App 是 debuggable 还是 release：release 包可能开反调试、隐藏符号、ptrace 自保护。调试器尽量从启动前 attach（spawn）或在目标 slept 时附加，减少被早期检测发现的概率。'),
        ]),
        ("断点：软件、硬件与 Frida", [
            P('AArch64 没有 x86 的 <code>int3</code>，软件断点通常用 <code>BRK #0</code> 或替换指令为异常指令，触发 SIGTRAP 后由调试器恢复原指令并调整 PC。硬件断点使用调试寄存器（最多几个），不改代码，适合目标代码被 CRC 校验的场景。Frida 的 Interceptor 本质是 inline Hook，适合脚本化打印与修改参数。'),
            TBL(['方式', '是否改代码', '数量限制', '适用场景'], [
                ['软件断点', '是（临时替换指令）', '不限', '交互调试，需注意代码校验'],
                ['硬件断点', '否', '很少（通常 4–8 个）', '强完整性检测、定位执行流'],
                ['Frida Hook', '是（trampoline）', '不限', '脚本化观测、批量参数打印'],
                ['单步/Stalker', '否/翻译', '不限', '短时跟踪，开销大'],
            ]),
        ]),
        ("信号与异常处理", [
            P('调试器与目标之间通过 ptrace 事件交互：SIGTRAP 用于断点/单步，SIGSEGV 表示非法内存访问，SIGILL 可能是非法指令或断点。目标进程如果注册了信号处理器，会改变调试器看到的行为；有些反调试会故意触发信号，看进程是否按预期崩溃，从而判断是否有调试器接管。'),
            P('在 gdb/lldb 中可用 <code>handle SIGSEGV nostop noprint pass</code> 让特定信号透传给目标，或用 <code>catch syscall ptrace</code> 观察目标自己的 ptrace 调用。注意 Android 的 tombstone 和 linker 也会参与信号处理，崩溃不一定是你断点的问题。'),
        ]),
        ("常见反调试手段", [
            UL([
                '<strong>读取 /proc/self/status 的 TracerPid</strong>：非 0 表示被调试。',
                '<strong>ptrace 自附加</strong>：自己 <code>PTRACE_TRACEME</code>，让其他调试器无法附加。',
                '<strong>多线程互相监控</strong>：子线程检查主线程状态或设置定时器。',
                '<strong>断点扫描</strong>：检查代码段是否出现异常指令或与原始哈希不一致。',
                '<strong>时序检测</strong>：测量关键函数执行时间，单步/断点会让耗时暴增。',
                '<strong>信号与异常行为</strong>：故意触发异常，观察是否被调试器吞掉或改变流程。',
                '<strong>硬件断点/调试寄存器检测</strong>：读取调试寄存器或 /proc 信息。',
            ]),
        ]),
        ("绕过思路与原则", [
            P('反调试点通常分三类：读取环境信息（TracerPid、status、maps、调试寄存器）、主动探测（ptrace、断点扫描、时序）和流程干扰（信号、子进程、双进程守护）。对于学习与研究，优先用动态 Hook 修改返回值或隐藏信息（如 hook <code>fopen/open</code> 过滤 status 文件），其次才 patch 分支。'),
            NOTE('不要在 release 包上盲目挂调试器：先 logcat 看崩溃栈，判断是反调试、完整性校验还是调试器本身导致。修改越少越稳定，且要留着随时恢复。'),
        ]),
        ("调试计划模板", [
            OL([
                '明确目标：找算法入口、看参数、还是定位检测点。',
                '选工具：交互看寄存器用 gdb/lldb，脚本化打印用 Frida。',
                '选时机：进程启动前 spawn 还是运行后 attach。',
                '设置断点/观测点：优先硬件断点或导出函数，减少代码修改。',
                '记录：每次命中时的线程、寄存器、内存、调用栈。',
                '验证：改完后在无调试器环境复测，确认不是“调试器一关就崩”。',
            ]),
        ]),
        ("多线程与崩溃排查", [
            P('native 崩溃先看 logcat 的 tombstone：崩溃地址、寄存器、backtrace、映射表。没有符号时用 <code>addr2line</code> 和 <code>llvm-symbolizer</code> 结合 unstripped 库还原行号。多线程调试时用 <code>info threads</code>/<code>thread apply all bt</code> 看所有线程，别只盯着当前线程。'),
            P('如果调试器一附加就闪退，先怀疑反调试；如果只有某个断点触发崩溃，检查该地址是否为 Thumb/ARM64 指令边界、是否被壳解密改写、是否在信号处理路径上。'),
        ]),
    ],
    [
        '软件断点和硬件断点的原理与限制分别是什么？',
        'TracerPid 检测和 ptrace 自附加分别如何工作？',
        '目标进程注册信号处理器会如何影响调试器？',
        '如何用最小改动绕过一个只检查 TracerPid 的反调试？',
        'native 崩溃日志里最重要的字段有哪些？如何还原符号？',
    ],
    '调试器的价值在于验证运行时假设：先选对工具与时机，再用断点/信号/内存观察定位问题。反调试并不可怕，先识别它读的是什么、走了哪条分支，再选择隐藏、返回原值或最小 patch。',
    ("ne08_debug", "Native 调试与反调试定位", "目标 → 工具/时机 → 断点/观测 → 反调试识别 → 最小绕过 → 回归",
     ["明确要观察的运行时问题", "选择 gdb/lldb/Frida 与 attach/spawn 时机", "设置断点或 Hook 并记录现场", "遇到闪退先区分为反调试、校验或自身错误", "选择隐藏信息或最小 patch 并复测"])
)