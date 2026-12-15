import io, os

C = {}

C["ar01-regs.html"] = """
<h2 id="deep-1">深入：把寄存器当成“一张有分工的办公桌”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>ARM64 有 31 个通用寄存器 <code>X0–X30</code>，加上栈指针 <code>SP</code>。它们不是平等的：<code>X0–X7</code> 用来传参数和返回值，<code>X8</code> 常放系统调用号，<code>X9–X15</code> 是调用者自己负责保存的临时寄存器，<code>X19–X28</code> 是被调用者要负责保存的，<code>X29</code> 是帧指针，<code>X30</code> 是返回地址。</p>
<p>记住一句话就够用：<b>参数在 X0–X7，返回值在 X0，返回地址在 X30</b>。反汇编里看到 <code>ret</code>，就是跳回 <code>X30</code>。</p>
</div></aside>
<p>还有一个 <code>XZR</code>（零寄存器）：读它永远是 0，写它等于丢弃。所以 <code>MOV X0, XZR</code> 就是“把 X0 置零”，这是编译器和混淆代码里非常常见的写法。</p>
<div class="tbl"><table>
<thead><tr><th>寄存器</th><th>作用</th><th>看代码时的意义</th></tr></thead><tbody>
<tr><td>X0–X7</td><td>参数/返回值</td><td>函数调用前先看这几个有没有被赋值</td></tr>
<tr><td>X8</td><td>系统调用号</td><td><code>svc #0</code> 前 X8 的值决定调哪个 syscall</td></tr>
<tr><td>X29 / X30</td><td>帧指针 / 返回地址</td><td>栈回溯靠它们串起来</td></tr>
<tr><td>SP</td><td>栈指针</td><td>局部变量都在它附近</td></tr>
<tr><td>XZR</td><td>恒为 0</td><td>“清零”或“丢弃结果”</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>32 位写法 <code>W0</code> 和 64 位 <code>X0</code> 是同一个寄存器的两种视图；写 <code>W0</code> 会<b>自动把高 32 位清零</b>，这是 ARM64 与 x86 很不一样的地方。</div></aside>
"""

C["ar02-loadstore.html"] = """
<h2 id="deep-1">深入：寻址模式就是“地址怎么算出来”的几种固定套路</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>读写内存的指令长这样：<code>LDR X0, [X1, #8]</code>，意思是“从 X1+8 这个地址读 8 字节到 X0”。方括号里的部分叫<b>寻址模式</b>：可以是基址加偏移、基址加变址、或者先加再写回（前变址/后变址）。</p>
<p>反汇编时把 <code>[X1, #8]</code> 读成“<b>X1 指向的结构体里，偏移 8 的那个字段</b>”，立刻就明白这是访问结构体成员。</p>
</div></aside>
<p>常见的几种：<code>[Xn]</code> 直接解引用；<code>[Xn, #imm]</code> 固定偏移；<code>[Xn, Xm]</code> 数组下标；<code>[Xn, Xm, LSL #3]</code> 下标乘 8（指针数组）；<code>[Xn], #8</code> 先读再把指针加 8（后变址，遍历数组常用）。</p>
<div class="code">
<div class="code-title">寻址模式对照</div>
<pre><code>LDR  X0, [X1]            ; X0 = *(X1)
LDR  X0, [X1, #16]       ; X0 = *(X1 + 16)        结构体字段
LDR  X0, [X1, X2, LSL #3]; X0 = *(X1 + X2*8)     指针数组
LDR  X0, [X1], #8        ; X0 = *(X1); X1 += 8    后变址
STR  X0, [SP, #-16]!     ; SP -= 16; *(SP) = X0   前变址（压栈）</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>LDR X0, [X1, #0x18]</code> 这类写法，先去结构体定义里数偏移：第 0 个字段 8 字节、第二个 8 字节……就能对上号。</div></aside>
"""

C["ar03-alu.html"] = """
<h2 id="deep-1">深入：算术指令的两个“隐藏输出”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>做加法时，CPU 除了算出结果，还会顺手记下四件事：结果是不是<b>零</b>、是不是<b>负数</b>、有没有<b>进位</b>、有没有<b>溢出</b>。这四个小旗子叫 <code>N Z C V</code>，后面的条件跳转全靠它们。</p>
<p>所以 <code>CMP X0, X1</code> 其实不是“比较”，而是“做一次减法，只留下旗子、不保存结果”。紧接着的 <code>B.EQ</code> 就是“如果相等就跳”。</p>
</div></aside>
<p>读汇编时把 <code>CMP</code> 和后面的 <code>B.cond</code> 当成一对来看：<code>CMP A, B</code> 后面跟 <code>B.EQ</code> 就是 <code>if (A == B)</code>；<code>B.LT</code> 是 <code>if (A &lt; B)</code>（有符号）；<code>B.LO</code> 是 <code>if (A &lt; B)</code>（无符号）。<code>CBZ/CBNZ</code> 则是“等于零/不等于零就跳”，不需要先 CMP。</p>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>含义</th><th>对应源码</th></tr></thead><tbody>
<tr><td>CMP X0, X1 + B.EQ</td><td>相等跳转</td><td><code>if (a == b)</code></td></tr>
<tr><td>CMP X0, X1 + B.LT</td><td>有符号小于</td><td><code>if (a &lt; b)</code></td></tr>
<tr><td>CBZ X0, label</td><td>X0 为 0 则跳</td><td><code>if (!p)</code> / <code>if (n == 0)</code></td></tr>
<tr><td>TST X0, #1</td><td>测试最低位</td><td><code>if (x &amp; 1)</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>带 <code>S</code> 后缀的指令（<code>ADDS</code>、<code>SUBS</code>）才会更新旗子；<code>ADD</code>、<code>SUB</code> 不会。看到后面跳转条件“莫名其妙”，先检查前面的指令是不是忘了 <code>S</code>。</div></aside>
"""

C["ar04-branch.html"] = """
<h2 id="deep-1">深入：栈帧就是“每次调用都新开一张白纸”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>函数调用时，CPU 会把返回地址放进 <code>X30</code>，但嵌套调用会把它覆盖，所以每个函数开头先把 <code>X29</code>、<code>X30</code> 压到栈上，再把当前栈指针记到 <code>X29</code> 里——这就是<b>栈帧</b>。</p>
<p>函数返回时再弹回来，恢复现场。栈回溯（backtrace）就是顺着 <code>X29</code> 这条链一级一级往上找返回地址。</p>
</div></aside>
<p>标准开场白长这样：</p>
<div class="code">
<div class="code-title">典型函数序言与尾声</div>
<pre><code>stp x29, x30, [sp, #-16]!   ; 压入旧帧指针和返回地址
mov x29, sp                 ; 记录本帧基址
sub sp, sp, #32             ; 给局部变量腾空间
...
ldp x29, x30, [sp], #16     ; 恢复
ret                         ; 跳回 x30</code></pre>
<button class="copy" type="button">复制</button>
</div>
<p>看到 <code>stp x29, x30</code> 就知道“一个新函数开始了”；看到 <code>ldp x29, x30 ... ret</code> 就知道“这个函数结束了”。中间出现的 <code>BL</code> 是函数调用（跳过去并把返回地址放 X30），<code>B</code> 是无条件跳转（不返回，常是尾调用或循环）。</p>
<aside class="note"><span class="note-tag">要点</span><div>有些优化后的函数没有标准序言（叶子函数），这时不要硬按栈帧模板去套，直接看它用了哪些寄存器。</div></aside>
"""

C["ar05-syscall.html"] = """
<h2 id="deep-1">深入：系统调用是“用户态向内核递的一张申请单”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>用户程序不能直接碰硬件和内核数据，只能通过 <code>svc #0</code> 这条指令“敲门”。敲门前要准备好：<b>X8 放调用号</b>（比如 56 是 <code>openat</code>），<b>X0–X5 放参数</b>。内核处理完，把结果放回 <b>X0</b>。</p>
<p>所以反汇编里看到 <code>svc #0</code>，往上看几行找 X8 的赋值，就知道它要干什么。</p>
</div></aside>
<p>在 Android 上，libc 把系统调用包了一层（<code>open()</code> 最终会走 <code>openat</code>），所以静态反汇编看到的是 <code>BL open@plt</code> 而不是 <code>svc</code>。想看到真正的 <code>svc</code>，要么看 libc 内部实现，要么在运行时用 strace / Frida Stalker 去跟。</p>
<div class="tbl"><table>
<thead><tr><th>寄存器</th><th>作用</th></tr></thead><tbody>
<tr><td>X8</td><td>系统调用号</td></tr>
<tr><td>X0–X5</td><td>参数 1–6</td></tr>
<tr><td>X0</td><td>返回值（负数表示错误码）</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>返回值是负值时（例如 <code>-ENOENT</code>），libc 会把它转成 <code>-1</code> 并设置 <code>errno</code>；直接看 syscall 层时看到的是负数，不要误以为“返回值是负数就是成功”。</div></aside>
"""

C["ar06-neon.html"] = """
<h2 id="deep-1">深入：NEON 就是“一次干八份活”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>普通指令一次处理一个数；NEON 把 128 位寄存器切成若干个“车道”（比如 16 个 8 位、8 个 16 位、4 个 32 位），一条指令同时处理所有车道。加密、哈希、图像处理这类“对一大堆数据做同样运算”的代码，几乎都会用 NEON。</p>
<p>看汇编时见到 <code>V0.16B</code>、<code>V1.4S</code> 这种写法，就是 NEON：<code>16B</code> 表示 16 个字节车道，<code>4S</code> 表示 4 个 32 位车道。</p>
</div></aside>
<p>最常见的模式是“加载 → 运算 → 归约”：<code>LD1</code> 把一段数据装进向量寄存器，<code>EOR</code>/<code>ADD</code>/<code>MUL</code> 做并行运算，最后用 <code>ADDV</code> 把所有车道加起来得到一个标量结果。看到这一串，基本可以断定它在做校验和、哈希或者加密轮函数。</p>
<div class="code">
<div class="code-title">向量寄存器写法</div>
<pre><code>V0.16B   ; 16 个 8 位车道
V1.8H    ; 8 个 16 位车道
V2.4S    ; 4 个 32 位车道
V3.2D    ; 2 个 64 位车道
; 例：把 V0 的所有字节异或起来
eor v0.16b, v0.16b, v1.16b</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>NEON 代码里“形状”比指令本身更重要：先看车道宽度和数量，就能猜出它处理的是字节流、16 位样本还是 32 位整数。</div></aside>
"""

C["ar07-read.html"] = """
<h2 id="deep-1">深入：读一个陌生函数，先找“边界”再找“逻辑”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>面对一坨反汇编，别从第一行开始逐条啃。先找三样东西：<b>函数开头</b>（<code>stp x29, x30</code>）、<b>函数结尾</b>（<code>ret</code>）、<b>循环</b>（往回跳的 <code>B</code>）。把这三样标出来，函数的骨架就有了。</p>
<p>然后看它调用了谁（<code>BL</code> 后面的符号），调用序列往往直接暴露意图：调了 <code>malloc</code> 又调 <code>free</code>，是在管内存；调了 <code>memcmp</code>，是在做比较；调了 <code>strlen</code>，是在处理字符串。</p>
</div></aside>
<p>识别循环的技巧：找“向后跳”的分支。循环体通常夹在“条件判断”和“跳回上面”之间；如果循环里还有一个计数器寄存器每次加一，那就是 <code>for</code>。识别 <code>if</code> 的技巧：找“向前跳”的分支，跳过的那段就是条件不成立时执行的内容。</p>
<div class="tbl"><table>
<thead><tr><th>看到的形状</th><th>大概率是</th></tr></thead><tbody>
<tr><td>向后跳的 B.cond</td><td>while / for 循环</td></tr>
<tr><td>向前跳的 B.cond 跳过一小段</td><td>if 分支</td></tr>
<tr><td>一串相邻的 B 跳转（跳转表）</td><td>switch</td></tr>
<tr><td>反复出现的同一段指令序列</td><td>内联展开的循环体</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>先用“骨架 + 调用序列”猜出意图，再逐条核对；反过来从细节往上拼，效率最低。</div></aside>
"""

C["ar08-tools.html"] = """
<h2 id="deep-1">深入：静态看结构，动态看数值</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>静态工具（objdump、readelf、Ghidra）告诉你“代码长什么样”，但遇到加密常量、运行时计算出来的地址、JNI 注册的函数表，静态看会一头雾水。这时候就要<b>跑起来看</b>：在关键函数上下断点，把寄存器值打印出来。</p>
<p>两者配合的典型流程是：静态找到可疑函数 → 动态下断点确认它真的被调用 → 看参数和返回值 → 回到静态去理解它的算法。</p>
</div></aside>
<p>Frida 是最顺手的动态工具：<code>Interceptor.attach</code> 在函数入口打印参数，<code>onLeave</code> 打印返回值；<code>Memory.scan</code> 在内存里找特征字节；<code>Process.findModuleByName</code> 定位 so 基址。ARM64 上参数在 X0–X7，但 Frida 的 <code>args[0]</code> 已经帮你取好了。</p>
<div class="code">
<div class="code-title">Frida 打印参数与返回值</div>
<pre><code>const p = Module.findExportByName("libfoo.so", "check");
Interceptor.attach(p, {
  onEnter(args) { console.log("arg0 =", args[0].toInt32()); },
  onLeave(ret)  { console.log("ret  =", ret.toInt32()); }
});</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>动态调试会改变时序，反调试代码可能因此触发；另外 <code>Module.findExportByName</code> 找不到符号时返回 null，要先判空再 attach。</div></aside>
"""

C["t01.html"] = """
<h2 id="deep-2">深入：工具只是手，思路才是脑</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>工具链（adb、frida、IDA、Ghidra、jadx）每个人都能装，真正拉开差距的是<b>提问的顺序</b>：先问“这个东西在哪个进程、哪个模块里”，再问“它的输入是什么、输出是什么”，最后才问“它的算法细节”。</p>
<p>顺序反了，就会陷在几万行反汇编里出不来。</p>
</div></aside>
<p>建立自己的“最小工具箱”：<code>adb</code>（装包、看日志、拉文件）、<code>frida</code>（动态挂钩）、<code>jadx</code>（看 Java 层）、<code>objdump/readelf</code>（看 ELF 结构）。这四样覆盖了 Android 逆向 80% 的日常，剩下的按需再补。</p>
<aside class="note"><span class="note-tag">要点</span><div>每解决一个问题，把“用了什么命令、看到什么现象、怎么定位的”记一行；下次遇到同类问题，你省下的不是时间，是判断力。</div></aside>
"""

C["t02-hook.html"] = """
<h2 id="deep-2">深入：Hook 的本质是“在别人的函数前后插一句话”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>Hook 就是让程序执行到某个函数时，先拐到你的代码里转一圈，再继续往下走。Java 层靠替换 <code>ArtMethod</code> 的入口，Native 层靠改写指令（inline hook）或者改 GOT 表（PLT hook）。</p>
<p>无论哪种，目的都一样：<b>看到参数、改掉返回值、或者记录调用次数</b>。</p>
</div></aside>
<p>写 Hook 前先想清楚三件事：<b>时机</b>（进程启动前注入，还是启动后 attach）、<b>位置</b>（Java 方法、so 导出函数、还是某个具体偏移）、<b>副作用</b>（改返回值会不会让后续逻辑崩、会不会触发完整性校验）。</p>
<div class="tbl"><table>
<thead><tr><th>层</th><th>手段</th><th>适合场景</th></tr></thead><tbody>
<tr><td>Java</td><td>Frida <code>Java.use</code> / Xposed</td><td>看业务逻辑、改判断</td></tr>
<tr><td>Native 导出</td><td><code>Interceptor.attach</code></td><td>看 so 接口参数</td></tr>
<tr><td>Native 内部</td><td>偏移 + inline hook</td><td>导出符号被藏起来时</td></tr>
<tr><td>系统调用</td><td>seccomp / ptrace / Stalker</td><td>看底层行为</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>Hook 一个被高频调用的函数（比如 <code>strcmp</code>）会拖慢整个应用，甚至触发 ANR；打印日志要有条件，别全量输出。</div></aside>
"""

C["t03.html"] = """
<h2 id="deep-1">深入：从“能跑”到“可复现”，中间差一份实验记录</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>很多人能把脚本跑通一次，但换台机器、隔一天就复现不了——因为当时改了什么、装了什么版本、环境变量是什么，全凭记忆。把实验记录成“<b>输入、命令、输出、结论</b>”四行，下次就能直接重放。</p>
<p>这就是为什么工程上强调“可复现实验”：不是形式主义，而是省下将来排查的时间。</p>
</div></aside>
<p>记录时至少写清四样：设备与系统版本（<code>getprop ro.build.version.release</code>、内核版本）、工具版本（<code>frida --version</code>）、完整命令、以及关键输出（不要只写“成功”）。遇到失败也要记：失败现象和错误码往往比成功更有信息量。</p>
<div class="code">
<div class="code-title">一次实验的最小记录</div>
<pre><code>设备: Pixel 6 / Android 14 / 内核 5.15
工具: frida 16.1.4 / jadx 1.4.7
命令: frida -U -f com.example.app -l hook.js --no-pause
现象: 打印 arg0=0x..., ret=0
结论: check() 返回 1 表示通过</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>脚本里不要写死设备序列号、包名和偏移；用参数或配置文件传入，换一台机器时只改配置。</div></aside>
"""

C["a01.html"] = """
<h2 id="deep-1">深入：排障的第一步是“把问题切成三层”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>遇到“App 打不开”“Hook 不生效”“刷机不开机”，先别猜。把它切成三层：<b>系统层</b>（能不能开机、adb 通不通）、<b>应用层</b>（进程起没起、日志报什么）、<b>代码层</b>（目标函数有没有被调用）。每层用一条命令验证，问题自然被锁在某一层。</p>
<p>大部分人一上来就钻进代码层，结果发现是设备没连上——这就是没分层。</p>
</div></aside>
<p>三层的“最小验证”分别是：系统层 <code>adb devices</code> + <code>adb shell getprop ro.build.version.release</code>；应用层 <code>adb shell pidof &lt;包名&gt;</code> + <code>adb logcat -d | grep -i &lt;包名&gt;</code>；代码层在 Frida 里 <code>Process.enumerateModules()</code> 看模块有没有加载、<code>Interceptor.attach</code> 有没有报错。</p>
<aside class="note"><span class="note-tag">要点</span><div>每层只问一个是非题，把“不确定”变成“确定”；一层确认了再往下走，不要跳层。</div></aside>
"""

C["a02.html"] = """
<h2 id="deep-1">深入：术语记不住，是因为没按“筐”来记</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>术语不用死背，按三只筐分就行：<b>结构</b>（ELF、DEX、ART、Binder 这类“东西长什么样”）、<b>动作</b>（注入、Hook、脱壳、重打包这类“做了什么”）、<b>状态</b>（root、enforcing、debuggable 这类“现在是什么情况”）。</p>
<p>遇到新词先问自己：它属于哪只筐？放进筐里，和已知的词一比，意思就出来了。</p>
</div></aside>
<p>比如“inline hook”是动作（改指令跳转），“GOT 表”是结构（重定位表），“ptrace 被占用”是状态（调试端口被占）。用这个办法，新术语不再是一堆孤立的英文，而是挂在已知结构上的钩子。</p>
<aside class="note"><span class="note-tag">要点</span><div>看到一个陌生术语，先去源码或手册里找它的<b>定义位置</b>，而不是搜博客；一手定义永远比二手解释准。</div></aside>
"""

C["a04.html"] = """
<h2 id="deep-1">深入：自测不是“考自己”，是“找洞”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>每章末尾的自测题，作用不是打分，而是<b>暴露你哪块没懂</b>。答不上来的那道题，对应的那一节就该重读；答得上来的，可以直接跳过。</p>
<p>四档掌握度可以这样理解：<b>听过</b>（知道名词）、<b>能讲</b>（能用自己的话解释）、<b>能改</b>（能改代码让它按你的意思跑）、<b>能造</b>（能从零写一个）。学习目标至少要到“能改”。</p>
</div></aside>
<p>把自测题做成抽卡脚本是个好办法：随机抽一道题，限时 60 秒口述答案，说不出来就标记为“待复习”。每周抽一次，比重读整章高效得多。</p>
<aside class="note"><span class="note-tag">要点</span><div>“能讲”比“看过”重要得多：能用自己的话讲清楚，说明你真的理解了因果，而不是记住了结论。</div></aside>
"""

C["a05.html"] = """
<h2 id="deep-2">深入：五层自检，一层不过就别往上走</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>做任何一次分析，都按五层自检：<b>设备通不通</b> → <b>进程起没起</b> → <b>目标模块在不在</b> → <b>函数调没调用</b> → <b>结果对不对</b>。任何一层不过，就停在那层查，别跳过去。</p>
<p>这五层就像爬楼梯：第一级没踩稳就往上跳，摔下来还要从头再来。</p>
</div></aside>
<p>每层都可以用一条命令验证，而且验证结果要“可观察”：设备通不通看 <code>adb devices</code> 是否有 <code>device</code>；进程起没起看 <code>pidof</code> 是否返回数字；模块在不在看 Frida 枚举结果里有没有目标 so；函数调没调用看日志有没有打印；结果对不对看返回值是否符合预期。</p>
<aside class="note"><span class="note-tag">要点</span><div>四条不许破的规矩：不改原始样本、不跳过验证、不写死环境、每次改动可回退。</div></aside>
"""

base = "ch"
for fn, html in C.items():
    p = os.path.join(base, fn)
    s = io.open(p, encoding="utf-8").read()
    if 'id="deep-1"' in s or 'id="deep-2"' in s:
        print("skip", fn); continue
    i = s.rindex("</article>")
    s = s[:i] + html.strip() + "\n\n" + s[i:]
    io.open(p, "w", encoding="utf-8").write(s)
    print("ok", fn)
