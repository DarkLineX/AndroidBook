# -*- coding: utf-8 -*-
"""新增：第六部 D04-D07、第七部 P03-P08。"""
from mkbook import *

# ───────────────────────── 第六部 企业壳实战 ─────────────────────────

add("d04-families.html", "D04", "壳图鉴：主流加固厂商与特征", "从文件名到检测面，先认出它，再决定怎么拆",
    "加固不是单一技术，而是一组保护面的组合：DEX 加密、函数抽取、VMP、自定义 linker、反调试与完整性校验。壳图鉴的目的，是拿到一个样本后能在十分钟内判断它属于哪一代、强在哪一层。",
    "<p>把“壳”当成一个黑盒，是最费时间的做法。每个厂商都有自己的痕迹：入口 Application 被替换、多出来的 native 库名、奇怪的内存映射、启动早期就开跑的线程。认出这些痕迹，就知道该用哪种脱壳路线。</p>",
    [
      ("加固到底在保护什么", [
        P("一款企业级加固通常同时覆盖四层：<strong>静态面</strong>（DEX 加密、字符串加密、资源混淆）、<strong>代码面</strong>（抽取、VMP、Dex2C）、<strong>加载面</strong>（自定义 linker、内存加载、SO 加固）、<strong>运行时面</strong>（反调试、反注入、完整性校验、环境检测）。"),
        TBL(["保护层", "典型手段", "绕过切入点"], [
          ["静态面", "整体加密 DEX、隐藏 assets、加密字符串", "运行时内存 dump、解密函数 hook"],
          ["代码面", "函数抽取、VMP 解释器、Dex2C", "主动调用、handler 还原、指令追踪"],
          ["加载面", "自定义 linker、内存加载、SO 壳", "maps 观测、mmap/mprotect 跟踪、linker 结构还原"],
          ["运行时面", "反调试、反 Frida、签名校验", "检测点定位、补丁、环境隐藏"],
        ]),
        NOTE("判断壳型时，先回答一个问题：<strong>它主要依赖“藏”，还是依赖“测”</strong>。藏为主的壳靠静态与内存逆向破解；测为主的壳靠动态对抗与共存策略。"),
      ]),
      ("从一代到三代：壳的演化", [
        P("第一代壳把整份 DEX 加密放进 assets，启动时在内存中解密并加载。它的弱点很集中：内存里总会有一份完整 DEX。第二代壳改成<strong>函数抽取</strong>：方法体移到 so 或加密区，只有被调用时才回填到 ArtMethod。第三代壳走向<strong>VMP、Dex2C 与自定义 linker</strong>：不再给你可比的字节码，或者连加载过程也自己实现。"),
        FLOW("d04_evolve", "加固技术的演化路径", "静态加密 → 函数抽取 → VMP / 自定义 linker → 企业级检测组合", [
          "第一代：整体加密 DEX，运行时内存解密",
          "第二代：函数抽取，调用时回填方法体",
          "第三代：VMP / Dex2C，隐藏原始字节码语义",
          "加载层：自定义 linker、SO 加固、内存加载",
          "运行时：反调试、反注入、完整性校验组合",
        ]),
        NOTE("壳的代际不是替代关系，而是叠加关系。一个现代企业壳往往“整体加密 + 抽取 + VMP + 运行时检测”全都有。"),
      ]),
      ("常见厂商与可观测痕迹", [
        P("下面这些特征只能作为线索，不能替代实际验证，因为厂商会改名、合并或更换方案。观察点优先看：<code>lib/</code> 下多出的 so、<code>AndroidManifest.xml</code> 里被替换的 <code>Application</code>、<code>classes.dex</code> 里有没有空方法体、以及 <code>Java_com_...</code> 之外的 JNI 动态注册。"),
        TBL(["厂商 / 方案", "常见静态线索", "常见加固类型"], [
          ["360 加固保", "libjiagu*.so、入口类替换、多个小 dex", "整体加密 + 抽取"],
          ["腾讯乐固", "libshell*.so / libtosprotection*.so 一类库名", "整体加密 + 抽取 + 反调试"],
          ["梆梆加固", "libsec*.so、libDexHelper*.so 一类库名", "整体加密 / 抽取 / VMP"],
          ["爱加密", "libexec*.so、libexecmain*.so 一类库名", "整体加密 + 抽取 + SO 加固"],
          ["阿里聚安全", "libmobisec*.so、SecurityGuard 类 SDK", "安全 SDK + 加固组合"],
          ["百度加固", "libbaiduprotect*.so 一类库名", "整体加密 + 壳检测"],
          ["网易易盾", "libnesec*.so 一类库名", "整体加密 + 抽取"],
          ["娜迦", "libchaosvmp*.so、libddog*.so 一类库名", "VMP / 抽取"],
          ["海外方案", "DexProtect、Promon 一类，检测点密集", "RASP + 运行时检测为主"],
        ]),
        P("真正的版本差异往往体现在文件名后缀与 so 版本号上，所以更稳的方法是<strong>先看行为特征，再看名字</strong>：入口类是不是壳的 Application？类加载器是不是被替换成自定义 <code>PathClassLoader</code>？JNI_OnLoad 里有没有大量动态注册？"),
      ]),
      ("五个观测点快速判断壳档位", [
        OL([
          "<strong>Manifest 入口</strong>：<code>application</code> 的 <code>android:name</code> 是否指向壳类；文件里有没有 <code>StubApp</code>、<code>ShellApplication</code> 一类命名。",
          "<strong>DEX 方法体</strong>：用 jadx 打开，看核心类的方法是不是只剩 <code>return null</code>、<code>throw new RuntimeException</code>，或者真的为空。",
          "<strong>so 与 JNI</strong>：列出 <code>lib/</code> 下所有 so，看导出符号是 <code>Java_</code> 还是只有 <code>JNI_OnLoad</code>；大量动态注册往往意味着壳逻辑在 native 层。",
          "<strong>运行时类加载器</strong>：在 Frida 里打印 <code>Java.enumerateClassLoaders()</code>，看有没有自定义的 <code>DexClassLoader</code>、<code>InMemoryDexClassLoader</code>，以及 <code>BaseDexClassLoader</code> 的 <code>pathList.dexElements</code>。",
          "<strong>内存映射</strong>：查看 <code>/proc/pid/maps</code> 里的匿名可执行段、无名字的 rwx 段、被 <code>memfd</code> 映射的段，这些通常是内存加载的 DEX 或 SO。",
        ]),
        FLOW("d04_triage", "陌生样本的壳型初判流程", "先静态后动态，先看加载再看检测", [
          "记录 Manifest 入口、assets 与 lib 目录特征",
          "jadx 检查核心方法体是否为空或被抽取",
          "静态识别 so 与 JNI 注册方式",
          "真机启动并枚举 ClassLoader 与 dexElements",
          "对比 maps 与内存 dex 魔数，确定壳档位",
        ]),
      ]),
      ("壳在运行时做了什么", [
        P("加固壳启动时通常会完成一条固定链：替换 Application → 加载 native 库 → 解密并加载真正的 DEX → 修复/回填方法 → 启动检测线程。不同厂商的差别在每一步的实现，但顺序大致相同。"),
        CODE("壳启动链的通用骨架（伪代码）", '''// 1. Manifest 里的壳 Application 先被创建
attachBaseContext() {
    System.loadLibrary("shell");      // 加载壳 so
    decryptAndLoadDex();             // 解密真正的 dex
    replaceClassLoader();            // 把壳的 ClassLoader 给到 ActivityThread
}
onCreate() {
    realApplication = createRealApp();
    realApplication.onCreate();
    startDetectThread();             // 反调试/反注入/完整性校验
}'''),
        P("你要找的每一个“突破口”都对应这条链上的一个动作：解密函数在哪里、回填发生了什么、检测线程是在哪个入口启动的。"),
      ]),
      ("面对陌生壳的拆解顺序", [
        P("建议固定用下面的顺序，避免一上来就挂 Frida 打草惊蛇："),
        OL([
          "**静态画像**：记录包名、入口类、lib 列表、assets 大小、dex 数量与各 dex 的熵；用 <code>apktool</code> 解包看 Manifest。",
          "**找壳入口**：在入口类里找 <code>attachBaseContext</code>、<code>System.loadLibrary</code>、<code>DexClassLoader</code> 的构造点。",
          "**先动态观测**：用 Frida <code>spawn</code> 模式尽早启动，hook <code>openat</code>、<code>mmap</code>、<code>mprotect</code>，记录它加载的文件与内存权限变化。",
          "**确认壳型**：如果内存里能拿到完整 dex，用内存扫描；如果是抽取型，评估主动调用；如果函数体在 so 里执行，走 VMP 或 Dex2C 路线。",
          "**最后碰检测**：先测清它会查什么，再决定隐藏、绕过或共存。",
        ]),
        NOTE("不要用“装一堆反检测模块”当作分析起点。<strong>先搞清壳在做什么</strong>，否则你只会在对抗中反复换工具。", "踩坑"),
      ]),
      ("壳对抗的成本边界", [
        P("加固厂商的核心成本不在加密算法，而在<strong>检测面与维护版本</strong>。每次 Android 大版本升级、每次 ART 内部结构变化，加固壳都要重新适配；这也是为什么新系统上的壳往往更脆弱。"),
        TBL(["对抗维度", "加固方成本", "分析方成本"], [
          ["静态加密", "低，改算法即可", "中，需要运行时 dump"],
          ["函数抽取/回填", "中，需要对 ART 深入", "中，需要主动调用与修复"],
          ["VMP/Dex2C", "高，需要虚拟化与编译支持", "高，需要还原语义"],
          ["反调试/反注入", "中，规则可持续追加", "中，需要定位检测点"],
          ["版本适配", "每次系统升级都要重做", "老版本经验可迁移"],
        ]),
        P("分析时优先选<strong>设备系统版本低于壳的适配速度</strong>的测试机；加固方永远落后新系统一段时间，这就是窗口期。"),
      ]),
    ],
    ["加固壳的四个保护面分别是什么？", "第一代、第二代、第三代壳各自的弱点是什么？", "拿到一个陌生 APK，你会用哪五个观测点判断壳档位？", "壳启动链一般按什么顺序执行？", "为什么分析陌生壳时，不建议一开始就挂 Frida？"],
    "看壳先看加载链，再看检测面。壳的名字只能当参考，真正决定路线的是“DEX 怎么被加载、方法体怎么被回填、so 怎么被映射”。")

add("d05-active-unpack.html", "D05", "主动调用脱壳：FART / JDex / LSPosed", "函数体不回来？那就让它被调用一次",
    "抽取型壳把方法体藏起来，只在方法第一次执行时回填。主动调用脱壳的思路很直接：我们自己遍历类和方法，用反射把每个方法调一遍，逼它把代码填回来，再顺手把 DEX 存下来。",
    "<p>被动 dump 像在门口蹲着：等壳自己把代码放出来。遇到抽取壳，它可能永远不调用某个关键方法，你就永远拿不到。主动调用像<strong>挨个敲门</strong>：不管这个方法用不用，我都用反射喊它一次，壳的回填逻辑就必须工作。</p>",
    [
      ("为什么主动调用能脱抽取壳", [
        P("ART 里每个 Java 方法对应一个 <code>ArtMethod</code>，真正的字节码在 <code> dex_cache</code> 的 <code>code_item</code> 里。抽取壳在启动时把 <code>code_item</code> 的 <code>insns_size</code> 改成 0 或指向一段非法数据；当方法被调用时，壳通过入口替换或解释器桥接把原字节码解密、写回，再恢复正常入口。"),
        P("也就是说：<strong>回填由调用触发</strong>。只要我们能触发一次调用，就能拿到回填后的 DEX 内存。难点不在“调用”，在“调用不崩、调全、调用完还能把 DEX 拼回来”。"),
        TBL(["脱壳方式", "触发条件", "优点", "缺点"], [
          ["被动 dump", "等壳自己执行", "简单、风险小", "没被调用的方法拿不到"],
          ["主动调用", "遍历类方法逐个调用", "覆盖率高", "可能触发异常、类初始化副作用"],
          ["内存扫描", "扫描内存中的 dex 魔数", "不依赖调用", "碎片、易漏、需要修复"],
        ]),
      ]),
      ("FART 的核心思路", [
        P("FART（Art Function Extraction）是最经典的主动调用脱壳方案。它改造 ART 层，在类加载后遍历 <code>DexFile</code> 中的所有类，对每个方法执行<strong>反射调用</strong>，调用完成后把整个 DEX 的内存 dump 出来，并顺手修复 <code>code_item</code>。"),
        OL([
          "hook <code>DexFile.loadDex</code> 或 ClassLoader 加载点，拿到每个被加载的 DEX。",
          "枚举 DEX 里所有类，对每个类获取 <code>Class</code> 对象并触发类初始化。",
          "枚举类中所有方法（构造方法、静态方法、私有方法都要覆盖），通过 JNI 反射调用。",
          "对每个方法设置“调用一次就停”的保护，防止参数不对导致业务流程跑飞。",
          "调用完后 dump DEX，并对空方法体做 code_item 修复。",
        ]),
        NOTE("主动调用的最大风险不是崩溃，而是<strong>副作用</strong>：某个方法的调用可能写文件、发请求、改状态。真实工程里通常在隔离环境、关闭网络、限制权限的条件下做。"),
      ]),
      ("JDex：用 LSPosed 做主动调用", [
        P("JDex 把主动调用搬到了 Xposed/LSPosed 模块里：它不需要改 ROM，只要在目标进程里挂一个模块，就能在 <code>Application</code> 创建后遍历 ClassLoader 与 DEX，完成反射调用与 dump。"),
        P("这类方案的核心是三个 hook 点：<strong>类加载完成</strong>、<strong>方法入口</strong>（可选，用来观察回填）、<strong>DEX 文件结构</strong>（用来定位每个类的 <code>class_def_item</code>）。"),
        CODE("用 Frida 观察 ClassLoader 中的 dexElements", '''Java.perform(function () {
  var BaseDexClassLoader = Java.use("dalvik.system.BaseDexClassLoader");
  var loaders = Java.enumerateClassLoadersSync();
  loaders.forEach(function (loader) {
    try {
      var pathList = BaseDexClassLoader.class.getDeclaredField("pathList");
      pathList.setAccessible(true);
      var pl = pathList.get(loader);
      var dexElements = pl.getClass().getDeclaredField("dexElements");
      dexElements.setAccessible(true);
      var arr = dexElements.get(pl);
      console.log("loader=" + loader + " elements=" + arr.length);
      for (var i = 0; i < arr.length; i++) {
        console.log("  dex[" + i + "]=" + arr[i]);
      }
    } catch (e) { console.log(e); }
  });
});'''),
      ]),
      ("自己写一个最小主动调用器", [
        P("一个能跑的主动调用器至少要包含四块：<strong>枚举</strong>（所有已加载的 DEX 与类）、<strong>过滤</strong>（跳过系统类、壳类、危险方法）、<strong>调用</strong>（构造参数、捕获异常）、<strong>落盘</strong>（dump 内存并修复）。"),
        TBL(["模块", "关键动作", "常见坑"], [
          ["枚举", "从 ClassLoader 遍历 dexElements，或从 /proc/maps 找 dex", "Android 新版本字段名变化"],
          ["过滤", "按包名白名单、注解、方法名排除", "把 Activity 生命周期方法也调了"],
          ["调用", "为每个参数类型造默认值，构造 Method/Constructor", "私有的先 setAccessible(true)"],
          ["落盘", "直接读 dex 内存范围，或 hook DexFile 的构造", "内存已 relocate，需按 file_size 截断"],
        ]),
        CODE("反射主动调用的参数构造骨架（Java 伪代码）", '''public static Object defaultValue(Class<?> t) {
    if (!t.isPrimitive()) return null;
    if (t == boolean.class) return false;
    if (t == byte.class) return (byte) 0;
    if (t == short.class) return (short) 0;
    if (t == int.class) return 0;
    if (t == long.class) return 0L;
    if (t == float.class) return 0f;
    if (t == double.class) return 0d;
    if (t == char.class) return '\\0';
    return null;
}
// 调用前：设置可访问，构造参数数组，try-catch 住所有 Throwable'''),
      ]),
      ("dump 之后：修复比 dump 更重要", [
        P("主动调用拿到的 DEX 往往是“半修复”状态：有些方法回填了，有些没有；文件头 <code>file_size</code> 可能比实际映射大；方法体还处在临时指针上。修复要检查三个地方："),
        UL([
          "<strong>magic 与 header</strong>：确认 <code>dex\\n035</code> 一类魔数、<code>file_size</code>、<code>map_off</code> 是否合理。",
          "<strong>class_def 与 method</strong>：遍历每个 <code>encoded_method</code>，看 <code>code_off</code> 是否为 0；为 0 的方法要么还没回填，要么本来就没有方法体。",
          "<strong>insns 合法性</strong>：检查 <code>insns_size</code> 与指令边界，避免把壳写的跳转桩当成真实代码。",
        ]),
        NOTE("修复工具只能修“结构”，修不了“语义”。如果壳把部分方法体做了 VMP 或 Dex2C，dump 出来的 DEX 里这些方法依然是壳的入口，需要另外处理。", "踩坑"),
      ]),
      ("绕过反主动调用", [
        P("高级壳会识别“非正常调用”：检查调用栈、检查类初始化顺序、检测是否短时间内大量反射调用、或者对关键方法要求特定业务上下文。应对策略有三种："),
        OL([
          "**分批调用**：一次只调一小批方法，中间 sleep，模拟正常业务节奏。",
          "**指定上下文**：对关键方法先构造它需要的 App 环境，再调；不要用全默认参数硬调。",
          "**改调用栈**：通过 native hook 或主动调用器把反射调用栈抹掉，或者改为直接调用 <code>Invoke</code> 的底层入口。",
        ]),
        P("更稳的思路是<strong>主动调用 + 被动观察</strong>结合：主动调用负责催回填，被动 dump 负责抓那些必须走真实业务流程才会回填的方法。"),
      ]),
      ("主动、被动、内存扫描怎么选", [
        P("三种方式不是互斥的，而是一张对照表："),
        TBL(["场景", "首选", "原因"], [
          ["方法多、可接受一定崩溃", "主动调用", "覆盖率高，速度可控"],
          ["壳检测反射/调用栈", "被动 dump 或内存扫描", "不惊动壳的检测逻辑"],
          ["只缺几个核心方法", "针对这几个方法主动调用", "副作用最小"],
          ["DEX 被拆成很多段", "内存扫描 + 修复", "不依赖类加载器结构"],
        ]),
        FLOW("d05_loop", "主动调用脱壳的完整闭环", "枚举 → 触发 → 回填 → dump → 修复 → 验证", [
          "从 ClassLoader 枚举全部 dexElements 与类",
          "过滤目标类与方法，构造安全参数",
          "反射触发调用，迫使壳回填 code_item",
          "dump 整个 DEX 内存区并截断到 file_size",
          "修复 code_off、checksum 与结构",
          "用 jadx 打开检查方法体是否可读",
        ]),
      ]),
    ],
    ["为什么主动调用能够让抽取壳回填方法体？", "FART 的四个关键步骤是什么？", "JDex 依赖哪两个系统接口？", "主动调用时如何降低副作用风险？", "dump 出来的 DEX 至少要做哪三类修复？"],
    "主动调用的本质是<strong>用触发换代码</strong>。它不优雅，但很有效；真正决定成败的是过滤、上下文和修复这三件“脏活”。")

add("d06-custom-linker.html", "D06", "自定义 linker 壳与 soinfo 还原", "壳不再用系统的 linker，so 被谁藏起来了",
    "当加固壳开始自己实现 linker，<code>dlopen</code>、<code>/proc/maps</code> 和常规的 ELF 解析都会“失灵”。这一章从链接视图与执行视图讲起，拆开自定义 linker 的套路，并给出还原 so 与 soinfo 的路线。",
    "<p>系统 linker 加载 so，会留下清晰的痕迹：<code>maps</code> 里有 so 路径、<code>soinfo</code> 挂在链表里、导出表能查到符号。自定义 linker 壳把这条链绕开——自己读 ELF、自己 mmap、自己做重定位，于是 so 像是“凭空”出现在内存里。</p>",
    [
      ("为什么壳要自己写 linker", [
        P("原因只有一个：<strong>不让你用标准工具找到它</strong>。标准 linker 会保留路径、符号、<code>link_map</code>、<code>soinfo</code> 等大量可被 Frida、maps、dl_iterate_phdr 观测的元数据。自己写一个简化 linker，只加载“执行所需的视图”：<code>PT_LOAD</code> 段、动态段里的重定位、<code>init_array</code>，其余全部丢弃。"),
        TBL(["环节", "系统 linker", "自定义 linker"], [
          ["so 来源", "文件路径 mmap", "内存 buffer 或加密文件解密"],
          ["映射方式", "按 PT_LOAD 映射，保留偏移", "任意地址 mmap，可能匿名段"],
          ["符号解析", "全局符号表、依赖图", "只解析自身需要的最小符号"],
          ["元数据", "soinfo / link_map", "不挂全局链表，隐藏自身"],
          ["调试观测", "maps 可见、dl_iterate_phdr 可见", "maps 里像普通匿名映射"],
        ]),
      ]),
      ("链接视图与执行视图", [
        P("ELF 文件有两套视角。链接视图看 <strong>section header table</strong>：<code>.text</code>、<code>.data</code>、<code>.symtab</code>、<code>.strtab</code>；执行视图看 <strong>program header table</strong>：哪些段要被映射、映射到哪里、哪些动态条目需要处理。"),
        P("壳要跑起来只需要执行视图：<code>PT_LOAD</code> 段、<code>PT_DYNAMIC</code> 里的 <code>DT_STRTAB</code>、<code>DT_SYMTAB</code>、<code>DT_REL(A)</code>、<code>DT_JMPREL</code>、<code>DT_INIT_ARRAY</code>。section header 可以整段删掉，因为内核和动态链接器都不依赖它。"),
        CODE("读取 program header 的最小逻辑（Python + pyelftools）", '''from elftools.elf.elffile import ELFFile

with open("target.so", "rb") as f:
    elf = ELFFile(f)
    for seg in elf.iter_segments():
        if seg["p_type"] == "PT_LOAD":
            print("LOAD off=%#x vaddr=%#x filesz=%#x memsz=%#x flags=%#x" % (
                seg["p_offset"], seg["p_vaddr"], seg["p_filesz"], seg["p_memsz"], seg["p_flags"]))
        if seg["p_type"] == "PT_DYNAMIC":
            print("DYNAMIC off=%#x vaddr=%#x" % (seg["p_offset"], seg["p_vaddr"]))'''),
      ]),
      ("自定义 linker 的常见做法", [
        P("一个简化版 linker 做的事情，比想象中少得多，也比想象中脆弱得多："),
        OL([
          "读入整个 so（从文件、assets、或解密后的内存 buffer）。",
          "解析 ELF header 与 program headers，校验 <code>e_machine</code> 与 <code>e_type</code>。",
          "为每个 <code>PT_LOAD</code> 段调用 <code>mmap</code>，按 <code>p_vaddr</code> 算基址；或整体映射后按页改权限。",
          "处理重定位：<code>DT_REL</code>/<code>DT_RELA</code> 里的符号按自身符号表或外部依赖解析，<code>DT_JMPREL</code> 处理 PLT。",
          "调用 <code>DT_INIT</code> 与 <code>DT_INIT_ARRAY</code>，或者把入口地址返回给壳代码。",
          "不注册 <code>link_map</code>，不写 <code>/proc/maps</code> 可读的路径（或匿名映射），清洗 <code>soinfo</code>。",
        ]),
        NOTE("自定义 linker 不处理的特性（dl_iterate_phdr、全局符号、线程局部存储、部分 TLS 与异常展开）恰恰是识别它的突破口：这些行为会缺失或异常。"),
      ]),
      ("怎么把藏起来的 so 找出来", [
        P("常规的 <code>frida -U -f pkg -l hook.js</code> 里 <code>Process.enumerateModules()</code> 找不到，不代表内存里没有。可以用下面几个入口："),
        TBL(["观测点", "要看的信号", "说明"], [
          ["/proc/pid/maps", "匿名 r-x/rwx 段、memfd 映射、无路径的段", "so 被手动映射后通常丢失文件名"],
          ["mmap / mprotect hook", "文件 mmap 后改为 PROT_EXEC、大段内存反复改权限", "壳加载 so 的必经动作"],
          ["dl_iterate_phdr / link_map", "枚举结果缺失某个 so 但符号能解析到异常地址", "未注册的 so"],
          ["linker 结构", "遍历 <code>soinfo</code> 链表、<code>link_map</code>，对比总数", "系统的 soinfo 仍在，只是壳的不在"],
          ["异常与崩溃", "SIGSEGV 地址落在匿名可执行映射里", "手动 linker 重定位错误的常见表现"],
        ]),
        CODE("用 Frida 抓 mmap + mprotect 的可执行窗口", '''const mmap = Module.findExportByName("libc.so", "mmap");
Interceptor.attach(mmap, {
  onEnter(args) { this.prot = args[2].toInt32(); this.len = args[1].toInt32(); },
  onLeave(retval) {
    if (this.prot & 4) console.log("mmap ret=" + retval + " len=" + this.len + " prot=" + this.prot);
  }
});
const mprotect = Module.findExportByName("libc.so", "mprotect");
Interceptor.attach(mprotect, {
  onEnter(args) {
    if (args[2].toInt32() & 4) console.log("mprotect addr=" + args[0] + " len=" + args[1] + " prot=" + args[2]);
  }
});'''),
        P("抓到地址范围后，对照 <code>maps</code> 找到连续的匿名可执行段，再验证段内是否有 ELF 特征（<code>\\x7fELF</code>）或者 <code>PT_LOAD</code> 的布局。"),
      ]),
      ("从内存重建 ELF", [
        P("内存里的 so 通常只剩执行视图，没有 section header，但 ELF header 可能被覆盖。重建步骤："),
        OL([
          "把疑似可执行区域按页 dump 出来，记录每段的基址与权限。",
          "在这些页里搜索 <code>\\x7fELF</code>；如果找不到，就在段头处按 ARM64 ELF64 结构手工补一个 header。",
          "根据已知的 <code>p_vaddr</code>/<code>p_memsz</code> 重新拼出 program headers：<code>PT_LOAD</code> 至少要有 text 与 data 两段，权限分别写 <code>R-X</code> 与 <code>RW-</code>。",
          "把 <code>PT_DYNAMIC</code> 的内容还原为 <code>.dynamic</code> 字节并挂到对应段。",
          "如能拿到重定位信息，保留 <code>DT_REL(A)</code>、<code>DT_SYMTAB</code>、<code>DT_STRTAB</code> 的值（它们是运行期虚拟地址，需要按基址换算回文件偏移）。",
          "把 <code>e_entry</code> 与 <code>e_phoff</code>、<code>e_phnum</code> 写对，用 readelf 验证段表能否被解析。",
        ]),
        FLOW("d06_rebuild", "从自定义 linker 的内存镜像还原 so", "先定位匿名可执行段，再补 ELF header 与 program headers", [
          "hook mmap/mprotect，记录可疑匿名可执行段",
          "dump 段内容并搜索 ELF 魔数与代码特征",
          "按 vaddr 还原 PT_LOAD 段与权限",
          "从 PT_DYNAMIC 恢复动态符号与重定位信息",
          "补写 ELF header、section header（可选）",
          "用 readelf、IDA、Frida 交叉验证",
        ]),
      ]),
      ("soinfo 与 link_map 的还原价值", [
        P("即使拿不到完整 so，能恢复它的 <code>soinfo</code>（或自定义结构）也有巨大价值：里面通常保存着基址、段表、符号表、重定位表、<code>init_array</code> 与依赖列表。有了这些，才能让 Frida 重新把这个模块“登记”进去，或者让 IDA 的调试器把基址对齐。"),
        CODE("Android bionic soinfo 的典型字段（版本相关，仅示意）", '''struct soinfo {
    char* name;              // 模块名
    const ElfW(Phdr)* phdr;  // 段表
    size_t phnum;
    ElfW(Addr) base;         // load bias
    size_t size;
    ElfW(Dyn)* dynamic;
    ElfW(Sym)* symtab;
    const char* strtab;
    size_t strtabsize;
    // ... 还有符号查找、重定位、依赖图等
};'''),
        P("恢复方法：先在内存中搜索模块名字符串（例如壳自己起的短名），再反向查找引用它的结构；或者 hook 自定义 linker 的入口函数，在它填完结构体后打印字段。"),
      ]),
      ("对抗与检测视角", [
        P("从防御方看，检测自定义 linker 的反常点包括：<code>dl_iterate_phdr</code> 的模块数与 <code>maps</code> 中的可执行映射数不一致；存在匿名可执行段；<code>link_map</code> 中出现异常地址；<code>dlopen</code> 调用与模块新增不匹配；<code>init_array</code> 执行时 <code>backtrace</code> 不在任何已知模块内。"),
        TBL(["检测信号", "误报风险", "建议"], [
          ["匿名可执行段", "JIT、Flutter、部分浏览器也会产生", "结合模块数量与大小阈值"],
          ["dl_iterate_phdr 与 maps 数量不一致", "低", "强信号"],
          ["link_map 地址落在匿名段", "低", "强信号"],
          ["init_array 调用栈异常", "中", "结合运行时上下文"],
        ]),
        NOTE("自定义 linker 的研究价值不在于“抄一个”，而在于理解<strong>动态链接器的最小契约</strong>：只要满足 ELF 执行视图 + 重定位 + init_array，一个 so 就能跑起来。"),
      ]),
    ],
    ["ELF 的链接视图与执行视图分别由哪张表描述？", "自定义 linker 通常跳过哪些系统 linker 的元数据？", "如何在 Frida 中抓到匿名可执行映射？", "从内存镜像重建 ELF 需要补哪些 header 字段？", "怎么识别一个 so 是被自定义 linker 加载的？"],
    "遇到“maps 里看不到却确实在跑”的 so，不要怀疑自己，先假设它走了自定义 linker：抓 mmap/mprotect、找匿名可执行段、再按执行视图还原 ELF。")

add("d07-ebpf-dex.html", "D07", "eBPF 观测：ART DEX 采集与字节码回填", "把观测点放进内核，DEX 从哪来、写到哪去一目了然",
    "eBPF 让分析者可以在内核里挂探针：文件打开、内存映射、系统调用、ART 函数执行都能被记录。对加固与脱壳来说，它提供了一条不依赖注入目标进程的观测通道。",
    "<p>Frida 在进程里跑，壳能看见它；内核里的 eBPF 探针在另一个视角看同一个进程，壳通常看不见。用 eBPF 记录 DEX 文件的加载、mmap 的区间、ART 关键函数的调用，就能把“壳把 DEX 藏在哪、什么时候回填”画出来。</p>",
    [
      ("eBPF 在 Android 上能挂什么", [
        P("Android 内核基于 Linux，支持 <code>kprobe</code>、<code>uprobe</code>、<code>tracepoint</code>、<code>perf_event</code> 等 eBPF 程序类型。受 GKI 与厂商内核裁剪影响，可用性因设备而异，需要 root 或可加载模块的调试环境。"),
        TBL(["探针类型", "观测对象", "典型用途"], [
          ["kprobe", "内核函数入口", "拦截 openat、mmap、mprotect、ptrace 等系统调用"],
          ["kretprobe", "内核函数返回", "拿返回值、统计大小"],
          ["uprobe", "用户态 so 函数 / 偏移", "挂 ART 的 DexFile、ClassLinker、ArtMethod 相关函数"],
          ["tracepoint", "内核静态追踪点", "syscalls、sched、binder"],
          ["ringbuf/perf", "事件回传", "把采集到的事件送到用户态分析程序"],
        ]),
        NOTE("eBPF 不是万能的：内核符号受限、BTF 不一定齐全、Android 上有 SELinux 与 GKI 符号导出限制。工程上通常先在可调试的 AOSP/GKI 设备上做，再考虑量产机。"),
      ]),
      ("为什么盯 ART 的加载链", [
        P("壳可以改 Manifest、改 ClassLoader、改 so 名，但最终要把 DEX 变成可执行代码，绕不开 ART 的几个入口：<code>DexFile::Open</code> / <code>DexFile::OpenMemory</code>、<code>ClassLinker::DefineClass</code>、<code>ArtMethod::RegisterNative</code> 等。"),
        P("对脱壳最有用的是：记录每次 DEX 被打开/映射的地址与大小、记录类被定义时方法体的来源、记录 <code>mprotect</code> 把某段改成可执行。三者合起来，等价于一张“壳加载时间线”。"),
        CODE("用户态配合 eBPF 的事件格式（示意）", '''struct dex_event {
    __u32 pid;
    __u32 tid;
    __u64 timestamp_ns;
    __u64 addr;
    __u64 size;
    __u32 kind;   // 1=openat 2=mmap 3=mprotect 4=uprobe
    char  comm[16];
    char  path[128];
};'''),
      ]),
      ("挂点设计：从系统调用到 ART 符号", [
        P("一套可用的观测方案分两层：系统调用层与 ART 层。"),
        UL([
          "<strong>系统调用层</strong>：<code>openat</code> 看它打开了哪个 dex/so/assets；<code>mmap</code> 记录映射的 fd、offset、prot；<code>mprotect</code> 记录权限变化，尤其是 <code>PROT_EXEC</code>；<code>readlinkat</code> 验证 <code>/proc/self/exe</code> 一类路径。",
          "<strong>ART 层</strong>：通过 <code>/proc/kallsyms</code> 或符号表找到 <code>DexFile::OpenMemory</code> 一类函数偏移，挂 uprobe 打印参数里的 base/size；或者在 <code>ArtMethod</code> 入口处统计调用次数与 <code>entry_point_from_quick_compiled_code</code> 是否被壳改过。",
          "<strong>绑定层</strong>：用 pid、tid 与时间戳把两层事件对齐，得到“文件被读入 → 被 mmap → 被 mprotect 成可执行 → 被 ART 定义类”的因果链。",
        ]),
        FLOW("d07_pipeline", "eBPF 观测 ART DEX 的采集流水线", "内核探针 → ringbuf → 用户态聚合 → 时间线", [
          "在 openat/mmap/mprotect 上挂 kprobe",
          "在 ART 关键函数偏移上挂 uprobe",
          "事件写入 ringbuf，用户态守护进程消费",
          "按 pid 与时间戳对齐，生成加载时间线",
          "从 mmap 区间 dump 出 DEX 镜像",
          "用 jadx 验证并回流到壳分析结论",
        ]),
      ]),
      ("从 mmap 区间到可读 DEX", [
        P("拿到匿名可执行映射或保护为读写的映射后，可以在分析机上按区间读取（例如通过 pidfd 或内核模块的读内存接口）并保存成文件。壳可能把一个 DEX 拆成很多段，也可能在内存里对头部做临时修改。"),
        P("落盘后要做三件事：验证魔数、修 <code>file_size</code> 与 <code>map_off</code>、检查 class_def 与 method 的 <code>code_off</code>。如果是被抽取的 DEX，还会看到方法体为空，需要结合回填事件确认哪些类已经补齐。"),
        TBL(["事件", "含义", "下一步"], [
          ["mmap PROT_READ|PROT_WRITE", "DEX 被解密或读入内存", "记录区间，稍后 dump"],
          ["mprotect PROT_READ|PROT_EXEC", "REGION 变成可执行（可能是 JIT 或 VMP）", "判断是否是自定义 linker 的代码段"],
          ["DexFile::OpenMemory", "ART 开始定义类", "抓 base/size 与来源调用栈"],
          ["方法调用命中空 code_off", "抽取方法未回填", "检查是否被主动调用或等待业务触发"],
        ]),
      ]),
      ("回填验证：用事件证明“哪里填了”", [
        P("想知道某个方法有没有回填，最直接的信号是 <code>ArtMethod</code> 的 <code>entry_point_from_quick_compiled_code()</code> 或 <code>DexFile</code> 中对应 <code>code_item.insns_size</code> 的变化。eBPF 的 uprobe 可以在方法被调用前记录一次、返回后再记录一次，对比 <code>code_off</code> 是否从 0 变成有效值。"),
        P("这比“dump 完用 jadx 看”更确定，因为它给出了<strong>时间与触发源</strong>：是被哪个方法调用触发的、第一次触发发生在启动后多少毫秒、是否与某个线程有关。"),
        NOTE("研究 eBPF 观测时，最好在可控的测试 App 上先做对照：自己写一个带空方法体的小 App，再逐步加上抽取与壳，确认探针能稳定区分“原始、被抽取、已回填”三种状态。"),
      ]),
      ("权限、稳定性与工程边界", [
        P("eBPF 观测的工程难点不在写探针，而在部署：内核版本差异、符号名裁剪、结构体偏移变化、事件量大、以及 Android 的 SELinux 策略。"),
        OL([
          "**先解决权限与加载**：需要 root 或可加载内核模块；加载失败先看内核日志里的 verifier 拒绝原因。",
          "**控制事件量**：只对目标 pid 过滤，避免 system-wide 的 open/mmap 淹没 ringbuf。",
          "**版本适配**：ART 函数符号可能被 stripped 或内联，准备多套偏移并做签名校验。",
          "**数据落地**：事件写二进制日志，解析放到离线完成，避免在设备上做重计算。",
        ]),
      ]),
      ("eBPF、KPM、Frida 怎么分工", [
        P("三种工具在同一项任务里各有位置："),
        TBL(["工具", "运行位置", "优势", "劣势"], [
          ["Frida", "目标进程内", "交互快、Java/native 都能 hook", "壳能检测到"],
          ["KPM", "内核模块", "深度观测、可改内核行为", "需要适配内核、门槛高"],
          ["eBPF", "内核探针", "观测面广、对目标进程透明", "依赖内核能力、结构体偏移要适配"],
        ]),
        P("实战里常见组合是：eBPF 负责“记录壳与系统的交互”，Frida 负责“在应用层验证具体类与方法”，KPM 负责“必须在内核解决的问题”。"),
      ]),
    ],
    ["eBPF 的 kprobe、uprobe、tracepoint 分别挂在哪？", "为什么观察 ART 加载链比只看 maps 更可靠？", "要把系统调用事件与 ART 事件对齐，需要哪几个字段？", "拿到内存映射区间后，如何判断它是 DEX？", "eBPF 观测在量产 Android 设备上会遇到哪些限制？"],
    "eBPF 给脱壳带来的是“时间线”而不是“一个文件”。知道 DEX 什么时候被谁映射、哪段内存被改成可执行、方法体什么时候被填回来，比多 dump 几个文件更有价值。")

# ───────────────────────── 第七部 混淆与 VMP 进阶 ─────────────────────────

add("p03-ollvm.html", "P03", "OLLVM 的 Pass 与识别", "先认出是哪一种混淆，再谈怎么还原",
    "OLLVM 把 LLVM 中间表示上的几类变换做成了 pass：指令替换、虚假控制流、控制流平坦化、函数拆分，后来又有间接跳转、字符串加密等扩展。认识每个 pass 留下的“结构指纹”，是反混淆的第一步。",
    "<p>很多人一看到“混淆”就开始找现成脚本，结果脚本对不上版本。其实混淆器做的事情很套路化：它在 IR 上搭了一层壳，改变的是<strong>控制流与数据流的结构</strong>，不是语义。只要认出是哪一种结构，还原方法就跟着确定了。</p>",
    [
      ("OLLVM 在编译链里的位置", [
        P("OLLVM 是 LLVM 的 fork 或插件，工作在后端优化阶段之后、代码生成之前。它拿到的是 LLVM IR，经过 pass 变换后交给目标后端生成 ARM64 机器码。因此它保护的是 native so，而不是 Java 字节码。"),
        TBL(["层次", "保护的代码", "代表方案"], [
          ["Java 字节码", "dex 方法体", "ProGuard/R8 名称混淆、字符串加密、dex 壳"],
          ["LLVM IR", "so 里的函数", "OLLVM、Hikari、商业 LLVM 混淆"],
          ["虚拟机字节码", "函数执行语义", "VMP（自解释器/自定义指令集）"],
          ["编译为 native", "整个 Java 方法", "Dex2C / 方法转 so"],
        ]),
        NOTE("OLLVM 只保护 native 层。分析 Java 层的壳时用错工具，会觉得“什么也没找到”——先确认目标函数是不是被编译进了 so。"),
      ]),
      ("五类经典 Pass", [
        P("历代 OLLVM 分支名字略有差异，但核心就下面几类："),
        TBL(["Pass", "做了什么", "直观特征"], [
          ["指令替换（sub）", "把一条算术/逻辑指令替换成等价的多条指令", "大量 xor/add/sub/mul 组合，出现常量噪声"],
          ["虚假控制流（bcf）", "插入不透明谓词和永不执行的块", "基本块里出现恒真/恒假条件，跳转互相缠绕"],
          ["控制流平坦化（fla）", "把控制流压平成一个 switch 分发器", "一个循环里包着大 switch，靠状态变量选块"],
          ["函数拆分（split）", "把大函数拆成多个小函数", "大量看似无关的小函数只被调用一次"],
          ["间接跳转/调用（扩展）", "把直接跳转或调用改为查表间接跳转", "ldr/br 或跳转表，目标地址在运行时算"],
          ["字符串加密（扩展）", "字符串字面量在运行时解密", "栈上拼字符串、逐字符异或、解密函数反复调用"],
        ]),
        CODE("OLLVM 平坦化后 IR 的典型形状（伪代码）", '''int func(int x) {
    int state = 0x1A3F;
    while (1) {
        switch (state) {
        case 0x1A3F: ...; state = 0x77C2; break;
        case 0x77C2: ...; state = 0x0B91; break;
        case 0x0B91: ...; state = 0xE3D4; break;
        default: return result;
        }
    }
}'''),
      ]),
      ("从机器码识别 Pass：看结构而不是看指令", [
        P("反编译窗口里全是变量和 goto，但汇编层的结构特征很稳定。以 ARM64 为例："),
        OL([
          "<strong>找分发循环</strong>：一个循环体内部连续出现 <code>cmp</code> + 多个 <code>b.cond</code>，或者 <code>br xN</code> 跳到计算出的表项；循环头部会从某个变量读状态值。",
          "<strong>看状态变量</strong>：每次 case 末尾给状态变量写一个常量，下一轮用它查表。状态值通常是 32/64 位大常量。",
          "<strong>看虚假块</strong>：某些分支的条件由与前文无关的变量决定，但两个分支最终合并回同一块，或者其中一块从不被真实执行（局部变量被写成常量后再判断）。",
          "<strong>看指令替换</strong>：一段代码里出现大量 <code>eor</code>、<code>add</code>、<code>sub</code>、<code>mov</code> 与常量 <code>0x...</code> 组合，本来一条乘法或位运算被拆成多条。",
        ]),
        FLOW("p03_identify", "识别 OLLVM 混淆类型的判断顺序", "先看控制流结构，再看数据流噪声", [
          "确定目标函数是否位于 so、是否由 LLVM 编译",
          "看函数入口附近有没有分发循环与状态变量",
          "检查条件跳转是否出现恒真/恒假的不透明谓词",
          "检查算术指令是否有大量等价替换与常量噪声",
          "检查直接跳转/调用是否变成寄存器间接跳转",
          "对应到具体 pass，再选还原工具",
        ]),
      ]),
      ("控制流平坦化的统一结构", [
        P("不管哪种 OLLVM 分支，平坦化都能抽象成四件东西：<strong>dispatcher</strong>（分发器，通常是 switch 或跳转表）、<strong>state 变量</strong>（记录下一块）、<strong>副状态/不透明谓词</strong>（增加真实目标识别难度）、<strong>真实基本块</strong>（被压平的业务逻辑）。"),
        TBL(["组成", "作用", "还原时的处理"], [
          ["dispatcher", "按 state 选下一块", "先把它识别出来并从 CFG 中去掉"],
          ["state 变量", "保存当前状态", "追踪每个赋值，得到块之间的真实边"],
          ["不透明谓词", "干扰静态分析", "常量折叠、符号执行判定恒值"],
          ["真实块", "原函数逻辑", "按边重新串成顺序 + 条件跳转"],
        ]),
        NOTE("去平坦化不是把 switch 删掉就完事，关键是<strong>恢复真实块之间的跳转关系</strong>。状态变量赋值算错一次，后面的整个 CFG 都会歪。"),
      ]),
      ("间接跳转与间接调用怎么认", [
        P("间接跳转的典型形态是先把目标地址算进寄存器，再执行 <code>br reg</code>；跳转表则把多个偏移量放在只读数据段，用 <code>ldr</code> 取出来加到基址上。<code>adr</code>/<code>adrp</code> + <code>add</code> + <code>ldr</code> + <code>br</code> 是最常见的组合。"),
        P("识别要点：<code>br xN</code> 前一条不是简单的函数返回用途，且 <code>xN</code> 来自数据表或复杂表达式；<code>blr xN</code> 附近的符号引用被抹掉，调用目标在运行时才确定。ida 的交叉引用会显得“断掉”，这反而是一个提示。"),
        CODE("ARM64 间接跳转的常见序列", '''adrp x8, table@PAGE
add  x8, x8, table@PAGE_OFF
ldrb w9, [x8, x10]        ; 取索引/槽位
ldr  x9, [x8, x9, lsl #3] ; 取目标地址
br   x9                   ; 间接跳转'''),
      ]),
      ("识别工具与手段", [
        P("常用工具组合："),
        UL([
          "<strong>IDA / Ghidra 的 CFG 与反编译</strong>：先看控制流图形态，平坦化最显眼（一个大循环里包着 switch 或跳转表）。",
          "<strong>Miasm / Triton</strong>：做符号执行与污点跟踪，自动算出间接跳转的目标。",
          "<strong>angr</strong>：适合小函数的路径探索与状态变量求解。",
          "<strong>IDAPython / Ghidra Script</strong>：批量识别分发器、提取状态赋值。",
          "<strong>编译器 IR 视角</strong>：如果能拿到中间产物，直接看 LLVM IR 比看汇编简单得多。",
        ]),
        P("不要执着一个工具从头跑到尾。常见分工是 IDA 负责定位与可视化，Python 脚本负责批量提取结构，符号执行只用来处理那几个最烦人的间接跳转。"),
      ]),
      ("反混淆的正确顺序", [
        P("好的反混淆流程是“由粗到细”：先让代码结构回到能读的状态，再处理局部噪声。"),
        OL([
          "**归一化 CFG**：标记并合并分发器，得到函数的基本块图。",
          "**识别平坦化**：抽取 state 赋值与真实块，重建块间边。",
          "**消除不透明谓词**：用常量折叠或符号执行把恒真/恒假条件替换掉。",
          "**处理间接跳转/调用**：求解目标地址，把间接边变成直接边。",
          "**指令替换还原**：把等价的多条算术指令折叠回原操作。",
          "**字符串解密**：收集解密函数调用点，批量还原字面量。",
          "**人工复核**：反编译结果能对照原程序的输入输出验证。",
        ]),
        NOTE("反混淆的目标不是“看起来像源码”，而是<strong>语义等价且可验证</strong>。如果还原后的函数算不出与原 so 相同的输出，前面的结构变漂亮也只是自我安慰。"),
      ]),
    ],
    ["OLLVM 工作在编译链的哪一层？它保护 Java 代码还是 native 代码？", "列出五类经典 OLLVM pass 及其结构特征。", "控制流平坦化的四个组成是什么？", "ARM64 间接跳转最典型的前置指令序列是什么？", "为什么反混淆最后一定要做语义验证？"],
    "OLLVM 反混淆是结构化工程：先识别 pass，再恢复 CFG，最后才做局部化简。把顺序做反了，会在错误的图上浪费大量时间。")

add("p04-deflat.html", "P04", "去平坦化：符号执行与微码两条路线", "从 switch 分发器里还原出原来的顺序与分支",
    "去平坦化的核心任务是恢复真实基本块之间的边。工业界有三条路子：模式匹配与结构化、符号执行求解、基于编译器 IR/微码的化简。每一条都有自己的适用边界。",
    "<p>平坦化后的函数像一张被揉成团的纸：内容都还在，但顺序被状态变量切成一块块。去平坦化的目标不是把它熨平，而是找到<strong>每一块真正的后继是谁</strong>。找到边，图就回来了；图回来了，代码就能读。</p>",
    [
      ("三条技术路线怎么选", [
        TBL(["路线", "原理", "适合", "局限"], [
          ["模式匹配 / 结构化", "按分发器与状态赋值模板重写 CFG", "标准 OLLVM、变体少", "对手改模板就失效"],
          ["符号执行 / 约束求解", "从块入口符号执行到跳转，求出下一状态值", "小块、目标明确", "路径爆炸、环境建模难"],
          ["IR / 微码化简", "在反编译器 IR 上重建 switch 与变量", "Hex-Rays、Ghidra 已有 IR", "依赖反编译器质量"],
        ]),
        P("实践中常常三者混用：先模式匹配标出候选块，再用符号执行确认几条难边，最后把结果交给反编译器或 IR 化简。"),
      ]),
      ("第一步：CFG 归一化", [
        P("反编译器展示出来的 CFG 可能经过合并与优化。做去平坦化前，先做几件脏活："),
        UL([
          "把分发器所在的强连通分量圈出来，确认循环边界。",
          "把每个真实块标记为“执行一次后跳回 dispatcher”的节点。",
          "记录所有对 state 变量的写操作，包括立即数写入、表达式写入、寄存器间接写入。",
          "把非真实块（分发器入口、条件判断、辅助块）与真实块分开。",
        ]),
        P("这一步产出并不是最终代码，而是一张“状态-块”映射表：哪个状态值对应哪一个基本块。多数算法都从这张表开始。"),
      ]),
      ("状态变量与调度树", [
        P("每个真实块末尾对 state 写入新值，下一轮分发器按新值选块。这个关系可以画成一张有向图：节点是状态，边是块末尾写入的值。通常这张图会形成一棵或几棵“调度树”。"),
        CODE("状态-块映射的表示（Python 伪代码）", '''state_to_block = {0x1A3F: "B0", 0x77C2: "B1", 0x0B91: "B2"}
edges = {"B0": [0x77C2], "B1": [0x0B91], "B2": []}

# 如果块末尾是条件表达式，就记录两个候选状态
# 例如：state = (a > b) ? 0x77C2 : 0x0B91'''),
        P("如果块末尾写入的是常量，边是唯一的；如果是条件表达式或运算结果，就需要根据上下文推断分支条件。"),
      ]),
      ("符号执行求解真实目标", [
        P("对困难块，可以从块入口建立一个符号状态，把 state 变量符号化，执行到写 state 的位置，得到关于输入的表达式。再结合“下一跳必须在状态表里”的约束，用 Z3 求解出一个可达状态值。"),
        OL([
          "选定块的入口地址，初始化通用寄存器与栈为符号变量。",
          "只跟踪与 state 相关的数据流（taint），减少无关分支。",
          "执行到分发器之前，收集所有可能的 state 表达式与路径条件。",
          "对每个表达式求解，检查结果是否落在状态表内。",
          "把求出的目标地址加入 CFG，继续处理未知块，直到没有新边。",
        ]),
        FLOW("p04_symexec", "用符号执行恢复平坦化边", "符号化 state → 跟踪数据流 → 约束求解 → 补边", [
          "标记真实的调度基本块与 state 变量",
          "对每个块入口建立符号状态",
          "只跟踪与 state 相关的数据流",
          "收集写 state 处的表达式与路径条件",
          "用 Z3 求解并检查结果是否在状态表内",
          "把求出的目标写回 CFG，循环直到收敛",
        ]),
        NOTE("符号执行最大的敌人是路径爆炸和外部调用。把跟踪范围限制在 state 数据流上，不要对整个函数做全符号执行。"),
      ]),
      ("Hex-Rays Microcode 路线", [
        P("IDA 的 Hex-Rays 会把汇编转成 Microcode（微码）中间表示，里面有显式的 <code>mjmp</code>、<code>jz</code> 与变量定义链。基于微码的去平坦化插件，通常做这几件事："),
        UL([
          "在微码里定位分发器的 <code>jmp</code>/<code>switch</code> 与循环。",
          "追踪 state 变量在微码里的 <code>m_define</code> 与引用。",
          "把条件表达式从 state 的赋值链里抽出来，改写成真正的条件跳转。",
          "删掉分发器与无用的状态赋值，重建顺序块。",
        ]),
        P("这条路线的优势是站在反编译器已经做好的变量恢复上，代码量比手写符号执行小；劣势是强依赖 IDA 版本与微码结构，插件需要跟版本维护。"),
        CODE("IDAPython 入口：先找到平坦化循环（示意）", '''import ida_bytes, idc
# 1) 遍历函数内所有基本块，找“多分支 + 回边”的分发器
# 2) 对每个 dispatcher 记录其比较的虚拟变量（state）
# 3) 打印各块末尾对 state 的赋值，作为人工/自动还原的起点
print("TODO: 在 IDA 中结合 Hex-Rays Microcode 遍历 dispatcher 与 state")'''),
      ]),
      ("实战：先做一个小目标", [
        P("不要一上来就对全库去平坦化。正确的起点是：选一个<strong>输入输出已知</strong>的小函数（比如一个哈希函数或校验函数），先手工还原它的真实块顺序，再让自动脚本与之一致。"),
        OL([
          "把目标函数单独拷进 IDB，确认它是 OLLVM 平坦化。",
          "标出 dispatcher、state 变量与所有真实块。",
          "手工写出状态表和块间边的真值，作为 ground truth。",
          "跑自动脚本，对比它恢复的边与手工结果。",
          "把脚本推广到同一 so 的其他函数。",
        ]),
        NOTE("去平坦化的结果一定要回到“程序跑起来是否等价”这一层验证：把还原后的伪代码翻译成 Python，拿原程序相同输入对比输出。"),
      ]),
      ("常见变体与反制", [
        P("现代 LLVM 混淆器会在平坦化上再叠几层：<strong>嵌套平坦化</strong>（一个真实块本身又是平坦化的）、<strong>伪 dispatcher</strong>（多个分发器，其中只有一个是真）、<strong>状态变量多副本</strong>、<strong>不透明谓词决定状态转移</strong>。"),
        TBL(["变体", "表现", "应对"], [
          ["嵌套平坦化", "块内又出现 switch 分发循环", "分层递归处理，先外后内"],
          ["伪 dispatcher", "多个候选分发器，部分没有真实后继", "用可达性与活跃变量筛选"],
          ["状态多副本", "多个变量值相同但分散写入", "做等价类合并，跟踪数据流"],
          ["不透明谓词", "路径条件恒真/恒假", "符号执行求值或常量折叠"],
        ]),
      ]),
    ],
    ["去平坦化的三条路线各有什么优缺点？", "CFG 归一化需要记录哪几类信息？", "什么情况下需要用符号执行而不是模式匹配？", "Hex-Rays Microcode 路线依赖哪些中间表示元素？", "嵌套平坦化应该按什么顺序处理？"],
    "去平坦化的本质是“求边”：把状态变量到真实块的关系恢复出来。把一个小函数的手工结果当成标尺，再去自动化，才不会被漂亮的伪代码骗到。")

add("p05-indirect.html", "P05", "间接跳转、调用与字符串混淆消除", "把运行时才算出来的目标，提前变成静态可读的边",
    "OLLVM 的间接跳转、函数拆分与字符串加密是三类常见“让交叉引用失效”的手法。它们的共同点是：真实目标在运行时才确定，静态分析看不到边。消除它们的办法也类似——把计算过程在分析器里重放出来。",
    "<p>直接跳转在 IDA 里是一条清楚的箭头；间接跳转只有一条 <code>br x9</code>，箭头断了。字符串加密也一样：<code>puts</code> 的参数字面上没有，运行时才拼出来。要让代码重新可读，就得替分析器把那段“运行时计算”提前算一遍。</p>",
    [
      ("间接跳转的三种常见来源", [
        P("机器码里的 <code>br xN</code> 本身不是罪魁祸首，关键是 <code>xN</code> 从哪来："),
        TBL(["来源", "形态", "还原方法"], [
          ["跳转表", "rodata 里的偏移/地址数组 + 索引计算", "读出表项，按基址换算成目标"],
          ["不透明目标计算", "目标地址由常量表达式或状态变量算出", "常量折叠 / 符号执行"],
          ["函数返回地址混淆", "把 LR 改成计算出的地址再 ret", "跟踪栈与 LR 的数据流"],
        ]),
        CODE("跳转表还原的 Python 思路（伪代码）", '''# 假设已从反汇编中得到：base、索引范围 [0, n)、表项步长 step
targets = []
for i in range(n):
    off = read_u32(table_va + i * step)  # 或 s32 相对偏移
    targets.append(base + off)          # 具体公式按指令序列定
print(", ".join(hex(t) for t in targets))'''),
      ]),
      ("间接调用与调用混淆", [
        P("调用混淆有两类：一是把 <code>bl func</code> 改成 <code>blr xN</code>，把函数地址藏在数据表或计算里；二是把简单调用改写成多个包装函数、参数变换、返回值变换。"),
        UL([
          "<strong>间接调用</strong>：在调用点前找寄存器定义链，常数或表项都可以直接还原；遇到复杂表达式就用符号执行或 Unicorn 模拟这一小段。",
          "<strong>函数拆分</strong>：识别只被调用一次的小函数，把调用链内联回原函数；IDA 的 “Force call” 或脚本化内联都能做。",
          "<strong>包装调用</strong>：看参数是否经过固定变换（加减常量、异或、指针偏移），把这些变换还原回原参数。",
        ]),
        NOTE("不要把每一个 <code>blr</code> 都当成混淆。C++ 虚函数、回调表、JNI 函数指针都是合法的间接调用；先看数据结构与上下文。"),
      ]),
      ("用模拟执行解决“算不出来”的目标", [
        P("当目标地址依赖运行期内存（比如解密过的表）时，静态读表会失败。这时可以用 Unicorn 把从函数入口到跳转点的那段指令跑一遍，给它映射好数据段与栈，就能拿到真实目标。"),
        OL([
          "把目标函数所在的段按 ELF 镜像映射进 Unicorn。",
          "如果中间依赖外部调用，为这些调用返回占位值或 hook 掉。",
          "在跳转指令处做 hook，读寄存器得到目标地址。",
          "把拿到的目标写回 IDA/Ghidra 的 CFG，形成直接边。",
        ]),
        P("这类小段模拟不需要完整的 Android 环境，只依赖纯计算与只读数据，成功率比全函数 unidbg 高得多。"),
      ]),
      ("字符串加密：找到解密函数", [
        P("字符串混淆的典型模式：函数里不再出现明文字符串，而是调用一个解密函数，传入密文指针、长度、密钥，返回栈上或堆上的明文。解密函数的形态很有规律：逐字符读取、异或/加减、再写入目标缓冲区。"),
        TBL(["识别信号", "说明"], [
          ["同一段小函数被大量调用", "每次传不同密文与长度"],
          ["循环里出现单字节读写", "逐字符解密"],
          ["固定密钥常量", "异或值、乘积常量、哈希种子"],
          ["输出缓冲区在栈上", "常见于本地临时字符串"],
          ["调用点紧跟字符串比较/打印", "解密后马上被使用"],
        ]),
        CODE("静态还原字符串的两种办法（伪代码）", '''# 方法 A：把解密函数翻译成 Python 后批量跑
def decrypt(cipher: bytes, key: int) -> bytes:
    return bytes((b ^ key) for b in cipher)

# 方法 B：在 Frida 里 hook 解密函数，打印入参与返回值
# Interceptor.attach(ptr(decrypt), {
#   onEnter(args) { this.src = args[0]; this.len = args[1].toInt32(); },
#   onLeave(ret) { console.log(hexdump(this.src, {length: this.len}), ret); }
# });'''),
        P("能静态还原的优先静态还原，快且可批量；只有密钥依赖运行时状态（比如设备信息）时才用动态 hook。"),
      ]),
      ("字符串还原后的批处理", [
        P("一个真实的 so 可能有上千个加密字符串。手动复制太慢，可以用脚本化流程："),
        OL([
          "从反汇编里收集所有解密函数调用点的密文地址与长度。",
          "把解密函数用 Unicorn 或 Python 重写，批量计算出明文。",
          "把明文写回 IDB 的注释，或直接 patch 成可见字符串。",
          "统计高频明文字符串，反推业务语义（URL、日志、错误信息、类名）。",
        ]),
        NOTE("注意字符编码与结尾符：有的解密函数输出 UTF-8 但不带 <code>\\0</code>，有的输出是 UTF-16。批处理时把长度与编码一起记录，避免乱码。"),
      ]),
      ("和 VMP 的边界", [
        P("间接跳转与字符串加密仍然保留了原始函数的结构，只是把“边”和“字面量”藏了起来。VMP 不一样：它把整段函数翻译成自己的字节码，用一个解释器执行，分析者面对的是解释器的上下文无关代码。"),
        TBL(["手法", "原始语义是否以原指令存在", "还原目标"], [
          ["间接跳转", "是，只是跳转目标被隐藏", "恢复 CFG 的边"],
          ["函数拆分/调用混淆", "是，只是调用关系被改写", "内联与还原调用"],
          ["字符串加密", "是，字面量被加密", "批量解密字符串"],
          ["VMP", "否，原始指令被转成自定义字节码", "还原解释器语义与字节码"],
        ]),
        P("先把前三种清干净，再进 VMP。否则你会在带着一堆假边和假调用的函数里做虚拟化还原，难度翻倍。"),
      ]),
      ("工程化建议", [
        P("把这三类还原做成脚本库而不是一次性手工操作：跳转表解析、Unicorn 小段模拟、解密函数重写各写成一个可复用模块，输入是反汇编器导出的 JSON，输出是补丁文件或注释脚本。"),
        FLOW("p05_cleanup", "反混淆的三步清理顺序", "先补 CFG 边，再还原调用关系，最后解字符串", [
          "收集所有间接跳转并还原目标",
          "内联拆分函数、还原包装与参数变换",
          "批量重写字符串解密函数",
          "把注释与边写回 IDA/Ghidra",
          "用原程序输入输出做语义回归",
        ]),
        NOTE("还原的质量标准是“别人拿到你的 IDB 能直接读懂函数”，而不是只有你自己知道脚本怎么跑。"),
      ]),
    ],
    ["间接跳转的三个常见来源分别怎么还原？", "怎么区分合法的 C++ 虚调用与混淆后的间接调用？", "什么时候该用 Unicorn 模拟一小段代码？", "字符串解密函数的五个识别信号是什么？", "为什么应该先清掉间接跳转和字符串混淆，再做 VMP？"],
    "间接跳转与字符串加密都属于“边和字面量被藏起来”，还原它们靠的是重放运行时计算，而不是猜。把这些脏活脚本化，后面 VMP 才有干净的输入。")

add("p06-string-obf.html", "P06", "Java 层混淆：字符串、反射与动态加载", "R8 之后的代码为什么变得没法读，以及从哪几个口子拆",
    "Java 层混淆通常由 ProGuard/R8 完成：改名、内联、字符串加密、反射、动态代理，再加上加固壳的动态加载。它的目的与 native 混淆不同——不是让你看不懂指令，而是让你找不到类和方法的入口。",
    "<p>用 jadx 打开一个经过 R8 的 App，常见景象是：类名变成 <code>a.a.a</code>，方法体里到处是 <code>StringBuilder</code> 与反射，真正的类藏在动态加载的 dex 或 assets 里。它不是不可读，而是入口被藏起来了。</p>",
    [
      ("Java 层混淆都有哪些", [
        TBL(["手法", "表现", "还原思路"], [
          ["名称混淆", "类名/方法名/字段名变成短名", "靠调用链、字符串常量、注解恢复语义"],
          ["字符串加密", "字符串常量被替换成解密调用", "hook 解密方法或静态还原"],
          ["反射", "Class.forName / Method.invoke", "从字符串或注册表反推目标类"],
          ["动态代理", "Proxy.newProxyInstance + InvocationHandler", "找接口与 handler 的调用关系"],
          ["控制流混淆", "switch/goto/异常驱动", "还原 switch 分派表，合并基本块"],
          ["资源混淆", "resources.arsc 重命名、assets 加密", "运行时 hook AssetManager / Resource"],
        ]),
        NOTE("OLLVM 保护的是 native 函数；Java 层混淆保护的是<strong>类结构与调用入口</strong>。两套工具经常一起出现：入口在 Java，核心算法在 so。"),
      ]),
      ("字符串解密：先找解密函数", [
        P("字符串加密的常见形态是一个静态解密方法，入参为 int id、String 密文或 byte 数组，返回值解密后的字符串。它可能被几百个地方调用。"),
        CODE("常见的字符串解密调用形态（反编译伪代码）", '''String url = a.b("x7f3a9c2d");            // 单参数密文
String msg = c.d(0x1A3F, 12);            // id + 长度
String key = e.f(getResources(), 7);      // 依赖 Context/资源'''),
        P("处理方法："),
        UL([
          "先看它有没有明显的解密逻辑（常数异或、Base64、AES 解密调用链），能静态重写就直接批量还原。",
          "如果解密依赖运行时数据（设备 ID、资源），用 Frida hook 解密函数，记录<strong>入参 + 返回值 + 调用点</strong>，跑一遍业务流程后就收集齐了。",
          "把还原出的字符串按调用点写回注释，优先标出 URL、类名、JSON key、错误提示。",
        ]),
      ]),
      ("反射与 Class.forName 的定位", [
        P("反射会把一个清楚的 <code>new Foo().bar()</code> 变成 <code>Class.forName(\"com.x.Foo\").getMethod(\"bar\").invoke(...)</code>。在混淆后，类名字符串本身就是最好的线索：即使它也被加密，解开后就能把类与调用点连起来。"),
        FLOW("p06_reflect", "从反射调用还原目标类", "找字符串 → 找类加载 → 追方法表 → 补调用边", [
          "收集所有 Class.forName / loadClass 的字符串实参",
          "字符串被加密时先做静态或动态解密",
          "按类名找到目标类与 ClassLoader",
          "解析 getMethod/invoke 的方法名与签名",
          "把反射调用还原成直接调用并标注",
          "验证方法表是否与混淆前一致",
        ]),
        P("如果字符串是运行时拼出来的，就在 <code>Class.forName</code> 与 <code>Method.invoke</code> 上下断点，打印真正传入的 name 与参数类型。"),
      ]),
      ("动态加载与 ClassLoader", [
        P("加固壳与插件化框架都会使用自定义 ClassLoader 加载 dex：<code>DexClassLoader</code>、<code>PathClassLoader</code>、<code>InMemoryDexClassLoader</code>，甚至从内存直接构造 <code>DexFile</code>。分析时要回答三个问题：dex 从哪来？加载进哪个 ClassLoader？类怎么被找到？"),
        TBL(["加载方式", "dex 来源", "观测点"], [
          ["PathClassLoader", "APK 内的 dex / 已安装路径", "Application 默认 ClassLoader"],
          ["DexClassLoader", "任意可读文件路径", "构造参数：dexPath、optimizedDirectory"],
          ["InMemoryDexClassLoader", "ByteBuffer（内存中的 dex）", "构造参数里的 ByteBuffer 与 size"],
          ["自定义 ClassLoader", "壳自己解密或从 assets/网络获取", "findClass / loadClass 的调用与返回"],
        ]),
        CODE("Frida 观察 loadClass 的实际类名（示意）", '''var ClassLoader = Java.use("java.lang.ClassLoader");
ClassLoader.loadClass.overload("java.lang.String").implementation = function (name) {
  var c = this.loadClass(name);
  if (name.indexOf("com.") >= 0) console.log("[loadClass] " + name + " -> " + c);
  return c;
};'''),
      ]),
      ("控制流混淆与栈上字符串", [
        P("Java 层也会做控制流混淆：把顺序代码改成 switch 状态机、用 goto 乱跳、用异常做跳转、把简单分支拆成多层 if。这些不一定来自 OLLVM，很多是商业混淆器或壳的产物。"),
        P("栈上字符串的识别很简单：看反编译代码里有没有连续给一个 <code>byte[]</code> 赋值再 <code>new String(...)</code>，或者大量 <code>StringBuilder.append</code> 拼一个常量串。用 Frida hook <code>String</code> 构造与 <code>StringBuilder.toString</code>，加上调用栈过滤，就能把运行时真正用到的字符串抓出来。"),
        NOTE("Java 层控制流混淆的还原优先级低于字符串与反射：先把入口和常量还原出来，很多 switch 状态机自然就能读懂。"),
      ]),
      ("资源混淆与 assets", [
        P("资源混淆通常改两处：<code>resources.arsc</code> 里的资源名与路径，<code>AndroidManifest.xml</code> 中的引用。表现为反编译后资源名变成 <code>a</code>、<code>b</code>，布局 XML 的可读性下降。"),
        P("对逆向真正有价值的是 assets：加密的配置文件、so、dex、lua 脚本经常藏在这里。可以观察 App 启动时的 <code>AssetManager.open</code>、<code>getAssets().openFd</code> 调用，配合文件头魔数与解密函数定位明文。"),
      ]),
      ("实战顺序", [
        P("面对一个 R8 + 加固的 App，按下面的顺序推进不容易迷路："),
        OL([
          "**先看 Manifest 与入口**：壳 Application、主 Activity、加载的 so。",
          "**定位动态加载**：ClassLoader 构造、DexFile 来源、assets 里的加密文件。",
          "**解开字符串**：找解密函数，静态重写或动态 hook。",
          "**还原反射**：用解密后的类名打通调用链。",
          "**最后读算法**：Java 层只是壳，核心算法大概率在 so 里，转入 native 分析。",
        ]),
        NOTE("有时候 App 里还有多个分包（split APK）或远端下发 dex。分析前先确认你手上的 APK 是完整的，否则会对着空方法怀疑人生。"),
      ]),
    ],
    ["Java 层混淆和 native OLLVM 混淆在保护对象上有什么区别？", "字符串解密函数一般有哪些特征？", "反射调用还原的三个步骤是什么？", "DexClassLoader 与 InMemoryDexClassLoader 的 dex 来源有什么不同？", "分析一个带加固的 App，为什么应该先看动态加载再看算法？"],
    "Java 层混淆让你“找不到门”，不是让你“算不出数”。先还原加载链、字符串与反射，把门找出来，再进 native 读算法。")

add("p07-vmp.html", "P07", "VMP 的 Handler 表与字节码还原", "虚拟机没有变，变的是寄存器放在哪、指令长什么样",
    "VMP 把原始函数编译成一套自定义字节码，用一个解释器循环执行。要还原它，关键是找到解释器的分发器、handler 表与字节码存储区，并把每个 handler 的语义识别出来。",
    "<p>VMP 听起来很高级，结构却相当固定：一段字节码、一个取指循环、一张 handler 表、一个虚拟寄存器/栈。分析者要做的就是三件事：<strong>找到字节码在哪、认全 handler 在干嘛、把执行序列翻译回原语义</strong>。</p>",
    [
      ("VMP 的分层模型", [
        P("可以把 VMP 看成一台“迷你 CPU”："),
        TBL(["组件", "类比", "作用"], [
          ["字节码区", "程序内存", "原始函数的虚拟化指令流"],
          ["VIP / PC", "程序计数器", "指向当前虚拟指令"],
          ["虚拟寄存器 / VSP", "通用寄存器 / 栈", "保存操作数、上下文"],
          ["dispatcher", "取指译码", "从字节码读出操作码，跳到 handler"],
          ["handler 表", "指令集实现", "每个 opcode 对应的执行代码段"],
          ["VM 上下文", "CPU 状态", "真实寄存器、虚拟寄存器、密钥、调度信息"],
        ]),
        NOTE("VMP 的第一道门槛不是某个具体 handler，而是<strong>VM 上下文结构体</strong>：找到它，就同时找到了虚拟寄存器与字节码指针。"),
      ]),
      ("找 dispatcher", [
        P("解释器的核心是一个循环：读 opcode → 查 handler → 跳转 → handler 执行完回循环。<code>dispatcher</code> 通常表现为一个间接跳转或一个大 switch，且被大量 handler 块作为回边指向。"),
        UL([
          "在 IDA 里找被很多块跳回的同一个块，且该块里有 <code>br</code> 或 switch。",
          "找跳转表：<code>adrp/add/ldr/br</code> 组合指向 rodata 里的连续 32 位/64 位表项。",
          "找 opcode 解析：<code>ldrb</code> 读 <code>[VIP]</code>，然后 <code>and</code>/<code>mul</code>/<code>lsr</code> 解码出索引，再到表里取 handler 地址。",
          "用 Frida Stalker 或 QBDI 记录执行轨迹，统计每个 handler 块的命中次数与跳转关系，自动把 dispatcher 和 handler 表聚类出来。",
        ]),
        FLOW("p07_dispatcher", "从 dispatcher 定位 VMP 组件", "找循环 → 找跳转表 → 找上下文 → 读字节码", [
          "找被大量回边的解释器分发块",
          "沿间接跳转找到 handler 表",
          "在 handler 中找公共上下文寄存器（通常是 x19/x20 等）",
          "从上下文字段定位 VIP 与虚拟寄存器",
          "记录字节码区范围与读取方向",
          "对 handler 聚类，按行为分组",
        ]),
      ]),
      ("handler 语义识别", [
        P("每个 handler 通常只做一件小事：寄存器加减、内存读写、条件跳转、调用外部函数、退出解释器。识别方法有三种："),
        OL([
          "**静态读汇编**：ARM64 handler 一般十几到几十条指令，看它读写虚拟寄存器的偏移，再看真实操作（<code>add</code>、<code>eor</code>、<code>ldr</code>、<code>str</code>）。",
          "**动态 trace**：把同一个 handler 在不同输入下跑几次，记录虚拟寄存器与内存的变化，反推语义。",
          "**符号执行**：对单个 handler 做小范围符号执行，得到输入输出关系，再匹配到常见指令。",
        ]),
        TBL(["handler 类型", "常见特征", "语义"], [
          ["算术类", "add/sub/mul/eor/and 作用于虚拟寄存器", "ADD/SUB/XOR/AND/SHL…"],
          ["内存类", "ldr/str 使用“虚拟基址 + 偏移”", "LOAD/STORE"],
          ["分支类", "比较后改写 VIP，不一定退出字典", "JMP/JCC"],
          ["调用类", "blr 到真实函数或退出解释器", "CALL/RET"],
          ["搬移类", "在两个虚拟寄存器间 mov 或栈操作", "MOV/PUSH/POP"],
        ]),
      ]),
      ("字节码抽取", [
        P("字节码可能直接存在 so 的只读段里，也可能是加密后放在数据段、运行时才解密到堆上。判断方法是看 dispatcher 读取 <code>VIP</code> 指向的内存区域：静态能读到的就是明文段；只有运行时才出现的就是动态解密。"),
        P("抽取时要做三件事：记录起始地址与长度、确认字节码的编码方式（定长 opcode + 变长立即数？）、把 VIP 的每一条取值记录成序列。用 trace 得到的“执行流”往往比静态 dump 更可靠，因为混淆字节码里可能夹杂无效数据。"),
        CODE("从 trace 恢复字节码序列（伪代码）", '''events = load_trace("vmp_trace.log")   # [(vip, opcode, handler_id, vregs...), ...]
bytecode = b""
for e in events:
    if e.vip == last_vip: continue        # 同一个 VIP 重复执行
    bytecode += bytes([e.opcode])
print("unique virtual instructions:", len(bytecode))'''),
      ]),
      ("从字节码到 IR / 反编译", [
        P("拿到 handler 语义表与字节码后，就可以把虚拟机指令逐条翻译成中间表示（IR）。这一步的做法类似写一个反汇编器：每条虚拟指令 → 一条或几条 IR 指令 → 再做常量传播、死代码消除、控制流化简。"),
        OL([
          "为每个 handler 建一张语义模板：输入虚拟寄存器、输出虚拟寄存器、副作用。",
          "按 VIP 线性扫描字节码，遇到分支 handler 就建立跳转关系。",
          "生成 LLVM IR 或简单的三地址码 IR。",
          "用标准优化 pass 做常量折叠、复制传播与死代码消除。",
          "输出伪代码或 C，再与原程序对照。",
        ]),
        NOTE("不要在 handler 级别纠结“能不能完全自动化”。先把常见 20% 的 handler 认出来，通常就能覆盖 80% 的虚拟指令。"),
      ]),
      ("不同 VMP 的差异", [
        P("商业壳与开源方案的 VMP 差异很大：有的基于寄存器式虚拟机（每条指令几个虚拟寄存器），有的基于栈式虚拟机（push/pop 操作数栈）；有的每个函数一个解释器，有的所有函数共用一个解释器；有的在字节码里插花指令，有的周期性重排 handler 表。"),
        TBL(["差异点", "识别信号", "对还原的影响"], [
          ["寄存器机 / 栈机", "handler 读写固定偏移还是操作 VSP", "决定 IR 的形态"],
          ["独立/共享解释器", "dispatcher 数量与调用点", "影响批量处理方式"],
          ["handler 表是否加密", "表项地址是否在运行期被解密", "需要先 dump 解密后的表"],
          ["字节码是否加密", "VIP 区是否运行时才可读", "必须动态 trace"],
          ["花指令/无效字节码", "trace 中出现从未执行的 VIP", "以动态执行流为准"],
        ]),
      ]),
      ("还原完整性的判断", [
        P("VMP 还原最怕“看起来翻译完了，其实漏了分支”。验证方法有三层："),
        UL([
          "**覆盖率**：统计 trace 中出现的 handler 是否都有语义映射；未映射 handler 有多少次命中。",
          "**语义回归**：选若干组输入，对比原 so 执行结果与还原后伪代码的执行结果。",
          "**人工抽查**：随机抽几个虚拟函数，手工推演几条字节码，确认与 IR 一致。",
        ]),
        NOTE("如果某个关键函数一直没被 trace 到，先确认是否走了另一条解释器路径或被动调用，而不是假设它没执行。"),
      ]),
    ],
    ["VMP 的六个核心组件是什么？", "如何在 IDA 中找到 dispatcher 与 handler 表？", "handler 语义识别有哪三种方法？", "为什么 trace 得到的字节码比静态 dump 更可靠？", "判断 VMP 还原是否完整的三层标准是什么？"],
    "VMP 不是魔法，它是解释器。找到上下文、表、字节码三样东西，再把 handler 语义一条条补全，剩下的就是写反汇编器的耐心活。")

add("p08-ai-vmp.html", "P08", "AI 辅助还原 VMP 字节码", "让模型做模式识别与语义标注，让验证器做最终裁判",
    "LLM 在 VMP 还原里最擅长的事，是读短小的 handler 汇编、给出语义候选、批量聚类相似块；最不擅长的事，是在没有验证的情况下“编一个看起来很合理的还原结果”。把两者分开，才能用好 AI。",
    "<p>一个中等规模的 VMP 可能有几百个 handler，每个 handler 几十条 ARM64 指令。人工逐个读要几天，而这恰好是模型擅长的区间：短片段、有明确汇编语义、可以批量给出候选标签。关键在于，候选要经过程序验证，而不是直接相信。</p>",
    [
      ("LLM 能做什么、不能做什么", [
        TBL(["任务", "适合度", "原因"], [
          ["短 handler 汇编语义标注", "高", "片段短、语义局部、可批量"],
          ["相似 handler 聚类", "高", "按指令形态与寄存器使用模式分组"],
          ["生成 IDA/Ghidra 脚本", "中", "能写骨架，需人工校验 API 细节"],
          ["在没有 trace 时猜 VM 结构", "低", "容易编造上下文布局"],
          ["直接输出“还原后的源码”", "低", "缺少验证，幻觉严重"],
        ]),
        NOTE("把模型当<strong>助教</strong>而不是<strong>解题者</strong>：让它做候选生成、解释、脚本草稿，最终结论由 trace、模拟执行与输入输出对比来裁决。"),
      ]),
      ("从 handler 聚类开始", [
        P("不要一上来让模型看一整个函数。先做聚类：用动态 trace 把命中过的 handler 地址收集起来，对每个 handler 抽取指令特征（操作码序列、读写寄存器、访问的栈偏移、是否调用外部函数），把特征相近的归为一组。"),
        OL([
          "从 trace 中统计出现的 handler 地址与命中次数。",
          "对每个 handler 反汇编成 10–40 条指令的短片段。",
          "按“内存访问 / 算术运算 / 分支 / 调用 / 退出”粗分组。",
          "对每组抽 3–5 个代表送给模型，要求给出语义标签与依据。",
          "用同一组的其他 handler 验证标签是否一致。",
        ]),
        FLOW("p08_cluster", "AI 辅助的 handler 语义标注流程", "trace 聚类 → 代表样本 → 模型标注 → 规则验证 → 人工复核", [
          "从动态 trace 收集命中过的 handler 地址",
          "按指令特征自动聚类",
          "每组抽代表片段交给模型标注语义",
          "用符号执行或规则验证标注结果",
          "把确认的语义写回语义表",
          "用语义表驱动字节码还原与回归测试",
        ]),
      ]),
      ("提示链与知识库怎么搭", [
        P("让模型稳定输出，需要固定的上下文与输出格式。一个可用的提示链分四层："),
        UL([
          "<strong>角色与边界</strong>：告诉它这是 ARM64 用户态代码，任务是识别语义，不允许编造不存在的字段。",
          "<strong>指令参考</strong>：给出常见 ARM64 指令的语义表（add/adrp/ldr/str/br/blr/ret…）。",
          "<strong>上下文示例</strong>：给 2–3 个已知 handler 的汇编与标注作为 few-shot。",
          "<strong>输出格式</strong>：固定 JSON，例如 <code>{\"semantic\":\"ADD\",\"dst\":\"vreg+0x10\",\"src1\":\"vreg+0x08\",\"src2\":\"imm\"}</code>，便于程序消费。",
        ]),
        CODE("handler 标注的 JSON 输出约定（示意）", '''{
  "handler_addr": "0x1a2b3c",
  "semantic": "ADD_VREG_IMM",
  "inputs": ["vreg[0x10]", "imm"],
  "outputs": ["vreg[0x10]"],
  "side_effect": "updates_flags",
  "confidence": 0.72
}'''),
      ]),
      ("用 MCP 把模型接到反汇编器上", [
        P("MCP（Model Context Protocol）给模型提供了一套标准工具接口：读反汇编、读函数、读交叉引用、重命名变量。相比把整段反汇编贴进 prompt，MCP 的好处是模型可以按需取数、逐层下钻。"),
        P("典型工作流：让模型通过 MCP 工具获取某个 handler 的反汇编与调用关系 → 结合 trace 的命中序列 → 提出语义假设 → 调用模拟执行工具验证 → 把确认结果写回注释。"),
        TBL(["工具能力", "用途"], [
          ["反汇编/反编译读取", "拿当前函数、基本块、伪代码"],
          ["交叉引用与调用图", "查 handler 从哪来、调到哪去"],
          ["内存读取", "读 handler 表与字节码区"],
          ["脚本执行", "跑验证脚本，检查语义表是否覆盖"],
          ["注释/重命名写回", "把确认的语义固化回 IDB"],
        ]),
      ]),
      ("自动化还原流水线", [
        P("把上面的环节串起来，就是一条半自动流水线：收集 trace → 聚类 → 模型标注 → 规则/模拟验证 → 生成 IR → 语义回归。"),
        OL([
          "用 Frida/QBDI 跑目标函数，记录 VIP、opcode、handler 地址与虚拟寄存器快照。",
          "统计命中过的 handler 集合，按特征聚类。",
          "对每个簇调用模型得到语义候选，置信度低的留人工。",
          "用 Unicorn 对单个 handler 做小段模拟，验证输入输出是否与标注一致。",
          "把通过验证的语义写入表，生成字节码反汇编与 IR。",
          "拿原函数与还原函数对拍输入输出，失败的函数回到第 1 步补 trace。",
        ]),
      ]),
      ("验证：不要把“看起来对”当成“真的对”", [
        P("模型最大的风险不是不会，而是很自信地给出错误答案。所有 AI 输出都必须落到可执行的验证上："),
        TBL(["验证层", "做法", "能发现什么问题"], [
          ["handler 级", "Unicorn 单 handler 模拟对比", "语义标错、寄存器偏移标错"],
          ["函数级", "原 so 与还原伪代码对拍输入输出", "字节码漏译、分支恢复错"],
          ["路径级", "同一输入下 trace 对比虚拟指令序列", "控制流边恢复错误"],
          ["人工级", "抽查低置信度 handler 与关键分支", "聚类错误、上下文依赖错误"],
        ]),
        NOTE("保存每一次模型标注的置信度与验证结果。后面换模型或换提示词时，可以用同一批样本做回归，而不是重新踩一遍坑。"),
      ]),
      ("风险与合规", [
        P("AI 辅助逆向要考虑三类风险：一是<strong>幻觉</strong>，导致错误结论进入分析报告；二是<strong>数据外泄</strong>，把保密样本的反汇编发给外部模型；三是<strong>过度自动化</strong>，在没理解机理的情况下批量套用脚本，遇到变体就全面失效。"),
        P("实践建议：敏感样本只使用本地模型或离线环境；所有模型输出都记录来源与验证证据；在报告里区分“模型推测”与“实验验证”的结论。"),
      ]),
    ],
    ["LLM 在 VMP 还原中适合做什么、不适合做什么？", "为什么先做 handler 聚类再交给模型？", "一个稳定的 handler 标注提示链包含哪四层？", "MCP 能给模型提供哪几类工具能力？", "如何验证 AI 标注的 handler 语义？"],
    "AI 把几百个 handler 的阅读量变成了批量任务，但还原结果的正确性只能由模拟执行、trace 对比和输入输出回归来保证。模型负责候选，验证器负责裁决。")