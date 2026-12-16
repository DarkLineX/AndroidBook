# -*- coding: utf-8 -*-
"""薄章节扩写第三批：AR07 / KR04 / KR08 / KR02。"""
import io, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def apply(fn, old_test, new_test, block):
    p = os.path.join(ROOT, "ch", fn)
    s = io.open(p, encoding="utf-8").read()
    if new_test in s:
        print("skip (already)", fn); return
    if old_test not in s:
        raise SystemExit("missing old_test in " + fn)
    i_test = s.index(old_test)
    i_deep = s.find('<h2 id="deep-1">')
    pos = i_deep if (i_deep != -1 and i_deep < i_test) else i_test
    s = s[:pos] + block.strip() + "\n\n" + s[pos:]
    s = s.replace(old_test, new_test)
    io.open(p, "w", encoding="utf-8").write(s)
    print("updated", fn, len(s))


AR07 = r"""
<h2 id="sec-4">AR07.4 栈帧与局部变量：读函数开头的固定套路</h2>
<p>ARM64 函数的开头和结尾高度模板化。认出 prologue（开场）和 epilogue（收尾），函数的边界、局部变量放在哪、哪些寄存器被动过，一眼就能画出来。</p>
<div class="code">
<div class="code-title">典型的函数首尾</div>
<pre><code>sub  sp, sp, #0x40
stp  x29, x30, [sp, #0x30]   ; 保存帧指针与返回地址
mov  x29, sp                 ; 建立新帧
stp  x19, x20, [sp, #0x10]   ; 保存被调用者保存寄存器
...
ldp  x19, x20, [sp, #0x10]
ldp  x29, x30, [sp, #0x30]
add  sp, sp, #0x40
ret</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>位置 / 指令</th><th>含义</th></tr></thead><tbody>
<tr><td><code>stp x29, x30, [sp, #-N]!</code></td><td>前变址压栈，一条指令既分配栈又存帧指针和返回地址</td></tr>
<tr><td><code>mov x29, sp</code></td><td>帧指针指向栈顶，之后局部变量用 <code>[x29, #-0x..]</code> 访问</td></tr>
<tr><td><code>x19–x28</code> 的 stp/ldp</td><td>被调用者保存寄存器：函数里用到就得先存后取</td></tr>
<tr><td><code>ldr w8, [sp, #0x10]</code></td><td>栈上的局部变量或溢出到栈的参数</td></tr>
<tr><td><code>ret</code></td><td>函数结束（返回地址在 x30）</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>参数超过 8 个时，多出来的会在调用者的栈上，被调用者用 <code>[sp, #...]</code> 往外读。看到函数一上来就读 sp 正偏移，八成是在取第 9 个及以后的参数。</div></aside>

<h2 id="sec-5">AR07.5 分支与条件码：把 if / 三目 / 短路读出来</h2>
<p>ARM64 没有单独的 <code>b.cond</code> 比较指令，而是先 <code>cmp</code>（或 <code>subs</code> / <code>tst</code>）写 NZCV 标志，再用条件码跳转或选择。读分支的第一步是把“比较”和“跳转”配对。</p>
<div class="tbl"><table>
<thead><tr><th>条件码</th><th>含义</th><th>用于</th></tr></thead><tbody>
<tr><td><code>eq</code> / <code>ne</code></td><td>等于 / 不等于</td><td>相等判断、判空</td></tr>
<tr><td><code>lt</code> / <code>ge</code></td><td>有符号小于 / 大于等于</td><td>有符号整数比较</td></tr>
<tr><td><code>gt</code> / <code>le</code></td><td>有符号大于 / 小于等于</td><td>有符号整数比较</td></tr>
<tr><td><code>lo</code> / <code>hs</code></td><td>无符号小于 / 大于等于</td><td>长度、索引、指针比较</td></tr>
<tr><td><code>hi</code> / <code>ls</code></td><td>无符号大于 / 小于等于</td><td>无符号边界检查</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">if / 三目 / 位测试的典型编译结果</div>
<pre><code>; if (a &lt; b) r = 1; else r = 0;   （a、b 为有符号 int）
cmp  w0, w1
cset w0, lt

; return (x &amp; 0x20) ? 1 : 0;
tst  w0, #0x20
cset w0, ne

; 三目：r = cond ? a : b;  不产生分支，用 csel 直接选
cmp  w0, #0
csel w0, w1, w2, ne</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>有符号和无符号用错条件码，会把检查逻辑读反。长度、索引这类比较一定用无符号条件码（<code>lo/hs/hi/ls</code>）；如果漏洞分析里看到长度校验用的是有符号的 <code>lt</code>，那它多半存在负数绕过——这类细节比指令本身更重要。</div></aside>

<h2 id="sec-6">AR07.6 跳转表与 switch：br 之前的那张表</h2>
<p>switch 分支不多时编译器会生成一串比较；分支多了就换成跳转表：先用范围检查把越界值甩到 default，再查表取偏移，最后 <code>br</code> 跳过去。</p>
<div class="code">
<div class="code-title">跳转表分发的典型形状</div>
<pre><code>cmp   w0, #3
b.hi  default
adrp  x1, .Ltable
add   x1, x1, :lo12:.Ltable
ldrsw x2, [x1, x0, lsl #2]    ; 取第 x0 项的 32 位相对偏移
add   x1, x1, x2              ; 基准 + 偏移 = 目标
br    x1</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>跳转表就是一张“分支地址单”：<code>w0</code> 是第几个 case，表里第 <code>w0</code> 项存的是“从表开头到 case 代码的偏移量”。<code>ldrsw</code> 把偏移读出来，加上表自己的起点，就是 case 在哪。<code>br x1</code> 的意思是“跳到 x1 指的地址”，和 <code>bl</code> 不同，它不保存返回地址。</p>
</div></aside>
<aside class="note"><span class="note-tag">要点</span><div>在 IDA / Ghidra 里，跳转表通常被识别成一段 <code>rodata</code> 里的 dword 数组，选中按 <code>D</code>（IDA）就能转成偏移。手工读时注意：表里的偏移是相对表基址的，不是绝对地址。</div></aside>

<h2 id="sec-7">AR07.7 实战：把一段三十行汇编翻成一个 C 函数</h2>
<div class="code">
<div class="code-title">待还原的汇编（count_if）</div>
<pre><code>; int count_if(int *a, int n, int key)
;   { int c = 0; for (int i = 0; i &lt; n; i++) if (a[i] &gt; key) c++; return c; }
count_if:
    mov  w3, wzr                 ; c = 0
    mov  w4, wzr                 ; i = 0
    b    .check
.loop:
    ldr  w5, [x0, w4, uxtw #2]   ; a[i]
    cmp  w5, w2
    cset w5, gt
    add  w3, w3, w5              ; c += (a[i] &gt; key)
    add  w4, w4, #1
.check:
    cmp  w4, w1
    b.lt .loop
    mov  w0, w3
    ret</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>汇编片段</th><th>在 C 里对应</th></tr></thead><tbody>
<tr><td><code>mov w3, wzr</code> / <code>mov w4, wzr</code></td><td>两个局部变量清零（<code>wzr</code> 是恒零寄存器）</td></tr>
<tr><td><code>x0</code>、<code>w1</code>、<code>w2</code> 被读</td><td>三个参数：数组指针、个数、比较值</td></tr>
<tr><td><code>ldr w5, [x0, w4, uxtw #2]</code></td><td><code>a[i]</code>：基址 + 变址 × 4 字节</td></tr>
<tr><td><code>cmp</code> + <code>cset</code> + <code>add</code></td><td>条件累加：<code>if (…) c++</code> 的无分支写法</td></tr>
<tr><td><code>cmp w4, w1; b.lt .loop</code></td><td>循环条件 <code>i &lt; n</code></td></tr>
<tr><td><code>mov w0, w3; ret</code></td><td>返回值放 <code>w0</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>读复杂函数也照这四步念：<b>谁进了参数</b> → <b>有几个局部变量</b> → <b>循环往回跳</b> → <b>返回值从哪来</b>。把每一条指令归到其中一类，剩下的“说不清”的指令才是需要细抠的。</div></aside>
"""

KR04 = r"""
<h2 id="sec-4">KR04.4 跨缓存：为什么越界碰不到目标对象</h2>
<p>“喷了一堆对象，越界读出来的还是乱码”——最常见的原因不是布局错了，而是<b>两个对象根本不在同一个缓存</b>。内核里除了 <code>kmalloc-*</code>，还有按用途或分配标志分出来的多套缓存。</p>
<div class="tbl"><table>
<thead><tr><th>缓存族</th><th>谁来分配</th><th>典型对象</th></tr></thead><tbody>
<tr><td><code>kmalloc-*</code></td><td>普通 <code>kmalloc(size, GFP_KERNEL)</code></td><td>大多数驱动分配</td></tr>
<tr><td><code>kmalloc-cg-*</code></td><td>带 <code>GFP_KERNEL_ACCOUNT</code>，或由 cgroup 内存计费</td><td><code>msg_msg</code>、很多用户可触发的对象</td></tr>
<tr><td><code>kmalloc-rcl-*</code></td><td>带 <code>__GFP_RECLAIMABLE</code></td><td>可回收的缓存数据</td></tr>
<tr><td><code>cred_jar</code></td><td>专用缓存</td><td><code>struct cred</code></td></tr>
<tr><td><code>filp</code></td><td>专用缓存</td><td><code>struct file</code></td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">在设备上看当前缓存情况（需要可读权限）</div>
<pre><code>adb shell "cat /proc/slabinfo | grep -E 'kmalloc|cred_jar|filp' | head -30"
# 输出列：name active_objs num_objs objsize objperslab pagesperslab ...
# 先看 objsize 是不是目标对象的尺寸，再看是 kmalloc 还是 kmalloc-cg</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>喷之前先确认目标走哪条分配路径：<code>msg_msg</code> 是 cg 缓存，普通驱动 <code>kmalloc</code> 是普通缓存，两边永远不挨着。这时要换喷的对象（找同样带 ACCOUNT 标记的用户触发对象），而不是加大喷量。</div></aside>

<h2 id="sec-5">KR04.5 SLUB 的 freelist：为什么“刚释放的就一定能拿到”不总成立</h2>
<p>SLUB 把空闲对象用一条链表串起来，链表的下一节点指针就写在空闲对象自己的内存里。但现代内核给这条链表加了两道保险：<b>指针编码</b>和<b>顺序随机化</b>。</p>
<div class="code">
<div class="code-title">freelist 指针的编码（示意）</div>
<pre><code>// 未加固：空闲对象第一个字就是下一个空闲对象的地址
// 启用 CONFIG_SLAB_FREELIST_HARDENED 后：
encoded = ptr ^ random ^ swab(address);
// 取用时用同样的公式解码，校验不过就报 freelist 损坏
// CONFIG_SLAB_FREELIST_RANDOM 还会把新 slab 的空闲顺序打乱</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>加固项</th><th>改变什么</th><th>对堆利用的影响</th></tr></thead><tbody>
<tr><td><code>SLAB_FREELIST_HARDENED</code></td><td>freelist 指针被编码</td><td>直接改 freelist 指针会触发检测，需要泄露 random</td></tr>
<tr><td><code>SLAB_FREELIST_RANDOM</code></td><td>新 slab 内对象分配顺序随机</td><td>“喷 N 个就挨着”的确定性下降，需要更多喷量</td></tr>
<tr><td><code>INIT_ON_ALLOC</code></td><td>分配时把对象清零</td><td>未初始化泄露的路径变少</td></tr>
<tr><td><code>INIT_ON_FREE</code></td><td>释放时清零</td><td>UAF 读到旧数据变难</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>“释放后下一次分配一定拿到同一块”只在同一 CPU、同一个缓存、freelist 没被别的分配插队时成立。写利用时要预留“没占到”的检测：读一下对象里自己的标记值，不对就重试。</div></aside>

<h2 id="sec-6">KR04.6 堆喷的节奏：绑核、批量与重试</h2>
<p>SLUB 有 per-CPU 的空闲链表：每个 CPU 各自缓存一批空闲对象，分配优先从当前 CPU 的链表取。线程在核间迁移，就会在两个 CPU 的链表之间来回跳，布局变得不可预测。</p>
<div class="code">
<div class="code-title">把线程绑到一个核上</div>
<pre><code>cpu_set_t set;
CPU_ZERO(&amp;set);
CPU_SET(0, &amp;set);
if (sched_setaffinity(0, sizeof(set), &amp;set) != 0)
    perror("sched_setaffinity");
// 之后这个线程的 kmalloc / msg 分配都走 CPU0 的 freelist</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>参数</th><th>在哪查</th><th>怎么用</th></tr></thead><tbody>
<tr><td>对象尺寸 <code>objsize</code></td><td><code>/proc/slabinfo</code></td><td>决定喷什么大小的数据</td></tr>
<tr><td>每 slab 对象数 <code>objperslab</code></td><td><code>/proc/slabinfo</code></td><td>喷满一页至少要喷这么多</td></tr>
<tr><td>每 slab 页数 <code>pagesperslab</code></td><td><code>/proc/slabinfo</code></td><td>估算一次要喷多少个 slab</td></tr>
<tr><td>当前 CPU</td><td><code>sched_getcpu()</code></td><td>确认线程没被调度走</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>多线程喷对象会把对象分到不同 CPU 的 freelist 上，越喷越散。堆布局这一步尽量单线程 + 绑核；确实要并发时，用同步点让其他线程先停住。</div></aside>

<h2 id="sec-7">KR04.7 布局失败的常见现象与修正</h2>
<div class="tbl"><table>
<thead><tr><th>现象</th><th>大概率原因</th><th>修正方向</th></tr></thead><tbody>
<tr><td>喷了很多，泄露出来的还是旧数据 / 乱码</td><td>对象不在同一个缓存（cg 与普通 kmalloc 混了）</td><td>核对分配标志是否带 ACCOUNT</td></tr>
<tr><td>成功率和预期对不上，时好时坏</td><td>per-CPU freelist、freelist 随机化</td><td>绑核、加大喷量、失败就重试整个序列</td></tr>
<tr><td>UAF 对象的内容改完没生效</td><td>对象已被复用或覆盖；写入时机太晚</td><td>用标记值确认对象还“活着”</td></tr>
<tr><td>越界写把系统写崩了</td><td>邻居不是目标对象，是计数器 / 链表指针</td><td>换喷的对象或调整开洞的间隔</td></tr>
<tr><td>恰好落在空闲对象上</td><td>新 slab 里对象还没填满，邻居是空的</td><td>先把 slab 填满再触发</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>堆布局像在电影院里“隔座找人”：你要让同伴坐在你旁边，得先让一大群人把这一排坐满（喷），再叫中间几个人起身（开洞），然后让同伴挑那个空位坐下（占位）。如果你们不在同一个放映厅（不同缓存），或者别人从别的门进来插了队（别的 CPU），布局就全乱了。</p>
</div></aside>
"""

KR08 = r"""
<h2 id="sec-4">KR08.4 KPTI / PAN：内核和用户内存之间的隔离</h2>
<p>内核要能访问用户内存（拷贝数据），但也要防止被“用户内存里的假数据 / 假代码”骗到。ARM64 上靠的是页表项里的权限位和 PAN 位；KPTI 则进一步把内核地址从用户页表里拿掉。</p>
<div class="tbl"><table>
<thead><tr><th>机制</th><th>拦什么</th><th>对利用链的影响</th></tr></thead><tbody>
<tr><td><code>PAN</code>（Privileged Access Never）</td><td>内核态直接读写用户内存</td><td>内核不能直接解引用用户给的指针，必须走 <code>copy_from_user</code> 之类的接口</td></tr>
<tr><td><code>PXN</code> / <code>UXN</code></td><td>在数据页上执行代码</td><td>不能把用户页当跳板执行，ROP 要找内核自己的 gadget</td></tr>
<tr><td><code>KPTI</code></td><td>用户页表里映射内核</td><td>进入内核要切到内核页表；用户态的 gadget 看不到内核地址</td></tr>
<tr><td><code>SMAP/SMEP</code>（x86 对应物）</td><td>内核访问 / 执行用户页</td><td>同一类思路，跨架构名词不同</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">内核里合法的用户拷贝接口（示意）</div>
<pre><code>// 内核不能直接 *user_ptr，要走专门的接口；它们会在临界区里临时打开 PAN
if (copy_from_user(&amp;req, arg, sizeof(req)))
    return -EFAULT;
// 直接解引用 arg 会触发 fault，这正是很多“校验绕过”类漏洞的入口</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>看到漏洞里用“伪造的用户态结构体指针”去骗内核直接解引用，先确认目标内核是否开了 PAN。开了 PAN 的设备上这条路走不通，得找内核自己分配的、内容可控的对象（堆喷）来放伪造结构。</div></aside>

<h2 id="sec-5">KR08.5 CFI 与 SCS：控制流保护怎么限制“跳”</h2>
<p>CFI（Control Flow Integrity）管间接调用和跳转“只能落到合法目标”；SCS（Shadow Call Stack）管返回地址“不能被改写”。两者一起，把改函数指针 / 改返回地址这两条最经典的劫持路径基本堵死。</p>
<div class="code">
<div class="code-title">SCS 的典型指令序列（x18 指向影子栈）</div>
<pre><code>; 函数入口：把返回地址压进影子栈
str  x30, [x18], #8
; 函数出口：从影子栈取回返回地址
ldr  x30, [x18, #-8]!
ret</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>机制</th><th>检查什么</th><th>绕过思路</th></tr></thead><tbody>
<tr><td><code>kCFI / CFI-Clang</code></td><td>间接调用前读函数头的 type id，与调用点期望的类型比对</td><td>找类型签名匹配的合法函数当“跳板”</td></tr>
<tr><td><code>SCS</code></td><td>返回地址存在影子栈，返回前对比</td><td>不覆盖返回地址，改数据或改函数指针</td></tr>
<tr><td><code>FORTIFY / 栈 Canary</code></td><td>栈上缓冲区溢出检测</td><td>改非栈数据，或先泄露 canary</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>Android ARM64 上 <code>x18</code> 被保留给影子调用栈，不能当普通寄存器用。反汇编里看到函数入口的 <code>str x30, [x18], #8</code> 就是这个原因，不是编译器写错了。</div></aside>

<h2 id="sec-6">KR08.6 查设备开了哪些墙：配置与运行时状态</h2>
<p>不同厂商、不同内核版本开的东西差别很大，动手前先查清楚目标设备到底开了哪些开关。</p>
<div class="code">
<div class="code-title">常用查询命令</div>
<pre><code># 内核配置（很多设备没有 /proc/config.gz，可尝试 /boot/config-* 或从源码 defconfig 找）
adb shell "zcat /proc/config.gz | grep -E 'RANDOMIZE_BASE|PTR_AUTH|CFI_CLANG|SHADOW_CALL_STACK|INIT_ON_ALLOC|SLAB_FREELIST|PAGE_TABLE_CHECK'"
# 启动参数
adb shell "cat /proc/cmdline"
# 验证启动状态与 SELinux
adb shell "getprop ro.boot.verifiedbootstate"
adb shell "getenforce"
# 当前进程的 seccomp 状态
adb shell "grep -i seccomp /proc/self/status"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>配置项</th><th>对应机制</th></tr></thead><tbody>
<tr><td><code>CONFIG_RANDOMIZE_BASE</code></td><td>KASLR：内核地址随机化</td></tr>
<tr><td><code>CONFIG_ARM64_PTR_AUTH</code></td><td>PAC：指针认证</td></tr>
<tr><td><code>CONFIG_ARM64_BTI</code></td><td>BTI：间接跳转落点限制</td></tr>
<tr><td><code>CONFIG_CFI_CLANG</code></td><td>内核控制流完整性</td></tr>
<tr><td><code>CONFIG_SHADOW_CALL_STACK</code></td><td>SCS：影子调用栈</td></tr>
<tr><td><code>CONFIG_INIT_ON_ALLOC_DEFAULT_ON</code></td><td>分配时清零</td></tr>
<tr><td><code>CONFIG_SLAB_FREELIST_HARDENED</code></td><td>freelist 指针编码</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>配置项不等于“真的生效”：PAC 要求 CPU 本身支持，某些开关在启动时还可能被 cmdline 覆盖。最终以运行时现象（比如函数入口有没有 paciasp）为准。</div></aside>

<h2 id="sec-7">KR08.7 加固下的路径选择：改控制流还是改数据</h2>
<p>面对一层层加固，先判断它拦的是哪一步，再决定“绕”还是“换路”。多数情况下，最省事的路径不是硬碰控制流保护，而是改数据。</p>
<div class="tbl"><table>
<thead><tr><th>加固组合</th><th>被堵死的路</th><th>更现实的路径</th></tr></thead><tbody>
<tr><td>PAC + BTI</td><td>改返回地址、随意跳函数中间</td><td>改 <code>cred</code> / 改 PTE / 改数据字段</td></tr>
<tr><td>CFI</td><td>伪造函数指针指向任意 gadget</td><td>找签名匹配的合法函数，或用数据写达到目的</td></tr>
<tr><td>SCS</td><td>栈上覆盖返回地址</td><td>堆上的函数指针表（如果没被 CFI 保护）、数据字段</td></tr>
<tr><td>PAN / KPTI</td><td>伪造用户态结构给内核解引用</td><td>内核堆喷（msg_msg、pipe_buffer）</td></tr>
<tr><td>seccomp</td><td>任意 syscall</td><td>换用白名单内调用、检查是不是被 seccomp 拦的</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>一张好用的判断表：如果目标是“拿到某个权限或读到某块数据”，优先问“有没有一条只改数据、不碰控制流的路”。PAC/CFI 时代，改 cred 比 ROP 稳定得多。</div></aside>
"""

KR02 = r"""
<h2 id="sec-4">KR02.4 从内核镜像里把符号挖出来：解压与重建 ELF</h2>
<p>只有一台设备、拿不到厂商给的 vmlinux 时，符号可以从内核镜像本身恢复：镜像里内嵌了 kallsyms 表（名字 + 相对偏移），只是被压成了紧凑格式。</p>
<div class="code">
<div class="code-title">从 Image 到带符号的 vmlinux</div>
<pre><code># 1) 内核镜像通常是压缩过的，先解出原始 Image
extract-vmlinux Image &gt; vmlinux
# 2) 用 vmlinux-to-elf 从内嵌 kallsyms 重建带符号的 ELF
vmlinux-to-elf Image vmlinux.sym
# 3) 验证：能查到常见符号
nm vmlinux.sym | grep -E "do_sys_openat2|commit_creds|init_cred"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>工具</th><th>做什么</th><th>注意</th></tr></thead><tbody>
<tr><td><code>extract-vmlinux</code></td><td>自动识别 gzip / lz4 / zstd 等压缩并解出 Image</td><td>脚本来自内核源码 <code>scripts/</code></td></tr>
<tr><td><code>vmlinux-to-elf</code></td><td>解析内嵌 kallsyms，产出可给 IDA / Ghidra 用的 ELF</td><td>符号名可能被裁剪；地址是静态地址</td></tr>
<tr><td><code>/proc/kallsyms</code></td><td>运行时符号名（地址可能被清零）</td><td>只有名字也能和离线符号表对照</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>镜像解压出来的是 <code>Image</code>（原始内核），不是 ELF，直接扔进 objdump 会提示格式不对。要先经过 <code>extract-vmlinux</code> 或 <code>vmlinux-to-elf</code> 这一步。</div></aside>

<h2 id="sec-5">KR02.5 给 IDA / Ghidra 批量打符号</h2>
<p>拿到符号表之后，手动一个个命名不现实。用脚本把符号批量写进反汇编数据库，之后阅读时函数名、全局变量名都能直接显示。</p>
<div class="code">
<div class="code-title">生成一份 IDA 能跑的批量重命名脚本</div>
<pre><code># 输入：从 vmlinux / System.map 解析出的 (地址, 名字) 列表
# 输出：rename.py，让 IDA 一次性把所有符号标上
with open("rename.py", "w") as f:
    for addr, name in syms:
        f.write(f"idaapi.set_name(0x{addr:x}, {name!r}, idaapi.SN_FORCE)\\n")</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>工具</th><th>做法</th></tr></thead><tbody>
<tr><td>IDA</td><td><code>File → Script file</code> 运行批量命名脚本；或加载带符号的 <code>.sym</code></td></tr>
<tr><td>Ghidra</td><td>导入 <code>vmlinux.sym</code> 的符号（Symbols → Import Symbols），或用脚本 <code>createLabel</code></td></tr>
<tr><td>objdump / nm</td><td>直接 <code>nm -n vmlinux.sym | less</code> 按地址排序查</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>vmlinux 里标注的是<b>静态地址</b>；做设备上的动态调试时，要把本次启动算出来的 KASLR 偏移加上去，否则断点会落在错误的位置。</div></aside>

<h2 id="sec-6">KR02.6 把设备上的地址翻译回符号：最近符号查找</h2>
<p>崩溃日志或泄露里拿到的是一个运行时地址。翻译成“哪个函数 + 偏移多少”，就是内核自己打栈时做的事：减去 slide 得到静态地址，然后在按地址排好序的符号表里找“不大于它的最大符号”。</p>
<div class="code">
<div class="code-title">用 bisect 做最近符号查找</div>
<pre><code>import bisect

static_addr = runtime_addr - kaslr_offset
i = bisect.bisect_right(addrs, static_addr) - 1
sym, base = names[i], addrs[i]
print(f"{sym}+0x{static_addr - base:x}")
# 输出示例：do_sys_openat2+0x48</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>如果算出来的偏移大得离谱（比如 <code>+0x8000</code>），要么 vmlinux 版本不匹配，要么这个地址根本不在代码段，而是数据区里的一个值。</div></aside>

<h2 id="sec-7">KR02.7 偏移算错的典型症状与排查</h2>
<div class="tbl"><table>
<thead><tr><th>症状</th><th>常见原因</th><th>怎么查</th></tr></thead><tbody>
<tr><td>算出来的偏移不是 2MB 的整数倍</td><td>泄露的不是内核代码段地址；或基准符号选错</td><td>换一个已知符号重算，检查地址是否 0xffff 开头</td></tr>
<tr><td>同一个偏移下，A 符号对得上 B 符号却差一截</td><td>vmlinux 与设备内核版本不一致</td><td>比对内核版本串、build id</td></tr>
<tr><td>vmlinux 反汇编结果和预期不符</td><td>拿的是压缩镜像 / 架构不对</td><td>先解压，确认 ELF 的 Machine 字段</td></tr>
<tr><td><code>/proc/kallsyms</code> 里地址全是 0</td><td><code>kptr_restrict</code> 清零了地址</td><td>用泄露指针算偏移，或离线符号配名字</td></tr>
<tr><td>两个“地址”对不上</td><td>一个是静态地址，一个是运行时地址</td><td>在笔记里统一标清 static / runtime</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>把“内核版本字符串、vmlinux 里用的静态基准符号、本次启动算出的 slide”三样东西记在同一页笔记里。换了一台设备或重启之后，slide 必须重算，不要复用。</div></aside>
"""

apply("ar07-read.html", '<h2 id="sec-4">AR07.4 本章自测</h2>', '<h2 id="sec-8">AR07.8 本章自测</h2>', AR07)
apply("kr04-heap.html", '<h2 id="sec-4">KR04.4 本章自测</h2>', '<h2 id="sec-8">KR04.8 本章自测</h2>', KR04)
apply("kr08-hardening.html", '<h2 id="sec-4">KR08.4 本章自测</h2>', '<h2 id="sec-8">KR08.8 本章自测</h2>', KR08)
apply("kr02-symbols.html", '<h2 id="sec-4">KR02.4 本章自测</h2>', '<h2 id="sec-8">KR02.8 本章自测</h2>', KR02)
