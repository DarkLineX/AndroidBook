# -*- coding: utf-8 -*-
"""新增：ART 与 Android Framework 运行时（10 讲）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from advlib import P, UL, OL, TBL, CODE, NOTE, PLAIN, FLOW, chapter

# ── RT01 ─────────────────────────────────────────────
chapter(
    "rt01-art.html", "RT01", "ART 总览：dex2oat、AOT/JIT 与解释器",
    "从 dex 到机器码，看清 Android 运行时的执行流水线",
    'Dalvik 时代 dex 主要靠解释器执行，ART 则把编译提前到安装/空闲时，并结合运行时 JIT 与解释器。很多逆向现象——为什么 so 里找不到 Java 逻辑、为什么方法会突然“变形”、为什么 oat 文件跟源码对不上——都与这条流水线有关。',
    '把 ART 想成一家餐厅：dex 是菜谱，dex2oat 是提前做好的半成品（AOT），JIT 是高峰期的现炒，解释器是应急手炒。客人点菜时，ART 会选择最快能上菜的那种。',
    [
        ("从 Dalvik 到 ART", [
            P('Android 5.0 起默认使用 ART 取代 Dalvik。Dalvik 使用基于寄存器的 DEX 字节码，通过解释器执行，JIT 仅做热点加速；ART 保留 DEX 作为输入格式，但增加 AOT 编译、GC 改进和多线程支持，后续版本又把 JIT、profile-guided optimization 和云端配置重新引入，形成 AOT + JIT + 解释器的混合模式。'),
            P('对逆向来说，这意味着 Java 代码不一定以 dalvik 字节码“原样”留在 apk 里：系统可能在安装或空闲时把它编译成 oat 文件，运行时执行的是 Quick 机器码或内联缓存，分析方法要同时覆盖 dex、oat 和内存中的 ArtMethod。'),
        ]),
        ("dex2oat 与 oat 文件", [
            P('<code>dex2oat</code> 读取一个或多个 dex，按编译过滤器生成 oat 文件。常见过滤器：<code>verify</code>（只验证）、<code>quicken</code>（旧版本，部分指令改写）、<code>speed</code>（全优化）、<code>speed-profile</code>（按 profile 只编热点）、<code>interpret-only</code>、<code>space-profile</code> 等。不同 Android 版本支持的过滤器不同，可用 <code>adb shell cmd package compile --help</code> 查看。'),
            P('oat 文件本身是一个 ELF 包装，里面包含 <code>oatdata</code> 符号对应的 OatFile 数据（dex 文件、类与方法元数据、编译后的机器码）和 <code>oatexec</code> 段（可执行代码）。较新版本采用 vdex + oat + art 的拆分：vdex 保存 dex 与验证结果，art 保存镜像或引导信息，不要把它们与 apk 里的原始 dex 混为一谈。'),
            CODE('查看 oat / dex 的常用工具', '''adb shell cmd package compile -m speed -f com.example.app
adb shell cmd package compile --help
oatdump --oat-file=/system/framework/arm64/boot.oat 2>/dev/null | head
dexdump -f classes.dex | head'''),
        ]),
        ("解释器、JIT 与 AOT 的协作", [
            P('方法第一次被调用时，ART 根据 ArtMethod 的入口决定走解释器、JIT 编译代码还是 AOT 代码。解释器逐条执行 dex 指令；JIT 收集热点后编译成内存中的机器码；AOT 则是安装/空闲时由 dex2oat 生成的持久化机器码。配置由系统属性、profile 文件和编译过滤器决定。'),
            TBL(['执行方式', '产物位置', '触发条件', '逆向意义'], [
                ['解释器', '内存中的解释器状态', '未编译、验证后直接执行', '可 hook 解释器入口观察 dex 指令'],
                ['JIT', '内存中的 JitCode', '运行时热点方法', '代码不在文件里，需动态定位'],
                ['AOT', 'vdex/oat 文件', '安装、idle 编译、speed-profile', '可静态分析 oat 与 ArtMethod 元数据'],
                ['基线/配置编译', 'vdex+oat', '云端或 profile 驱动', '部分方法优化，行为可能与 AOT 不同'],
            ]),
        ]),
        ("启动镜像与类预加载", [
            P('系统启动时 loader 会加载 <code>boot.art</code>/<code>boot.oat</code> 等启动镜像，里面是预加载的 Java 类与对象，能加快 App 启动。不同 Android 版本镜像路径与格式变化较大；分析系统类时，可用 <code>adb shell ls /system/framework/</code> 查看实际文件，不要照搬旧教程路径。'),
            P('启动镜像中的对象在 zygote fork 后共享（写时复制），所以修改核心类或镜像会产生全局影响；做研究时优先在可恢复的模拟器/测试机上进行。'),
        ]),
        ("编译开关与调试命令", [
            P('常用调试手段：<code>cmd package compile -m speed -f 包名</code> 强制编译；<code>cmd package compile -m verify -f 包名</code> 只验证；<code>cmd package clear 包名</code> 清编译产物；<code>adb shell setprop dalvik.vm.usejit true</code>（属性名因版本而异）控制 JIT。查看 App 的 dexopt 状态可用 <code>dumpsys package 包名 | grep -i dexopt</code>。'),
            NOTE('不要在生产设备上随意清空/重建系统包编译产物；调试前记录原始过滤器与 profile 状态，避免影响系统稳定性。'),
        ]),
        ("如何观测一次方法执行", [
            P('想确认某个 Java 方法到底走解释器还是 AOT，可以从 ArtMethod 的入口指针和 quick 代码段判断，或者在方法入口 hook 观察调用栈。更简单的方法是看 <code>logcat -s art</code> 与 <code>cmd package dump-profiles</code>：profile 会记录热点方法，配合 oatdump 能看到哪些方法被编译进了 oat。'),
            P('如果反编译 apk 的逻辑与运行时行为不一致，先怀疑：代码从网络/内存动态加载、AOT 内联改变了调用栈、R8 优化改了方法名或删了分支。逐一排除后再下结论。'),
        ]),
        ("逆向工作流中的 ART 视角", [
            OL([
                '先看 APK 里的 dex：确认是否为原始业务 dex，是否有多 dex、是否整体加密。',
                '看运行时加载了什么：hook DexFile/InMemoryDexClassLoader，记录 dex 路径与大小。',
                '看方法怎么执行：是解释器还是编译代码，是否有方法被内联。',
                '需要看编译结果：取 vdex/oat 用 oatdump 分析，或动态 dump 内存中的 ArtMethod。',
                '最后再回到业务逻辑，不要一开始就陷进 ART 源码细节。',
            ]),
        ]),
    ],
    [
        'ART 与 Dalvik 最大的执行模型差别是什么？',
        'oat 文件与 vdex 文件分别保存什么？',
        'speed 与 speed-profile 编译过滤器的区别是什么？',
        '为什么同一个方法在不同设备上可能表现不同？',
        '反编译逻辑与运行时不一致时，应该优先排查哪些因素？',
    ],
    'ART 的核心是“多种执行方式并存”：dex 是输入，AOT/JIT/解释器决定实际执行形态。逆向前先确认你在看哪一层产物，才能选对静态分析还是动态观测。',
    ("rt01_art", "ART 执行形态选择", "dex → 验证/编译 → 解释器 / JIT / AOT → 运行时",
     ["确认 APK 中的 dex 是否完整、是否加密", "查看 dexopt 状态与编译过滤器", "判断目标方法走解释器、JIT 还是 AOT", "需要时用 oatdump/vdex 工具静态分析", "用动态 Hook 验证实际执行路径"])
)

# ── RT02 ─────────────────────────────────────────────
chapter(
    "rt02-art-isa.html", "RT02", "ART 指令、Quick 代码与桥接",
    "dex 字节码是怎么变成机器码的，反编译时该看哪一层",
    'ART 里存在两套“代码”：输入的 DEX 字节码和编译后的 Quick 机器码。理解两者如何对应、方法入口如何分派、解释器与编译代码如何互相调用，能解释很多 Hook 现象，也能帮你在混淆/脱壳场景中找到真正的指令。',
    'DEX 像通用菜谱，Quick 代码是按本机厨房翻译好的操作步骤。桥接就是两套厨师之间的传菜口：谁在什么寄存器里放参数、返回地址放哪，必须按约定来。',
    [
        ("DEX 字节码与寄存器模型", [
            P('DEX 是寄存器机，方法声明的寄存器数包括参数和局部变量，指令如 <code>invoke-virtual</code>、<code>iget</code>、<code>sget</code>、<code>move-result</code> 都操作寄存器编号。与 JVM 的栈机不同，DEX 指令更贴近寄存器分配，反编译时变量与寄存器对应关系需要结合类型分析恢复。'),
            P('常见指令族：方法调用（invoke-*）、字段访问（iget/iput/sget/sput）、数组操作、分支（if-*、goto、switch）、异常（throw、move-exception）、类型转换与检查（check-cast、instance-of）。ART 验证器会检查寄存器类型与指令合法性，这也是脱壳时 dex 修复不完整会启动失败的原因之一。'),
        ]),
        ("Quick 代码与调用约定", [
            P('dex2oat 把 DEX 编译成 ART 的 Quick 机器码（不是直接输出标准 C 调用约定的函数）。Quick 代码使用 ART 的入口约定：参数通过核心寄存器/栈传递，隐含的 <code>ArtMethod*</code> 在特定寄存器中，便于运行时定位当前方法和做栈遍历。具体寄存器映射随架构和版本变化，阅读 ART 源码时以 <code>quick_entrypoints_*.S</code> 为准。'),
            P('这意味着 Java 方法的机器码和普通 C 函数不一样：不能简单按 AAPCS 找参数，也不能把 Quick 代码当独立函数调用。做 native 侧分析时，先判断这是 JNI 边界（标准 AAPCS）还是 ART 内部入口（Quick 约定）。'),
        ]),
        ("解释器与运行时入口", [
            P('ART 解释器用一段汇编入口保存寄存器，再进入 C++ 解释器循环逐条分发 DEX 指令。每条或每类指令有对应处理函数，方法调用、字段访问、同步块、异常抛出等通过运行时入口（entrypoints）完成。不同 Android 版本解释器实现有差异，但“保存现场 → 取指 → 分发 → 更新 PC/寄存器”的结构稳定。'),
            P('如果 Hook 点是解释器入口，可以观察尚未编译的方法执行；但热点方法可能被 JIT 替换入口指针，导致只 Hook 解释器漏掉后续调用。更稳的办法是 hook 目标方法本体或同时观察 ArtMethod 入口变化。'),
        ]),
        ("桥接与内联", [
            P('解释器与编译代码之间的调用需要桥接：解释器调用 AOT 方法时走 compiled code 入口；编译代码调用解释器方法时走 interpreter bridge；还有 JNI bridge 处理 Java/native 转换。桥接代码会设置栈帧、保存寄存器、处理返回值与异常，栈回溯工具依赖这些帧信息。'),
            P('JIT/AOT 优化会内联小方法、去虚化、消除临时对象，导致运行时栈上看到的调用关系与源码不同。反混淆/逆向时若发现某个方法“消失”或调用栈缺层，先检查是否被内联；可通过关闭优化、使用解释模式或 hook 调用点来验证。'),
        ]),
        ("去优化与栈替换", [
            P('当调试器、JVMTI 或 Hook 框架需要观察/修改正在执行的方法时，ART 会把帧去优化到解释器，或替换方法入口。这个过程涉及 StackVisitor、Instrumentation、deoptimization 等技术，也是 LSPosed/LSPlant 等框架能生效的基础。理解它有助于排查“Hook 后崩溃/栈损坏/只生效一次”的问题。'),
            P('与之相关的概念还有 <code>nterp</code>（ART 的快速解释器实现）、<code>instrumentation</code> 标志和 <code>runtime call</code>。不同 Android 版本对调试和 Hook 的支持差异较大，做工具时应以目标版本的 AOSP 源码为准。'),
        ]),
        ("如何读 ART 相关代码", [
            UL([
                '<strong>先看 Java/Kotlin 源码</strong>：AOSP 的 <code>art/runtime/</code> 与 <code>libdexfile/</code> 是核心。',
                '<strong>区分入口类型</strong>：interpreter entry、quick entry、JNI dlsym 入口，各有寄存器约定。',
                '<strong>查版本差异</strong>：阅读 Android 14/15/16 的 <code>art/runtime/arch/</code> 汇编入口，不要拿旧文章套新版本。',
                '<strong>用日志/trace 验证</strong>：在方法入口打印 <code>ArtMethod*</code> 和 dex pc，确认当前执行层。',
                '<strong>结合 oatdump</strong>：看方法对应的编译代码偏移与内联信息。',
            ]),
        ]),
        ("实战：观察一个方法的执行层", [
            P('准备一个可调试 App，在目标方法内打印调用栈或使用 Frida hook：先在 Java 层 hook 方法，看 native 栈里入口地址落在解释器、JIT 代码区还是 oat 映射区。也可以在 <code>cmd package compile -m verify</code> 强制解释执行后对比行为；若结果不同，说明问题与编译优化相关。'),
            NOTE('不要把所有“行为不一致”都归因于 ART 优化：先排除动态加载、网络开关、设备属性差异，再对比执行模式。'),
        ]),
    ],
    [
        'DEX 的寄存器模型与 JVM 栈模型有什么区别？',
        'Quick 代码的调用约定和普通 C 函数有什么不同？',
        '为什么只 Hook 解释器入口会漏掉后续调用？',
        '方法内联会如何影响调用栈和逆向分析？',
        '去优化在 Hook/调试中扮演什么角色？',
    ],
    'ART 内部有两套代码和三套入口：DEX 字节码、Quick 机器码，以及解释器/JIT/AOT 之间的桥。分析时先确认执行层，再选反编译、oatdump 或动态 Hook，能少走很多弯路。',
    ("rt02_code", "DEX 到 Quick 的执行路径", "DEX 字节码 → 验证 → 解释器/JIT/AOT → 桥接调用",
     ["确认目标方法是 Java 还是 native", "判断当前执行层：解释器、JIT 还是 AOT", "按对应约定理解参数与入口", "需要时去优化或切换解释模式验证", "用栈回溯与 Hook 交叉确认"])
)

# ── RT03 ─────────────────────────────────────────────
chapter(
    "rt03-art-object.html", "RT03", "ART 对象布局、句柄与 GC",
    "看懂堆里的 Java 对象，理解引用与内存管理",
    '在 native 层 dump 内存、写 Hook 或分析壳时，绕不开 ART 的堆对象：一个 String 有多大？对象头里存了什么？JNI 的 jobject 到底指向对象还是句柄？GC 压缩后对象地址为什么会变？这一讲把对象布局、引用和 GC 串起来。',
    'Java 对象像快递包裹：箱子外面的标签（对象头）写着“这是哪个类、锁状态”，箱子里放字段。GC 是搬运工，会把包裹挪到新货架，所以别人不能长期直接记箱子地址，得用“取件码”（句柄）。',
    [
        ("堆的分区与管理", [
            P('ART 堆由多个 Space 组成：ImageSpace（启动镜像）、ZygoteSpace、MainSpace、LargeObjectSpace 等，具体组合随版本变化。对象分配走 TLAB（线程本地分配缓冲）和 region space，GC 负责回收并可能在并发标记压缩阶段移动对象。'),
            P('堆大小、GC 类型和日志可以用 <code>adb shell setprop</code> 或 <code>logcat -s art</code> 观察；开发阶段也可用 <code>am dumpheap</code> 导出 hprof 再用 MAT/Android Studio 分析。逆向时如果看到对象地址在两次 dump 间变化，首先考虑 GC 移动而非程序修改。'),
        ]),
        ("对象头：klass 与 monitor", [
            P('ART 对象在 64 位下通常以 <code>Object*</code> 对齐，头部包含指向 Class 的 <code>klass_</code> 指针和 <code>monitor_</code> 字段（锁状态）。如果在镜像空间，klass 可能带低位标记；开启读屏障/压缩 GC 时，引用字段也可能带标记位。不同 Android 版本在对象头布局、地址对齐和压缩指针方面有差异。'),
            P('拿到一个 <code>mirror::Object*</code> 后，先读 klass 指针确认类型，再按该类的字段布局读成员。字段偏移来自类链接结果，不应硬编码；可以用 JVMTI/调试接口或动态脚本在运行时获取。'),
        ]),
        ("字符串、数组与类对象", [
            UL([
                '<strong>String</strong>：包含 length、hash、压缩/非压缩字符数据。Android 版本不同，可能直接内联或引用 byte[]/char[]，读取时要注意编码与压缩标志。',
                '<strong>Array</strong>：对象头后是 length，再跟元素数据；元素为引用时按压缩/非压缩引用宽度读取。',
                '<strong>Class</strong>：mirror::Class 对象保存方法、字段、继承关系和 vtable，是反射、JNI 和 Hook 的关键入口。',
                '<strong>ArtMethod</strong>：虽然常作为对象或数组元素存在，但保存方法元数据与入口指针，是 Hook 改写的核心目标。',
            ]),
        ]),
        ("JNI 引用与句柄", [
            P('JNI 里的 <code>jobject</code> 不是裸 <code>Object*</code>，而是间接引用/句柄，具体实现可能是 HandleScope 中的槽位、IndirectRef 表等。这样做是为了让 GC 移动对象时更新引用，并区分 local/global/weak global 引用。'),
            P('LocalRef 只在当前 JNI 调用/线程的局部作用域有效，返回前要 <code>DeleteLocalRef</code> 或确保作用域结束；GlobalRef 需显式释放；缓存 <code>jobject</code> 时不能长期保存 LocalRef。ReferenceTable 溢出/泄露是 JNI 崩溃和内存增长的常见原因。'),
            TBL(['引用类型', '生命周期', '跨线程', '常见错误'], [
                ['LocalRef', '当前 JNI 调用/局部作用域', '否', '缓存到全局、未及时释放导致表溢出'],
                ['GlobalRef', '直到 DeleteGlobalRef', '是', '忘记释放或跨进程句柄'],
                ['WeakGlobalRef', 'GC 不保护', '是', '直接使用前未检查是否被回收'],
            ]),
        ]),
        ("GC 算法与读屏障", [
            P('ART 的 GC 从早期的标记清除/复制，发展到并发标记压缩（CMC）、分代并发复制（CC）等。并发 GC 通过读屏障（read barrier）保证应用线程看到一致对象图；这意味着同一次对象访问在启用主动读屏障时可能触发 slow path。'),
            P('分析 native 层异常时，若访问对象发生在 GC 压缩期间而没有正确持有句柄/屏障，可能出现指针失效或崩溃；壳/工具在 native 层直接缓存 <code>Object*</code> 是高风险行为。'),
        ]),
        ("内存观测工具", [
            P('常用观测：<code>adb shell dumpsys meminfo 包名</code> 看整体占用；<code>adb shell am dumpheap 包名 /data/local/tmp/heap.hprof</code> 导出堆；<code>logcat -s art</code> 看 GC 日志；Frida 的 Java API 或 JVMTI 读取对象与类信息。'),
            NOTE('dump 内存对象前先确认目标对象类型和是否被 GC 移动；不要在两次采集之间依赖原始地址做对比，除非使用了不移动的句柄或暂停了 GC。'),
        ]),
        ("对脱壳与 Hook 的意义", [
            P('壳的内存脱壳常需要扫描堆中的 dex 镜像或类对象；Hook 框架常修改 ArtMethod 或 vtable；GC 分析能帮你判断某个字符串/字节码对象是否仍在堆中。理解对象头与引用方式，才知道为什么“在 native 里拿到的 jobject 不能直接当指针用”，以及为什么某些字段偏移在不同 Android 版本会变。'),
        ]),
    ],
    [
        'ART 对象头里通常有哪些信息？为什么不能硬编码字段偏移？',
        'LocalRef、GlobalRef、WeakGlobalRef 的生命周期有什么区别？',
        '为什么 JNI 的 jobject 不是裸 Object 指针？',
        'GC 压缩移动对象会对 native 层缓存产生什么影响？',
        '如何在不依赖原始地址的情况下观测堆对象？',
    ],
    'ART 对象由对象头、字段和类型信息组成，引用通过句柄与 GC 屏障管理。做 native 层分析时只读、按类型解释，并尊重引用作用域与 GC 行为，才能避免“拿到指针却读错/用完就崩”的问题。',
    ("rt03_obj", "ART 对象与引用访问", "确认类型 → 读对象头 → 按布局读字段 → 通过句柄持有引用 → 注意 GC 移动",
     ["拿到对象引用或镜像地址", "读取 klass 确认类型与字段布局", "区分 Local/Global 引用作用域", "按类型解释 String/Array/Class 等结构", "跨 GC 或跨线程时使用合法句柄"])
)

# ── RT04 ─────────────────────────────────────────────
chapter(
    "rt04-classload.html", "RT04", "类加载、ClassLoader 与 DEX 打开",
    "从 dex 文件到内存中的类，追踪动态加载的链路",
    '为什么同一个类在不同 ClassLoader 里不一样？为什么换一个 ClassLoader 找不到方法？为什么壳能在启动后再加载 dex？答案都在 ART 的类加载链路：DexFile 打开、ClassLinker 查找、验证链接、初始化。',
    '类加载像查档案：先问爹（父 ClassLoader），再查自己的档案柜（dex），找到后登记（link）、核验、最后才启用（init）。谁手上有哪本档案，决定你能查到什么。',
    [
        ("ClassLoader 层次", [
            P('Android 的 ClassLoader 形成了若干层次：BootClassLoader（系统核心类）、PathClassLoader（已安装 App 的 dex/oat）、DexClassLoader（外部 dex/jar）、InMemoryDexClassLoader（内存中的 dex 字节）以及各 ROM/插件框架的自定义 ClassLoader。每个 ClassLoader 可以关联多个 DexFile，并拥有自己的命名空间。'),
            P('双亲委派的目的是避免核心类被替换，但 Android 的 PathClassLoader 在加载已安装 App 时仍会遵循委派。插件化和壳经常打破/利用这个顺序：自定义 ClassLoader 先加载自己的 dex，再把类交给父加载器。分析类冲突时先看是哪个 ClassLoader 加载的。'),
        ]),
        ("DexFile 的打开与加载", [
            P('在 Java 层，<code>DexClassLoader</code> 最终调用 native 的 <code>openDexFile</code>（或 <code>OpenMemory</code>）创建 <code>DexFile</code>，内部解析 dex 头、验证魔数与校验和，注册到 runtime 的 DexFile 列表。较新版本中 <code>DexFile</code> 不再是 Java 对象直接持有，而是通过 cookie/指针由 libdexfile 管理。'),
            P('壳常用的入口：<code>DexClassLoader</code>、<code>InMemoryDexClassLoader</code>、<code>DexFile.loadDex</code>、自定义 native <code>openDexFile</code> 或直接调用 <code>ClassLinker::DefineClass</code>。Hook 这些入口可以抓取解密后的 dex 文件或内存缓冲区。'),
        ]),
        ("类查找、链接与初始化", [
            P('ClassLinker 先按描述符在当前 DexFile/ClassLoader 查找，再走父加载器；找到类定义后分配 <code>mirror::Class</code>，解析父类与接口，执行验证、准备、解析（方法/字段引用），最后在首次主动使用时执行 <code>&lt;clinit&gt;</code> 初始化。链接失败可能抛 <code>VerifyError</code>、<code>NoClassDefFoundError</code>、<code>ClassNotFoundException</code>。'),
            P('类验证器会检查字节码类型安全、寄存器边界、跳转目标等；壳如果解密出的 dex 被修改过校验和或字节码不完整，最容易在这一步失败。定位启动崩溃时看异常栈开头是哪个类、哪个 dex。'),
        ]),
        ("DexCache 与方法解析", [
            P('ClassLinker 为每个 dex 维护 <code>DexCache</code>，缓存解析后的类、方法、字段和字符串。解析方法引用时，根据 dex 中的 method_id 找到所属类，再解析为 <code>ArtMethod*</code>；后续调用走 ArtMethod 的入口。'),
            P('Hook 方法时改的是 ArtMethod 的 entry point 还是编译代码，会影响后续解析结果；动态替换 dex 的方法定义则可能导致同一方法存在不同版本，需清空或绕开 DexCache，否则看到的还是旧实现。'),
        ]),
        ("自定义 ClassLoader 与插件化", [
            P('插件化/热修复框架常继承 <code>ClassLoader</code>，重写 <code>findClass</code>/<code>loadClass</code>，把插件 dex 的路径或字节数组插进加载链；有的会合并宿主与插件的 DexClassLoader。这也带来资源加载、so 库路径、父加载器里同名类的冲突问题。'),
            P('逆插件 App 时，先 hook <code>ClassLoader.loadClass</code> 和 <code>DexFile</code> 构造/加载方法，打印加载器实例、dex 路径、类名和调用栈，通常能快速拿到插件 dex 位置与加载顺序。'),
        ]),
        ("与模块/LSPosed 的 ClassLoader 区别", [
            P('LSPosed 等模块框架会把模块 dex 加载到目标进程，并用独立 ClassLoader/命名空间隔离模块类，避免污染宿主；具体机制见第六部 L04。逆向时如果发现进程里多出不认识的 ClassLoader，或类由非 App ClassLoader 加载，先查模块、插件和壳，不要直接判定为恶意。'),
            P('模块 ClassLoader 中的类通常不能直接被宿主类引用，需要通过 hook/反射桥接。理解这一点能避免“我明明 Hook 到了却拿不到类”的问题。'),
        ]),
        ("观测类加载的实用方法", [
            OL([
                'Frida hook <code>java.lang.ClassLoader.loadClass</code> 的各个重载，过滤目标包名。',
                'Hook <code>dalvik.system.DexClassLoader</code>/<code>InMemoryDexClassLoader</code> 构造与 <code>DexFile</code> 打开方法，记录路径和字节长度。',
                '看 logcat 中 <code>ClassLoader</code>/<code>dex2oat</code>/ART 的报错，定位 verify/classnotfound。',
                '在 native 层 Hook <code>ClassLinker::FindClass</code>/<code>DefineClass</code>（需符号或指纹定位），追踪类来源。',
                '记录类名、ClassLoader 实例、dex 路径与调用栈，建立对照表。',
            ]),
        ]),
    ],
    [
        'PathClassLoader 与 DexClassLoader 有什么区别？各自适合什么场景？',
        '双亲委派在插件化/壳里是如何被利用或打破的？',
        'dex 验证失败会抛出什么异常？常见原因是什么？',
        'DexCache 为什么会影响动态替换类的效果？',
        '如何区分进程里的 ClassLoader 是宿主、插件、壳还是模块框架？',
    ],
    '类加载链路的关键是“哪个 ClassLoader、哪个 DexFile、走到哪一步失败”。Hook 加载入口与 loadClass、看异常栈和 ClassLoader 归属，就能把动态加载、插件和壳的行为串起来。',
    ("rt04_cls", "类加载与动态 dex 观测", "ClassLoader → DexFile 打开 → 查找/链接/验证 → 初始化",
     ["记录目标进程的 ClassLoader 列表", "Hook loadClass 与 DexFile 打开入口", "捕获 dex 路径或内存字节", "跟踪目标类的加载器与失败异常", "核对 DexCache 与后续方法解析"])
)

# ── RT05 ─────────────────────────────────────────────
chapter(
    "rt05-dispatch.html", "RT05", "方法调用、虚表与 Hook 点",
    "ArtMethod 里有什么，invoke 指令怎么找到最终实现",
    'Java 层 Hook 看似只是“替换方法”，但 ART 的方法分派涉及 ArtMethod、vtable/IMT、内联缓存和去优化。理解这些结构，才能解释为什么有的方法 Hook 一次就失效、为什么接口调用和虚调用需要不同处理、为什么改 entry point 不一定生效。',
    'ArtMethod 像一张员工工牌：上面写着姓名、部门、权限和“上班走哪个门”（入口指针）。虚表是部门花名册，接口方法则像共享工位。换工牌或换花名册，效果完全不同。',
    [
        ("ArtMethod 的关键字段", [
            P('ArtMethod 保存方法的声明类、dex 方法索引、访问标志、dex 代码项偏移、热点计数、入口指针（quick/JIT/interpreter）、以及去优化相关字段。具体字段顺序和各 Android 版本紧密相关，写工具时应通过符号/偏移探测或使用成熟框架，而不是硬编码旧版本布局。'),
            P('访问标志（public/private/static/final/synchronized/native/abstract/constructor 等）决定方法分派与优化方式；native 方法还会关联 JNI 函数指针，<code>RegisterNatives</code> 会更新它。Hook 前先打印这些标志，能避免改错对象。'),
        ]),
        ("虚表、IMT 与分派", [
            P('类链接时为每个类建立 vtable，按父类虚函数顺序填充，子类重写会替换对应槽位；接口方法通过 IMT（Interface Method Table）或较新的方法分派机制查找。调用 <code>invoke-virtual</code> 时运行时根据对象的实际类查 vtable；<code>invoke-interface</code> 走接口分派；<code>invoke-direct/static/super</code> 更直接，通常由解析结果决定目标。'),
            P('不同 Android 版本对接口分派优化不同（如 IMT 冲突表、默认方法），不要假设“接口方法一定在固定槽位”。定位接口实现时用动态方式枚举实现类或 hook 分派入口更稳。'),
        ]),
        ("调用点与内联缓存", [
            P('ART 会在调用点使用内联缓存（monomorphic/polymorphic）记录常见类型，直接跳到热点实现；类型变化时回退到慢路径。AOT/JIT 还可能把方法内联进调用者，导致原 ArtMethod 不再出现在栈上。'),
            P('Hook 某个方法却“有时生效有时不生效”时，检查是否被内联、调用是否走了未刷新缓存、或者当前线程执行的是已编译的旧代码。去优化/清入口可以强制回到解释器或新入口，但要注意线程安全与栈帧一致性。'),
        ]),
        ("常见 Hook 手段对照", [
            TBL(['手段', '改动对象', '优点', '风险/局限'], [
                ['替换 ArtMethod 入口', 'entry_point_*', '通用，适合 Java 方法', '需正确处理 Quick/JNI/native 入口与调用约定'],
                ['复制并替换 ArtMethod', '方法结构/类方法表', '可模拟“替换实现”', '类链接、DexCache、内存布局复杂'],
                ['修改 vtable 槽位', '类的 vtable', '精确影响虚调用', '对 direct/static 无效，需找到具体类'],
                ['Instrumentation/去优化', '运行时状态', '与调试接口兼容', '全局影响、性能开销、版本差异大'],
                ['JNI 方法替换', 'native 函数指针/注册表', '只影响 native 方法', '需处理 JNIEnv 与线程'],
            ]),
        ]),
        ("与 LSPosed / LSPlant 的关系", [
            P('LSPosed 的 LSPlant 在 ART 层实现 Java Hook，涉及 ArtMethod 替换、去优化、线程安全与版本适配，具体工程实现见 L02/L03/L07/L08。本讲只建立运行时模型：当框架报告“Hook 失败/崩溃”时，你能判断是 ArtMethod 布局、入口类型、内联还是权限问题。'),
            P('自己写小型 Hook 原型时，优先绑定目标版本的 AOSP 头文件与结构体，并在测试设备上探测字段偏移；不要跨 Android 大版本直接复用偏移，否则很容易把相邻字段改坏。'),
        ]),
        ("为什么改 entry point 会失效", [
            UL([
                '<strong>入口类型不匹配</strong>：把 Quick 入口当 JNI 入口替换，参数/栈约定不同直接崩。',
                '<strong>已被内联</strong>：调用方不再经过目标 ArtMethod 入口。',
                '<strong>缓存了旧指针</strong>：内联缓存或 vtable 仍指向旧入口。',
                '<strong>去优化覆盖</strong>：调试器/JVMTI 触发去优化，入口被改回解释器。',
                '<strong>只改了类方法表</strong>：实际对象来自子类或另一个 ClassLoader。',
                '<strong>线程竞态</strong>：另一个线程正在执行旧入口，修改后需要安全同步。',
            ]),
        ]),
        ("调试方法分派的问题", [
            P('遇到“调用的到底是谁”的问题，可以先打印调用栈（Frida Java bridge 或 native backtrace），再在关键 ArtMethod 上安装入口替换并比较调用次数。若怀疑内联，用 <code>cmd package compile -m verify</code> 切回解释模式复测；若怀疑 ClassLoader，打印 <code>obj.getClass().getClassLoader()</code>。'),
            NOTE('调查 Hook 失效时，一次只改一个变量：先确认执行层（解释/编译），再确认目标 ArtMethod，最后确认入口类型与调用路径。'),
        ]),
    ],
    [
        'ArtMethod 里哪些字段决定方法如何执行？为什么不能跨版本硬编码偏移？',
        'invoke-virtual、invoke-interface、invoke-direct 在分派上有什么区别？',
        '内联缓存和内联优化会如何影响 Hook？',
        '修改 ArtMethod 入口与修改 vtable 槽位各适用什么场景？',
        'Hook 失效时你会按什么顺序排查？',
    ],
    '方法分派的核心是 ArtMethod + vtable/IMT + 调用缓存。Hook 不是简单写一个地址，先确认目标方法、入口类型、是否内联和线程状态，再选替换方案。',
    ("rt05_dispatch", "ART 方法分派与 Hook 定位", "调用指令 → ArtMethod 解析 → vtable/缓存 → 入口执行",
     ["确认目标方法的声明类与访问标志", "判断调用类型：virtual/interface/direct/static", "检查是否内联或走了缓存", "选择合适的 ArtMethod/vtable/JNI Hook 手段", "处理线程安全与去优化后复测"])
)

# ── RT06 ─────────────────────────────────────────────
chapter(
    "rt06-jni.html", "RT06", "JNI 机制与 JNIEnv 调用",
    "Java 与 native 的边界：签名、注册、引用与异常",
    'JNI 是 Android 逆向里最常跨越的边界：Java 方法调用 native，native 又回调 Java。理解 JNIEnv 的函数表、方法签名、RegisterNatives、引用生命周期和异常处理，能让你看懂大多数桥接代码，也能避免写 Hook 时把 JNI 调用搞崩。',
    'JNIEnv 像一台翻译机：Java 和 C/C++ 说不同语言，中间的翻译机提供一套固定按钮（函数指针表）。所有跨语言操作都必须按它的规则来，不能直接抓对方的手。',
    [
        ("JNI 调用边界与函数表", [
            P('JNI 中 <code>JNIEnv*</code> 是一个指向函数表的指针（C++ 里是结构体指针），函数按固定槽位排列，例如 <code>FindClass</code>、<code>GetMethodID</code>、<code>CallObjectMethod</code>、<code>GetStringUTFChars</code> 等。native 函数签名通常以 <code>JNIEnv*</code> 和 <code>jobject</code>/<code>jclass</code> 开头，这就是为什么反编译 native 函数时前两个参数要设成 JNI 类型。'),
            P('JNI 调用有标准调用约定（AAPCS/AAPCS64），所以 JNI 边界函数适合用常规函数指针 Hook；一旦进入 ART 内部 Quick 调用约定，就不能混用签名。'),
        ]),
        ("方法签名与名称", [
            P('JNI 签名用 Java 类型描述符：<code>I</code>=int，<code>J</code>=long，<code>Z</code>=boolean，<code>Ljava/lang/String;</code>=对象，<code>[B</code>=byte[]，<code>()V</code>=无参无返回。静态注册的函数名格式为 <code>Java_包名_类名_方法名</code>，其中下划线和特殊字符会被转义；动态注册则通过 <code>RegisterNatives</code> 传表。'),
            TBL(['Java 类型', 'JNI 签名', 'native 类型'], [
                ['int', 'I', 'jint'],
                ['long', 'J', 'jlong'],
                ['boolean', 'Z', 'jboolean'],
                ['String', 'Ljava/lang/String;', 'jstring'],
                ['byte[]', '[B', 'jbyteArray'],
                ['void', 'V', 'void'],
            ]),
        ]),
        ("RegisterNatives 与动态注册", [
            P('很多 App 和壳用 <code>JNI_OnLoad</code> 调 <code>RegisterNatives</code> 动态注册，隐藏 Java_* 导出。JNINativeMethod 结构包含 <code>{name, signature, fnPtr}</code>，在反汇编里表现为一段字符串指针数组和函数指针数组。Hook <code>RegisterNatives</code> 可以直接打印注册表，拿到 Java 方法与 native 实现的映射。'),
            P('逆向时如果只看到 <code>JNI_OnLoad</code> 导出而没有业务 Java_* 符号，优先在 JNI_OnLoad 里找 <code>RegisterNatives</code> 调用，或者用 Frida hook <code>env->RegisterNatives</code> 的调用点（需要定位函数表或系统库函数）。'),
        ]),
        ("引用管理", [
            P('JNI 局部引用在 native 方法返回时自动释放，但循环里大量创建局部引用可能撑爆引用表，应该及时 <code>DeleteLocalRef</code> 或使用 <code>Push/PopLocalFrame</code>。全局引用跨调用/跨线程有效，必须显式 <code>DeleteGlobalRef</code>；弱全局引用不阻止 GC，使用前要判断非空。'),
            P('把 Java 对象缓存到 C++ 静态变量时，错误做法是保存局部引用或裸指针；正确做法是保存 GlobalRef 或通过句柄/弱引用并在每次使用时转换。很多“偶发崩溃”其实源于引用失效，而不是逻辑错误。'),
        ]),
        ("线程附加与回调 Java", [
            P('native 自己创建的线程要调用 Java 方法，必须先 <code>AttachCurrentThread</code> 获取 JNIEnv，使用完 <code>DetachCurrentThread</code>；Android 上还需要通过 <code>JavaVM*</code> 获取环境，并注意线程不能随意阻塞 JNI 调用。回调 Java 时常用缓存好的 jclass/jmethodID 或 GlobalRef。'),
            P('Hook native 线程里的 JNI 调用，重点看 <code>JavaVM*</code>、<code>JNIEnv*</code> 和线程名；如果回调发生在未附加线程，代码通常会先在 <code>GetEnv</code> 判断再 Attach，这是定位线程来源的好线索。'),
        ]),
        ("异常处理", [
            P('JNI 调用 Java 方法后可能挂起异常，必须用 <code>ExceptionCheck</code>/<code>ExceptionOccurred</code> 检查并清理，否则继续调用其他 JNI 函数行为未定义。C++ 异常不能穿过 JNI 边界抛出，native 崩溃和 Java 异常要分开看 logcat。'),
            P('Hook 返回 Java 对象时要注意局部引用作用域；在 hook 回调里调用原函数返回 jobject 后，如果需要跨作用域保存，要转成 GlobalRef，避免 GC 后指针悬空。'),
        ]),
        ("常见 JNI 崩溃与排查", [
            UL([
                '<strong>引用表溢出</strong>：日志出现 <code>JNI ERROR (app bug): local reference table overflow</code>，检查循环内局部引用。',
                '<strong>方法/字段 ID 错误</strong>：<code>NoSuchMethodError</code>/<code>NoSuchFieldError</code>，核对签名和 ClassLoader。',
                '<strong>线程未附加</strong>：<code>JNI DETECTED ERROR IN APPLICATION: thread not attached</code>。',
                '<strong>CheckJNI 报错</strong>：开启 CheckJNI 后能捕获引用误用、数组越界、非法 JNI 调用。',
                '<strong>异常未处理</strong>：Java 层抛异常后 native 继续调用 JNI，导致未定义行为或二次崩溃。',
            ]),
        ]),
    ],
    [
        'JNIEnv 是什么？为什么 native 函数前两个参数通常固定？',
        '静态注册与动态注册的 JNI 函数名/入口有什么区别？',
        'LocalRef、GlobalRef 的使用场景和常见错误是什么？',
        'native 线程回调 Java 前需要做什么？',
        'JNI 调用后不检查异常会发生什么？',
    ],
    'JNI 的关键是边界规则：签名要对、引用要有作用域、线程要附加、异常要检查。掌握 RegisterNatives 和 JNIEnv 函数表后，Java 与 native 之间的调用关系就能被完整追踪。',
    ("rt06_jni", "JNI 调用与追踪", "Java 调用 native → JNIEnv 函数 → 引用与异常检查 → native 回调 Java",
     ["确认 native 方法是静态还是动态注册", "按签名解析参数与返回类型", "跟踪 JNIEnv 调用与引用创建", "检查线程附加与异常状态", "Hook JNI 边界并验证引用生命周期"])
)

# ── RT07 ─────────────────────────────────────────────
chapter(
    "rt07-jvmti.html", "RT07", "JVMTI、调试接口与内存遍历",
    "用系统调试能力看类、方法与对象，而不只靠 Hook",
    '除了 Frida Hook，ART 还提供 JVMTI、JDWP 等标准调试接口（受 debuggable/profileable 等条件限制）。这些接口能枚举已加载类、方法、对象、线程，设置断点，也能在脱壳与内存分析中作为“低侵入”观测手段。',
    'JVMTI 像给运行时开了一间观察室：不用在代码上到处贴胶带（Hook），而是通过官方窗口点名查看某个类、对象或线程的状态。前提是应用允许你进观察室。',
    [
        ("Android 上的调试接口", [
            P('常见接口包括 JDWP（Java Debug Wire Protocol）、JVMTI（JVM Tool Interface）和 DDM/Android Studio 调试桥。ART 对 JVMTI 的支持从 Android 8 左右开始完善，通常要求应用可调试（<code>debuggable=true</code>）或系统授权；不同版本对 profileable/debuggable 的限制不同。JDWP 默认在 debuggable 应用启动时开启，可通过 <code>adb jdwp</code> 查看进程。'),
            P('调试接口的价值在于“不改目标代码也能观测”：枚举类、读取字段、抓取堆栈、设置方法断点。但 debug 标志本身会被 App 检测，测试时可用可调试包或在测试设备上授权，不要在生产环境使用。'),
        ]),
        ("JVMTI agent 的加载与能力", [
            P('JVMTI agent 一般是一个 native 库，通过 <code>Agent_OnAttach</code> 或启动参数加载，获取 <code>jvmtiEnv*</code> 后添加能力（can_tag_objects、can_get_loaded_classes、can_generate_method_entry_events 等）。Android 上直接把 agent 塞进普通 App 较麻烦，常见做法是在可调试包中加载，或通过 <code>wrap.sh</code>/系统属性配合调试构建。'),
            P('能力不是想要就有：需要在 AddCapabilities 时申请，运行时返回 JVMTI_ERROR_UNSUPPORTED_VERSION 或 NOT_AVAILABLE 通常是版本/权限不足。先打印支持的能力列表，再设计功能。'),
        ]),
        ("枚举类、方法与字段", [
            P('通过 <code>GetLoadedClasses</code> 可以拿到所有已加载类（jclass 数组），再用 <code>GetClassSignature</code>、<code>GetClassMethods</code>、<code>GetMethodName</code>、<code>GetMethodDescriptor</code> 建索引。结合 ClassLoader 信息可以区分宿主、插件和系统类。'),
            P('字段读取用 <code>GetFieldID</code> + <code>GetObjectField/GetIntField</code> 等；静态字段用 <code>GetStaticFieldID</code>。注意字段访问要遵守线程暂停/安全点，否则可能读到不一致状态。'),
        ]),
        ("对象遍历与 Tagging", [
            P('JVMTI 提供堆遍历接口（FollowReferences、GetObjectsWithTags 等），可以按类/引用关系找对象。给对象打 tag 后可以在后续回调中识别同一对象；但堆遍历开销大且受 GC 影响，适合短时定位而不是常驻。'),
            P('在脱壳场景，可以用 JVMTI 枚举所有 ClassLoader 与已加载类，再扫描对应 DexFile/内存区域找 dex 头；比盲扫整个进程映射更聚焦，也减少崩溃风险。'),
        ]),
        ("断点、方法事件与栈遍历", [
            P('JVMTI 支持设置方法入口/出口事件、断点、单步、异常事件等。方法事件能看到类与方法、线程、jmethodID，但高频方法会产生大量事件，应过滤后启用。也可以用 <code>GetStackTrace</code> 在回调中获取 Java 栈帧。'),
            P('与 Hook 对比：JVMTI 事件由 ART 主动通知，语义清晰但性能开销大、依赖调试能力；Hook 更轻量但更易被检测/破坏。定位阶段可用 JVMTI，批量运行时再换 Hook。'),
        ]),
        ("内存扫描与 DEX 定位", [
            P('结合 JVMTI 与 native 内存扫描：先用 JVMTI 拿到目标 ClassLoader 与 DexFile 相关对象/字段，再在 /proc/self/maps 里找对应匿名或映射区域，搜索 <code>dex\\n03x\\0</code> 魔数与合法 dex 头。找到候选后校验 header_size、file_size、string_ids_off 等字段是否合理，再交给重建工具。'),
            P('注意 JVMTI 本身可能触发去优化或暂停线程，扫描时尽量缩小范围、保存原始文件，避免在关键业务线程上长时间停顿。'),
        ]),
        ("限制、风险与合规", [
            UL([
                '<strong>可调试限制</strong>：release 包通常不能开 JDWP/JVMTI，强行修改 debug 标志可能触发签名/完整性检测。',
                '<strong>版本差异</strong>：不同 Android 版本对 JVMTI 能力与调用时机支持不同，需以 AOSP 文档为准。',
                '<strong>性能与停顿</strong>：堆遍历、单步、方法事件开销大，可能引发 ANR。',
                '<strong>可检测性</strong>：调试状态、JDWP 线程、agent 库都可能被检测。',
                '<strong>合规</strong>：仅用于自有应用、授权测试与学习研究。',
            ]),
        ]),
    ],
    [
        'JVMTI 与 JDWP 分别是什么？Android 上有什么启用限制？',
        'JVMTI 枚举类和对象时需要注意什么性能问题？',
        '如何使用 JVMTI 配合内存扫描定位内存 dex？',
        'JVMTI 事件和 Frida Hook 各适合什么场景？',
        '调试接口容易被哪些方式检测？',
    ],
    'JVMTI 是 ART 提供的“官方观察窗”，适合类/对象/线程的低侵入枚举与方法事件观测。它受 debuggable 和版本能力限制，开销也不小，定位清楚后通常还是回到 Hook 或静态分析做规模化处理。',
    ("rt07_jvmti", "JVMTI 观测流程", "确认可调试 → 加载 agent → 添加能力 → 枚举/事件 → 内存定位",
     ["确认目标应用的 debuggable/profileable 状态", "加载 JVMTI agent 并查询可用能力", "枚举已加载类、方法与 ClassLoader", "按需启用方法事件或堆遍历", "结合内存扫描定位 dex 或关键对象"])
)

# ── RT08 ─────────────────────────────────────────────
chapter(
    "rt08-dex-rebuild.html", "RT08", "ART 内存 DEX 重建与回填",
    "从零散内存到可反编译的 dex，壳分析的关键一步",
    '壳可以把 dex 加密、拆分、甚至只在内存中拼接后交给 ART。要静态分析这些代码，就需要从内存或 DexFile 对象还原出可用的 dex。这一讲聚焦“还原与修复”：怎么找 dex 头、怎么判断完整性、怎么修复被拆开的段，以及怎么与现有脱壳工具配合。',
    '内存里的 dex 像被撕碎又重新拼起来的文件：可能缺页、header 被改、类定义被单独抽走。你要做的是找到碎片、核对尺寸、补回结构，让它重新能被 dexdump/jadx 读懂。',
    [
        ("壳怎么处理 dex", [
            P('常见方式：整体加密（启动时解密到内存或文件）、类抽取（dex 只保留类声明/壳代码，方法体在别处或运行时回填）、多 dex 拆分加载、动态拼接（内存中组装 dex 后通过 InMemoryDexClassLoader/DexFile 打开）。不同方式决定了你该在哪里抓取。'),
            P('整体加密的 dex 在内存里通常是完整镜像，优先在 DexFile 打开后 dump；类抽取壳的 dex 在磁盘上不完整，需要 hook/遍历 ArtMethod 的 dex_code_item_offset 或 DexFile 数据回填，参考第十部 D05/D07 的主动调用与 eBPF 思路。'),
        ]),
        ("DEX 文件结构速查", [
            P('dex 头固定 0x70 字节，包含 magic（<code>dex\\n035\\0</code> 到 039/040 等）、checksum（Adler-32）、signature（SHA-1）、file_size、header_size、endian_tag、map_off、string_ids/size/off、type_ids、proto_ids、field_ids、method_ids、class_defs、data_size/off 等。修复时先看这些字段是否落在文件范围内、是否自洽。'),
            TBL(['字段', '含义', '常见损坏/修复点'], [
                ['magic', '版本标识', '被改成自定义魔数或 XOR'],
                ['checksum/signature', '完整性校验', '修改后需重算或校验工具会拒绝'],
                ['file_size', '整个 dex 大小', 'dump 过长/过短导致截断'],
                ['string_ids/type_ids/...', '各表偏移与数量', '内存拼接时需重定位表偏移'],
                ['class_defs', '类定义与数据偏移', '类抽取壳会清空或指向壳数据'],
                ['map_off', '数据区布局表', '缺失会导致部分工具解析失败'],
            ]),
        ]),
        ("在内存里定位 DEX", [
            P('方法一：扫 <code>/proc/self/maps</code> 中匿名、rw- 或 r-- 区域，搜索 dex magic；找到后检查 header_size=0x70、file_size 合理（通常 < 几百 MB）、endian_tag=0x12345678。方法二：hook DexFile/InMemoryDexClassLoader 构造参数，直接拿到字节数组或文件路径。方法三：遍历 ClassLoader 的 dexElements/pathList（版本差异大）或 native 侧 DexFile 列表。'),
            P('扫描时区分“原始 dex”“vdex 中的 dex”“oat 里的 dex 数据”和“已损坏的壳 dex”：oatdump 能解析的 vdex 不需要自己扫；内存搜索得到的结果要用 dexdump/jadx 验证，不要只看 magic 就保存。'),
        ]),
        ("重建与修复步骤", [
            OL([
                '确定每个 dex 的起始地址与实际长度（结合 header 的 file_size 与内存区域边界）。',
                '如果 header 被改，恢复 magic/endian/各表偏移；如果只是 dump 偏移问题，按 vaddr→file offset 重排。',
                '检查并修复 map_list、class_data 的偏移，必要时重新计算 checksum 与 SHA-1。',
                '合并多段/多 dex：分别保存为 classes.dex、classes2.dex…，或合并成单个 dex（注意 64K 方法数限制与编号重排）。',
                '用 dexdump/jadx 验证能否解析；对比运行时加载的类是否都能找到。',
            ]),
            CODE('验证修复后的 dex', '''dexdump -f fixed.dex | head
# 或用 jadx 打开目录，检查类数量与关键方法体是否为空'''),
        ]),
        ("类抽取与回填", [
            P('类抽取壳的磁盘 dex 里方法体通常被替换成空/nop，真正的 CodeItem 在运行时由壳解密并写回 ArtMethod 的 dex_code_item_offset 或 dex 内存。要拿到完整代码，可以在运行时遍历 DexFile/Class 的方法，读取 ArtMethod 的代码偏移和指令数组，再回填到 dex 副本。'),
            P('回填时要处理：代码项对齐、try/catch 表、调试信息、寄存器数与原方法声明是否匹配。工具链（如 FART/JDex 类方案）会通过 hook 解释器或 ART 方法调用收集 CodeItem，本讲不重复实现，重点在拿到后如何校验与修复。'),
        ]),
        ("对抗与误报", [
            UL([
                '<strong>假 dex 头</strong>：内存中可能存在用于检测/诱饵的 dex 头，必须校验表偏移与类数量。',
                '<strong>动态拼接</strong>：dex 分块存储，需要按 DexFile 加载时的缓冲区重新拼接，而不是单独扫描各块。',
                '<strong>运行时修改</strong>：壳可能修改 dex 中的字符串/常量，dump 结果与静态文件不一致，需标注来源。',
                '<strong>校验和修复</strong>：重算 checksum/signature 后可能绕过部分加载校验，但也可能被壳的二次校验发现。',
                '<strong>版本差异</strong>：Android 14/15/16 的 DexFile 布局与加载路径有变化，以 AOSP 源码为准。',
            ]),
        ]),
        ("与现有章节的分工", [
            P('D05 讲主动调用脱壳的工程框架，D07 讲 eBPF 在 ART 侧采集 DEX 的方法；本讲是“拿到内存数据之后的修复与验证”。实际操作通常是：D05/D07 负责采集，RT08 负责判断完整性、修复 header/偏移并产出可分析的 dex，NE07 负责 so 侧类似的 dump 修复。'),
        ]),
    ],
    [
        '整体加密壳与类抽取壳在内存里的 dex 形态有什么不同？',
        '如何判断扫到的 dex 头是真 dex 而不是诱饵？',
        'dex 修复时 checksum/signature 应该如何处理？',
        '类抽取壳的方法体被回填到哪里？如何收集？',
        'RT08 与 D05/D07 的分工是什么？',
    ],
    '内存 DEX 重建的关键是“找到真数据、校验结构、补齐偏移”。先理解壳的加密/抽取方式，再选采集入口；拿到数据后用 dexdump/jadx 验证，而不是仅凭文件头判断成功。',
    ("rt08_dex", "内存 DEX 重建闭环", "采集 → 定位 dex → 校验结构 → 修复偏移 → 验证解析",
     ["判断壳类型：整体加密、抽取还是动态拼接", "选择 DexFile Hook、内存扫描或 JVMTI 采集", "校验 dex 头、表偏移与文件大小", "修复 header/map/class_data 并重算校验和", "用 dexdump/jadx 与运行时类列表交叉验证"])
)

# ── RT09 ─────────────────────────────────────────────
chapter(
    "rt09-systemserver.html", "RT09", "Framework 启动：SystemServer 与系统服务",
    "开机后 Android 的服务是怎么一个个站起来的",
    'App 能运行，是因为系统服务已经把 AMS、PMS、WMS 等基础设施准备好。理解 system_server 的启动顺序、ServiceManager 的注册方式和系统服务职责，是做 Framework 层分析、系统定制和 Hook 的基础。',
    'SystemServer 像开机后的总控室：它按清单依次启动各个部门（服务），每个部门把电话分机（Binder 接口）注册到总机（ServiceManager），之后 App 才能打电话办事。',
    [
        ("从 Zygote 到 SystemServer", [
            P('init 启动 zygote 后，system_server 由 zygote fork 出来，入口是 <code>com.android.server.SystemServer</code> 的 <code>main</code>。它先准备 Binder 线程池、初始化 SELinux/权限上下文、加载系统资源，然后进入 <code>run()</code> 分阶段启动服务。App 进程的启动链见第 05 讲，这里重点看系统服务侧。'),
            P('system_server 崩溃会触发系统重启（soft reboot/zygote 重启），所以分析或 Hook 系统服务要格外小心，先在模拟器或可恢复设备上做。'),
        ]),
        ("启动阶段与服务分类", [
            P('SystemServer 的启动方法通常分为 <code>startBootstrapServices</code>、<code>startCoreServices</code>、<code>startOtherServices</code>（不同版本略有调整）。Bootstrap 阶段包括 ActivityManagerService、PowerManagerService、PackageManagerService、DisplayManagerService 等基础服务；随后是 Core 和 Other 服务，最后回调 <code>systemReady</code> 通知各方启动完成。'),
            TBL(['阶段', '典型服务', '作用'], [
                ['Bootstrap', 'AMS、PMS、PowerMS、DisplayMS、UserManager', '系统运行与 App 管理的地基'],
                ['Core', 'BatteryStats、UsageStats、WebViewUpdate、SensorService', '统计、传感器、WebView 等核心能力'],
                ['Other', 'WMS、WindowManager、InputManager、Connectivity、Audio', '窗口、输入、网络、音频等业务服务'],
            ]),
        ]),
        ("ServiceManager 与服务注册", [
            P('每个系统服务把自己注册到 ServiceManager（<code>ServiceManager.addService("activity", ams)</code>），客户端通过 <code>ServiceManager.getService("activity")</code> 拿到 Binder 代理。服务名是跨进程查找的钥匙，理解这一点后看 AIDL/Stub/Proxy 调用链会清晰很多（见 13 讲 Binder）。'),
            P('系统服务常实现多个 Binder 接口（如 AMS 同时暴露 IActivityManager、IActivityTaskManager），并通过 <code>ServiceManager</code> 或 <code>LocalServices</code> 供系统内部使用。调试时可用 <code>adb shell service list</code> 查看已注册服务名。'),
            CODE('系统服务观测命令', '''adb shell service list | head -30
adb shell dumpsys activity | head -40
adb shell dumpsys package com.example.app | head -40
adb shell ps -A | grep system_server'''),
        ]),
        ("核心服务职责", [
            UL([
                '<strong>AMS</strong>：管理进程、Activity/Service 生命周期、权限检查与任务栈，是 App 启动的中枢。',
                '<strong>PMS</strong>：扫描/安装 APK、解析 Manifest、维护权限与签名信息、管理包状态。',
                '<strong>WMS</strong>：窗口层级、布局、输入分发与屏幕合成前的窗口管理。',
                '<strong>PowerManager</strong>：休眠、唤醒锁、电量管理。',
                '<strong>PackageManager/Installer</strong>：包安装与卸载的权限和会话管理。',
            ]),
            P('这些服务的源码主要在 <code>frameworks/base/services/core/java/com/android/server/</code>，分析具体行为时先定位服务文件夹，再顺 Binder 接口和调用者。'),
        ]),
        ("启动完成与系统广播", [
            P('所有服务启动后会触发 <code>SystemReady</code> 回调，随后发送 <code>ACTION_BOOT_COMPLETED</code> 等广播，启动桌面、SystemUI、输入法等。很多持久化/自启动行为与广播接收器、JobScheduler、前台服务相关，但 Android 新版本对后台启动限制越来越严格。'),
            P('调试开机流程可以用 <code>logcat -b events</code> 或 systrace/perfetto 观察 <code>system_server</code> 的启动耗时与顺序；定制 ROM 时可在此阶段加日志验证服务初始化。'),
        ]),
        ("观测与分析方法", [
            P('要看某个服务是否存在/正常，用 <code>adb shell service list</code>、<code>dumpsys 服务名</code> 和 logcat。要分析系统服务的实现，读 AOSP 源码并对照设备上的 framework.jar（可能被 ROM 厂商修改或混淆）。动态 Hook system_server 通常需要 root/调试版本，且风险高，优先在模拟器或自己编译的 AOSP 上验证。'),
            NOTE('系统服务 Hook 影响全局，改错会导致 bootloop。务必保留恢复路径（可写分区、fastboot、模拟器快照）。'),
        ]),
        ("与 App 启动的关系", [
            P('SystemServer 启动完成后，Launcher 通过 AMS 启动 App：AMS 检查权限/进程、请求 Zygote fork、绑定 Application，再创建 Activity。理解 SystemServer 的服务注册与启动顺序，看 App 冷启动日志时就能把“系统侧准备”和“App 侧初始化”分开，不会把所有延迟都归因于 App 代码。'),
        ]),
    ],
    [
        'system_server 是怎么启动的？它与 zygote 是什么关系？',
        'ServiceManager 在系统服务通信中扮演什么角色？',
        'AMS、PMS、WMS 的核心职责分别是什么？',
        'startBootstrapServices 与 startOtherServices 的差别是什么？',
        '为什么 Hook system_server 风险很高？如何安全验证？',
    ],
    'SystemServer 按阶段启动系统服务并注册到 ServiceManager，App 的运行依赖这些服务。分析 Framework 时先看启动顺序和服务职责，再顺着 Binder 接口和 dumpsys 定位问题。',
    ("rt09_sys", "SystemServer 启动阶段", "Zygote fork → SystemServer 初始化 → Bootstrap/Core/Other 服务 → SystemReady",
     ["zygote fork 出 system_server 进程", "初始化 Binder、权限与系统资源", "按 Bootstrap/Core/Other 阶段启动服务", "各服务向 ServiceManager 注册 Binder 接口", "回调 systemReady 并发送开机广播"])
)

# ── RT10 ─────────────────────────────────────────────
chapter(
    "rt10-framework.html", "RT10", "Binder 框架、AMS/PMS 与组件启动",
    "从一次 startActivity 看 Framework 层的跨进程协作",
    'App 里一次 <code>startActivity</code> 看似一行代码，背后要经过 Binder 到 system_server、AMS 检查权限与任务栈、PMS 校验包信息、Zygote fork 新进程、ActivityThread 绑定 Application 并创建 Activity。把这条链路走通，Framework 层的大部分 Hook 与问题定位都有了地图。',
    'App 像住户，AMS 像物业调度中心，PMS 像档案室，Zygote 像孵化器。住户要开派对（启动 Activity），先向物业申请，物业查档案、安排房间、通知孵化器送来新住户，最后才把场地钥匙交给 ActivityThread。',
    [
        ("Binder 框架快速回顾", [
            P('Binder 驱动在内核里传递事务，用户态通过 <code>IBinder</code>、<code>BpBinder</code>、<code>BBinder</code> 通信。Framework 层 AIDL 生成 Stub（服务端实现基类）和 Proxy（客户端代理），客户端调用 Proxy 方法会把参数写入 Parcel，经 Binder 驱动到服务端 <code>onTransact</code> 分发。第 13 讲已详细拆过 IPC 基础，这里关注 Framework 的调用链与观测点。'),
        ]),
        ("一次 startActivity 的调用链", [
            P('App 调用 <code>Activity.startActivity</code> → <code>Instrumentation.execStartActivity</code> → 通过 <code>ActivityTaskManager.getService()</code> 拿到 Binder 代理 → 进入 system_server 的 ActivityTaskManagerService/ActivityStarter → 解析 Intent、检查权限、决定任务栈与目标进程 → 若目标进程未启动，通知 AMS/ProcessList 请求 Zygote fork。'),
            P('目标进程启动后，ActivityThread 绑定 Application，接收 AMS 的 <code>scheduleLaunchActivity</code> 回调，执行 Activity 生命周期。分析启动慢/跳转失败时，可以用 <code>am start -W</code> 看耗时、logcat 看 ActivityTaskManager 日志，再对照这条链定位卡在哪一段。'),
            CODE('观测 Activity 启动', '''adb shell am start -W -n com.example.app/.MainActivity
adb logcat -s ActivityTaskManager ActivityManager
adb shell dumpsys activity activities | head -50'''),
        ]),
        ("AMS 与进程管理", [
            P('AMS 维护进程记录（ProcessRecord）、LRU 进程列表、OOM 调整值（oom_adj/process priority）和组件状态。新版本把 Activity 相关逻辑拆到 ActivityTaskManagerService，Package 相关在 PackageManagerService。看源码时按 Android 版本对应包名查找，不要直接套用旧版本类名。'),
            P('App 进程被杀、后台限制、待机模式等都与 AMS/OomAdjuster/设备电策略相关；调试“为什么我的后台服务不启动”时，先查权限、后台限制和设备厂商策略，再看 AMS 日志。'),
        ]),
        ("PMS 与包/权限", [
            P('PMS 在开机时扫描系统目录和 data/app 下的 APK，解析 AndroidManifest、签名、权限与组件，建立包信息缓存；安装/更新时由 PackageInstaller 会话驱动，校验签名和权限。App 查询 <code>PackageManager</code> 的信息最终通过 Binder 到 PMS。'),
            P('签名校验、权限授予、组件导出判断很多在 PMS 侧完成，但 App 自己的安全逻辑（如签名哈希比较）仍在 App 内。排查“安装失败/权限被拒/组件找不到”时，用 <code>dumpsys package</code> 看 PMS 记录最直接。'),
        ]),
        ("Art 与 ActivityThread", [
            P('ActivityThread 是 App 主线程的消息循环所在，负责与 AMS 通信、管理 Application/Activity/Service 生命周期、处理配置变化与内存回调。主线程 Looper 阻塞会导致 ANR，消息队列中的 Handler 任务也是动态 Hook 的常见观察点。'),
            P('冷启动时，ActivityThread 先创建 Application 并调用 <code>attachBaseContext</code>/<code>onCreate</code>，再创建 Activity。壳和插件框架经常在 <code>attachBaseContext</code> 阶段替换 ClassLoader、加载 dex，所以这个时机也是脱壳与 Hook 的关键窗口。'),
        ]),
        ("Framework 层的观测与 Hook 点", [
            UL([
                '<strong>系统服务侧</strong>：ServiceManager.getService、AMS/PMS 的 Binder 接口，适合系统定制/模拟器研究，需要 root 或系统权限。',
                '<strong>App 进程侧</strong>：Instrumentation、ActivityThread、Handler、ClassLoader、Application 生命周期，适合 Frida/Xposed Hook。',
                '<strong>Binder 边界</strong>：hook Proxy/Stub 的 transact 或具体方法，观察跨进程参数；注意 Parcel 读写顺序。',
                '<strong>日志与 dumpsys</strong>：不修改代码就能确认系统状态，优先使用。',
                '<strong>Perfetto/systrace</strong>：看启动、Binder 事务、线程调度与卡顿。',
            ]),
        ]),
        ("安全边界与合规", [
            P('Framework 层 Hook 能改变权限检查、包信息或组件行为，但也会破坏系统稳定性、影响其他应用，甚至触发 SafetyNet/Play Integrity。学习时使用自己编译的 AOSP 或模拟器；对第三方 App 的分析应限于授权测试，不要绕过商业授权或安全机制。'),
            NOTE('跨进程调试时先分清楚问题在客户端（App）、Binder 传输还是服务端（system_server）；盲目 Hook 系统服务往往把简单问题复杂化。'),
        ]),
    ],
    [
        '从 startActivity 到目标 Activity 创建，中间经过哪些关键角色？',
        'AIDL 的 Stub 与 Proxy 在 Binder 调用中分别做什么？',
        'AMS 与 PMS 在 App 启动和安装中各自负责什么？',
        'ActivityThread 在 App 进程中承担什么职责？',
        'Framework 层调试应该优先用日志/dumpsys 还是直接 Hook？为什么？',
    ],
    'Framework 的跨进程协作围绕 Binder、AMS/PMS 与 ActivityThread 展开。分析 App 启动、权限或组件问题时，先画清客户端—Binder—system_server—新进程的链路，再用日志和 dumpsys 验证，最后才考虑 Hook。',
    ("rt10_fw", "一次组件启动的跨进程链路", "App 调用 → Binder 代理 → AMS/PMS → Zygote/ActivityThread → 生命周期",
     ["App 通过 Binder 代理请求 AMS", "AMS 解析 Intent、检查权限与任务栈", "PMS 提供包信息与签名/权限校验", "需要时请求 Zygote fork 新进程", "ActivityThread 绑定 Application 并创建组件"])
)