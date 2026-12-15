# -*- coding: utf-8 -*-
"""向指定章节追加“新增讲解 + 动图播放器”，并同步更新分部页/首页统计。"""
import json, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM_INDEX = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))

# 章节 -> (小节编号, 标题, 讲解HTML, 动画key)
ADDITIONS = {
    "ch/06-open.html": (
        "深入：PLT 与 GOT —— 为什么第一次调用特别慢",
        """
<p>把 so 映射进内存，只是让代码“在场”；真正让调用跑起来的是<strong>符号解析</strong>。Android 用的 bionic linker 默认开启<strong>懒绑定（lazy binding）</strong>：第一次调用某个外部函数时，PLT 桩会跳到一个解析器桩，由动态链接器查符号表、算出真实地址，再把地址<strong>写回 GOT</strong>。从第二次起，调用就只多一次间接跳转。</p>
<p>这个设计是为了启动速度：一个 so 往往引用了几百个外部符号，但一次运行真正用到的可能只有十几个。把解析推迟到“用的时候”，启动时就省下了大量查表与重定位。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>发生了什么</th><th>代价</th></tr></thead><tbody>
<tr><td>第一次调用</td><td>PLT → resolver → 查符号 → 回填 GOT</td><td>慢，但只发生一次</td></tr>
<tr><td>后续调用</td><td>PLT → 读 GOT → 直接跳到真实函数</td><td>多一次间接跳转</td></tr>
<tr><td>绑定失败</td><td>符号找不到，进程直接 abort</td><td>表现为启动即崩</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>调试“某个 so 加载后崩在奇怪位置”时，先看 <code>LD_DEBUG=bindings</code> 或 linker 日志里是哪个符号没解析到。PLT/GOT 这一层的问题，报错往往不在调用点，而在第一次触碰它的地方。</div></aside>
""",
        "a_plt",
    ),
    "ch/07-ptrace.html": (
        "深入：一次完整的 ptrace 注入时序",
        """
<p>前面把 ptrace 拆成了“暂停、读写寄存器、继续”这些原语。把它们串起来，就是一次完整的<strong>远程注入</strong>：注入方不需要把代码写进目标文件，而是借目标进程自己的手、按目标进程自己的权限，去调用一次 <code>mmap</code> 和 <code>dlopen</code>。</p>
<ol>
<li><strong>attach</strong>：<code>PTRACE_ATTACH</code> 让目标线程停下，建立观察关系；随后 <code>waitpid</code> 等到它真的停住。</li>
<li><strong>找入口</strong>：读取目标寄存器（<code>PTRACE_GETREGS</code>），保存现场；找一个必然会被调用的函数地址当“跳板”。</li>
<li><strong>调 mmap</strong>：把 PC 改成 <code>mmap</code>，参数寄存器填上长度与权限，<code>PTRACE_CONT</code> 让它执行，再读返回值拿到新内存地址。</li>
<li><strong>写载荷</strong>：<code>PTRACE_POKEDATA</code> 把一小段 shellcode 写进那块内存。</li>
<li><strong>调 dlopen</strong>：同样改 PC 与参数，让目标自己执行 <code>dlopen("/data/local/tmp/x.so")</code>。</li>
<li><strong>还原</strong>：写回原始寄存器，<code>PTRACE_DETACH</code> 放手，目标继续跑，像什么都没发生。</li>
</ol>
<div class="code">
<div class="code-title">注入时序的关键调用（示意）</div>
<pre><code>ptrace(PTRACE_ATTACH, pid, 0, 0);
waitpid(pid, &amp;status, 0);
ptrace(PTRACE_GETREGS, pid, 0, &amp;regs);      // 保存现场
// 改 regs.pc = mmap; 改参数寄存器; PTRACE_SETREGS; PTRACE_CONT
// 读返回值 -> 得到 remote buffer
// PTRACE_POKEDATA 写入 shellcode
// 同样方式调 dlopen(path)
ptrace(PTRACE_SETREGS, pid, 0, &amp;orig);      // 还原现场
ptrace(PTRACE_DETACH, pid, 0, 0);</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>注入是否“干净”，看三件事：<strong>现场有没有还原</strong>、<strong>临时内存有没有释放</strong>、<strong>线程有没有停在安全点</strong>。任何一项没做好，目标进程都会在之后某个随机时刻崩掉，而且栈回溯完全对不上。</div></aside>
""",
        "a_ptrace",
    ),
    "ch/08-fork.html": (
        "深入：Zygisk 的 specialize 回调窗口",
        """
<p>Zygisk 的模块不是“随便找个时机注入”，而是被<strong>明确安排在 fork 之后、specialize 之前</strong>。这个窗口很窄，但刚好满足两个条件：子进程已经独立（有自己的地址空间），而 Java 世界还没开始（framework 还没初始化完）。</p>
<p>在这个窗口里，模块的 so 被 <code>dlopen</code> 进子进程，注册 native hook；等 specialize 完成、<code>ActivityThread.main</code> 跑起来时，hook 已经就位。早一步，zygote 还是共享的，动它会波及所有 App；晚一步，Java 类已经加载，再挂 hook 就要面对类初始化顺序的问题。</p>
<div class="tbl"><table>
<thead><tr><th>时机</th><th>进程状态</th><th>适合做什么</th></tr></thead><tbody>
<tr><td>fork 之前（zygote 内）</td><td>共享地址空间</td><td>预加载公共库、准备资源</td></tr>
<tr><td>fork 之后、specialize 之前</td><td>子进程独立、Java 未起</td><td>dlopen 模块、注册 native hook</td></tr>
<tr><td>specialize 之后</td><td>Java 世界已启动</td><td>Java 层 hook、替换类</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>Zygisk 的 <code>preAppSpecialize</code> 与 <code>postAppSpecialize</code> 是两个不同的钩子：前者在降权与设置包名之前，后者之后。需要根据包名过滤时，要看清楚自己用的是哪一个——在 pre 阶段，包名可能还没设好。</div></aside>
""",
        "a_zygisk",
    ),
    "ch/12-java.html": (
        "深入：ARTMethod —— Java 调用的真正落点",
        """
<p>Java 层的一次方法调用，在 ART 里最终落到一个叫 <code>ArtMethod</code> 的结构体上。它记录了“这个方法属于哪个类、在 dex 里是第几个、以及<strong>怎么进入它的代码</strong>”。最后这一项是一个入口指针：指向 quick 编译后的机器码，或者指向解释器桥。</p>
<p>这就解释了为什么 Java Hook 能做得那么“轻”：不需要改字节码，只要把入口指针换掉，调用就会走进你的实现。换之前保存原指针，在自己的实现里调用原方法，就得到了“前后各插一段”的效果。</p>
<div class="code">
<div class="code-title">ArtMethod 里与 Hook 相关的字段（示意，字段布局随版本变化）</div>
<pre><code>struct ArtMethod {
    GcRoot&lt;mirror::Class&gt; declaring_class_;
    uint32_t access_flags_;
    uint32_t dex_method_index_;
    uint16_t method_index_;
    void* entry_point_from_quick_compiled_code_;  // 关键：入口
    // ...
};</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>作用</th><th>为什么 Hook 关心它</th></tr></thead><tbody>
<tr><td>declaring_class_</td><td>方法所属的类</td><td>按类 + 方法名定位目标</td></tr>
<tr><td>dex_method_index_</td><td>在 dex 中的索引</td><td>版本间校验、反查方法信息</td></tr>
<tr><td>access_flags_</td><td>public/static/native 等</td><td>判断能否被替换、是否需要特殊处理</td></tr>
<tr><td>entry_point...</td><td>代码入口</td><td><strong>Hook 真正替换的就是它</strong></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>不同 Android 版本的 <code>ArtMethod</code> 布局会变（尤其 Android 14/16 对 JVMTI 与去优化的调整）。写通用 Hook 时，<strong>不要硬编码字段偏移</strong>，要么按版本查表，要么用运行时探测把偏移量算出来。</div></aside>
""",
        "a_art",
    ),
    "ch/k03-vector.html": (
        "深入：从 svc 到 el1_sync —— 异常向量表怎么分诊",
        """
<p>ARM64 的异常处理入口由 <code>VBAR_EL1</code> 寄存器指向一张<strong>异常向量表</strong>。表里按“异常来源（当前 EL / 更低 EL）× 异常类型（同步 / IRQ / FIQ / SError）”分成 16 个槽位，每个槽位 128 字节。用户态执行 <code>svc</code> 属于“来自更低 EL 的同步异常”，CPU 会自动跳到对应槽位。</p>
<p>槽位里通常只放一条跳转，跳到真正的处理函数。处理函数先<strong>保存现场</strong>（通用寄存器、返回地址），再按异常类型分诊：系统调用走 syscall 分发表，缺页走缺页处理，断点走调试处理。处理完用 <code>eret</code> 恢复现场，回到用户态的下一条指令。</p>
<div class="code">
<div class="code-title">异常向量表的布局（示意）</div>
<pre><code>VBAR_EL1 + 0x000  Current EL with SP0:  Sync / IRQ / FIQ / SError
VBAR_EL1 + 0x200  Current EL with SPx:  Sync / IRQ / FIQ / SError
VBAR_EL1 + 0x400  Lower EL using AArch64: Sync / IRQ / FIQ / SError
VBAR_EL1 + 0x600  Lower EL using AArch32: Sync / IRQ / FIQ / SError
// svc 来自 EL0（AArch64）-> 落在 0x400 的 Sync 槽位</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>步骤</th><th>谁在做</th><th>关键动作</th></tr></thead><tbody>
<tr><td>1. 陷入</td><td>CPU 硬件</td><td>切 EL、保存 PSTATE、查向量表</td></tr>
<tr><td>2. 保存现场</td><td>汇编入口</td><td>寄存器入栈，记录返回地址</td></tr>
<tr><td>3. 分诊</td><td>el1_sync</td><td>读 ESR_EL1 判断异常类型</td></tr>
<tr><td>4. 处理</td><td>C 处理函数</td><td>系统调用 / 缺页 / 调试</td></tr>
<tr><td>5. 返回</td><td>eret</td><td>恢复现场，回到 EL0</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>调试内核崩溃时，看到 <code>el1_sync</code> 只是起点——真正的原因藏在 <code>ESR_EL1</code> 与 <code>FAR_EL1</code> 里：前者说明异常类型，后者给出出错地址。学会读这两个寄存器，比死记调用栈更快定位问题。</div></aside>
""",
        "a_arm64exc",
    ),
    "ch/k06-image.html": (
        "深入：BTF —— 内核按名字描述自己的类型",
        """
<p>没有 BTF 时，内核模块想知道某个结构体成员的偏移，只能靠“编译时写死”或者“按已知版本查表”。版本一变，偏移就变，代码就废。BTF 解决的是这个问题：它在内核镜像里附带了一份<strong>类型描述数据</strong>，记录每个结构体、每个成员的名称与偏移。</p>
<p>有了 BTF，eBPF 程序和 KPM 就能在运行时按名字查类型、取偏移，而不必把布局写死在代码里。这也是为什么现代 Android 内核普遍开启 <code>CONFIG_DEBUG_INFO_BTF</code>——它不只是调试信息，更是一种<strong>运行时反射能力</strong>。</p>
<div class="code">
<div class="code-title">用 bpftool 查看 BTF 中的类型（示意）</div>
<pre><code>bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -50
bpftool btf dump file /sys/kernel/btf/vmlinux format raw | grep -A3 'task_struct'</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>没有 BTF</th><th>有 BTF</th></tr></thead><tbody>
<tr><td>偏移写死，换内核就失效</td><td>运行时按名字查询，跨版本可用</td></tr>
<tr><td>需要额外的头文件或符号表</td><td>类型信息随内核镜像自带</td></tr>
<tr><td>难以校验访问是否越界</td><td>eBPF verifier 可据类型做检查</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>BTF 描述的是<strong>编译时的类型布局</strong>。如果内核开了随机化插件（如结构体布局随机化），BTF 里的偏移必须与运行时一致——排查“按 BTF 取的偏移读出来是垃圾”时，先确认这一点。</div></aside>
""",
        "a_btf",
    ),
    "ch/k07-kallsyms.html": (
        "深入：KASLR 的随机化与重定位修正",
        """
<p>KASLR（Kernel Address Space Layout Randomization）让内核每次启动都落在一个<strong>不同的虚拟基址</strong>上。bootloader 加载内核镜像时，会在一个范围内随机选一个偏移；内核早期启动代码再按这个偏移，把镜像里所有“绝对地址”逐个修正——这一步叫<strong>重定位</strong>。</p>
<p>结果是：同一个符号（比如 <code>commit_creds</code>）在两次启动后的地址完全不同。写死的地址全部失效，想调用内核函数，就必须先知道<strong>这一次</strong>的基址。</p>
<div class="tbl"><table>
<thead><tr><th>概念</th><th>含义</th><th>获取方式</th></tr></thead><tbody>
<tr><td>链接地址</td><td>编译时假定的地址</td><td>vmlinux 符号表</td></tr>
<tr><td>运行时基址</td><td>本次启动的随机基址</td><td>泄漏指针反推 / 内核接口</td></tr>
<tr><td>slide</td><td>基址相对链接地址的偏移</td><td>两者相减</td></tr>
<tr><td>符号运行地址</td><td>基址 + 符号内偏移</td><td>查 kallsyms 或 BTF</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">反推 KASLR slide（示意）</div>
<pre><code>// 假设泄漏到某个内核函数指针 leaked
slide = leaked - link_time_address_of_that_symbol;
runtime_addr(sym) = link_time_address(sym) + slide;</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>在用户态，<code>/proc/kallsyms</code> 的地址常常被 <code>kptr_restrict</code> 清零；内核模块则可以直接通过 <code>kallsyms_lookup_name</code> 或其替代接口拿到符号。KASLR 防的是“写死地址”，防不住“泄漏一个指针再反推”。</div></aside>
""",
        "a_kaslr",
    ),
    "ch/m01-kpm.html": (
        "深入：一个 .kpm 从文件到生效的完整生命周期",
        """
<p>KPM 不是标准的内核模块：它不进 <code>/proc/modules</code>，也不走 <code>insmod</code> 的加载路径。它由用户态 loader 读进内存，再通过内核预留的通道交给内核侧完成装载。整个过程可以拆成五步。</p>
<ol>
<li><strong>读文件</strong>：loader 从模块目录读取 <code>.kpm</code>，先做基本校验（魔数、版本）。</li>
<li><strong>分配内存</strong>：在内核地址空间分配一块内存，把模块各段拷进去。</li>
<li><strong>符号重定位</strong>：模块里引用的内核函数（如 <code>prepare_creds</code>）在文件里只是占位符，此时要逐个填上真实地址。</li>
<li><strong>调 init</strong>：执行模块的初始化函数，注册 hook、supercall 处理器等。</li>
<li><strong>进入工作态</strong>：此后模块常驻内核内存，等待被调用；卸载时执行 exit 并释放内存。</li>
</ol>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>失败表现</th><th>常见原因</th></tr></thead><tbody>
<tr><td>校验</td><td>loader 直接报错</td><td>版本不匹配、文件损坏</td></tr>
<tr><td>重定位</td><td>模块加载失败或崩溃</td><td>符号名对不上、内核版本差异</td></tr>
<tr><td>init</td><td>系统不稳定或重启</td><td>hook 点选错、现场保存不全</td></tr>
<tr><td>运行期</td><td>随机崩溃</td><td>并发访问未加锁、内存越界</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>KPM 的调试比用户态难得多：内核里没有 <code>printf</code> 给你随便打，崩溃往往只留下一个地址。实践顺序是<strong>先保证加载与卸载干净，再逐步加 hook</strong>，每一步都确认系统能稳定跑一段时间。</div></aside>
""",
        "a_kpm",
    ),
    "ch/m05-inherit.html": (
        "深入：硬件断点 Hook —— 一个字节都不改",
        """
<p>Inline Hook 要改指令，就绕不开“代码段只读”和“完整性校验”两件事。硬件断点走的是另一条路：<strong>不改目标代码</strong>，而是让 CPU 在取指到某个地址时主动触发异常，再由内核的异常处理器把控制权转交给我们的回调。</p>
<p>ARM64 上通过调试寄存器实现：<code>DBGBVR</code> 填目标地址，<code>DBGBCR</code> 设置使能、触发条件与特权级。命中后触发断点异常，处理器根据地址找到对应槽位，调用注册的回调，处理完再恢复执行原指令。</p>
<div class="tbl"><table>
<thead><tr><th>对比项</th><th>Inline Hook</th><th>硬件断点 Hook</th></tr></thead><tbody>
<tr><td>是否修改代码</td><td>是，改写入口指令</td><td>否，代码保持原样</td></tr>
<tr><td>可 Hook 数量</td><td>几乎不限</td><td>受调试寄存器数量限制（通常 4~8 个）</td></tr>
<tr><td>性能开销</td><td>每次调用多一次跳转</td><td>仅命中地址时触发异常，开销更高</td></tr>
<tr><td>抗完整性校验</td><td>较弱，代码段有改动</td><td>较强，代码段无改动</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>硬件断点适合<strong>少量、关键</strong>的 hook 点：比如只盯住一个校验函数的入口。数量一多就会撞上寄存器上限，而且每次命中都要走一次异常，高频函数上会明显拖慢性能。</div></aside>
""",
        "a_hwbp",
    ),
    "ch/l04-sharedmemory.html": (
        "深入：ClassLoader 如何把一个类从 APK 里变出来",
        """
<p>模块代码要能跑，前提是它的类能被加载。Android 里的 <code>PathClassLoader</code> 指向一个 APK 或 DEX 路径，加载类时按“找文件 → 解析 dex → 定位类定义 → 校验链接 → 返回 Class”的顺序走。</p>
<p>LSPosed 给模块准备 ClassLoader 时，核心就是把这个路径指对、把父加载器接好。父加载器决定了“能看到哪些系统类”，路径决定了“能看到哪些模块自己的类”。两者任何一个不对，模块都会在 <code>ClassNotFoundException</code> 上翻车。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>做什么</th><th>出错时的表现</th></tr></thead><tbody>
<tr><td>打开 DexFile</td><td>解析 dex 头与索引表</td><td>文件损坏、格式不支持</td></tr>
<tr><td>查 class_def</td><td>按类名定位定义</td><td>ClassNotFoundException</td></tr>
<tr><td>校验与链接</td><td>验证字节码、准备 ArtMethod</td><td>VerifyError</td></tr>
<tr><td>初始化</td><td>执行 static 块</td><td>ExceptionInInitializerError</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>排查“模块类加载失败”，先确认三件事：<strong>ClassLoader 的路径对不对</strong>、<strong>父加载器是不是系统 ClassLoader</strong>、<strong>目标类是否真的在这个 dex 里</strong>。很多问题出在“以为加载了，其实加载的是另一个 dex”。</div></aside>
""",
        "a_classloader",
    ),
    "ch/15-scrcpy.html": (
        "深入：scrcpy 的低延迟画面是怎么来的",
        """
<p>scrcpy 不是“定时截图再传回电脑”。它在设备端启动一个 server，直接拿到屏幕的 Surface，用 <code>MediaCodec</code> 做<strong>硬件编码</strong>，把画面变成 H.264/H.265 码流，再经 adb 通道持续推给主机。主机解码后渲染到窗口。</p>
<p>这条链路之所以延迟低，是因为每一环都避免了“轮询”和“重新编码”：设备端编码器持续出帧，主机端解码器持续消费，中间只经过一条 adb 隧道。</p>
<div class="tbl"><table>
<thead><tr><th>环节</th><th>做什么</th><th>为什么这样设计</th></tr></thead><tbody>
<tr><td>adb 连接</td><td>推送并启动 server</td><td>复用已有调试通道，无需额外端口</td></tr>
<tr><td>画面来源</td><td>镜像真实屏幕或创建虚拟显示</td><td>虚拟显示可用于无头设备</td></tr>
<tr><td>编码</td><td>MediaCodec 硬编</td><td>硬件编码快、耗电低</td></tr>
<tr><td>传输</td><td>经 adb 通道发码流</td><td>带宽足够，延迟稳定</td></tr>
<tr><td>解码显示</td><td>主机端解码渲染</td><td>可同时回传键鼠事件</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>做自动化时，scrcpy 提供的是“看得见”，控制仍要靠 <code>adb shell input</code> 或 uiautomator。把两者结合，才能既拿到稳定画面，又做精确点击。</div></aside>
""",
        "a_scrcpy",
    ),
}


def anim_block(key, prefix="../"):
    meta = ANIM_INDEX[key]
    labels = meta["labels"]
    n = len(labels)
    steps = "\n".join(
        '    <button type="button" data-i="%d">%d. %s</button>' % (i, i + 1, html.escape(l))
        for i, l in enumerate(labels)
    )
    data_json = json.dumps(labels, ensure_ascii=False)
    return f'''<figure class="anim" data-delay="{meta.get("delay", 820)}" data-n="{n}" data-key="{key}">
  <div class="anim-head">
    <span class="anim-badge">动图演示</span>
    <span class="anim-title">{html.escape(meta["title"])}</span>
  </div>
  <p class="anim-sub">{html.escape(meta["sub"])}</p>
  <div class="anim-stage">
    <img class="anim-frame" src="{prefix}assets/anim/{key}/f00.png" alt="{html.escape(meta["title"])} 第 1 帧" width="1000">
    <button class="anim-big" type="button" aria-label="播放">▶</button>
  </div>
  <div class="anim-bar">
    <button class="anim-play" type="button">▶ 播放</button>
    <button class="anim-prev" type="button" title="上一帧">‹</button>
    <div class="anim-track"><div class="anim-fill"></div></div>
    <button class="anim-next" type="button" title="下一帧">›</button>
    <span class="anim-count">1 / {n}</span>
  </div>
  <div class="anim-caption"><b>第 1 步</b><span>{html.escape(labels[0])}</span></div>
  <div class="anim-steps">
{steps}
  </div>
  <noscript><p>动图需要 JavaScript；也可查看 <a href="{prefix}assets/anim/{key}.gif">GIF 自动播放版</a>。</p></noscript>
</figure>
<script type="application/json" class="anim-data">{data_json}</script>
'''


def apply():
    changed = []
    for rel, (title, body, key) in ADDITIONS.items():
        path = os.path.join(ROOT, rel)
        s = open(path, encoding="utf-8").read()
        if key in s:
            print("skip (already has", key, "):", rel)
            continue
        # 在 </article> 之前插入
        idx = s.rfind("</article>")
        if idx < 0:
            print("no </article>:", rel)
            continue
        block = '\n<h2>%s</h2>\n%s\n%s\n' % (title, body.strip(), anim_block(key))
        s = s[:idx] + block + s[idx:]
        open(path, "w", encoding="utf-8").write(s)
        changed.append(rel)
    print("changed:", len(changed))
    for c in changed:
        print(" -", c)


if __name__ == "__main__":
    apply()
