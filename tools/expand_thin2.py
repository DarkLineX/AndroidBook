# -*- coding: utf-8 -*-
"""薄章节扩写第二批：KR03 / KR06 / AR06 / AR08。"""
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


KR03 = r"""
<h2 id="sec-4">KR03.4 地址从哪来：内核指针的常见泄露来源</h2>
<p>有了读写原语，还得知道“往哪个地址写”。KASLR 让内核代码与数据的基址每次开机都平移一段，所以利用链里总有一跳叫<b>泄露</b>：拿到任意一个内核指针，算出偏移，整张符号表就都能对齐了。</p>
<div class="tbl"><table>
<thead><tr><th>来源</th><th>能拿到什么</th><th>前提 / 限制</th></tr></thead><tbody>
<tr><td><code>/proc/kallsyms</code></td><td>符号名 + 地址</td><td><code>kptr_restrict=0</code> 或具备 CAP_SYSLOG；默认常把地址清零</td></tr>
<tr><td><code>dmesg</code> / 内核日志</td><td>驱动打印出的指针、fault 地址</td><td>受 <code>dmesg_restrict</code> 约束</td></tr>
<tr><td>越界读（msg_msg 等）</td><td>相邻对象里的链表指针、函数指针</td><td>先要有读原语，且布局要摆对</td></tr>
<tr><td>驱动 ioctl 回传</td><td>未初始化栈或堆里的残留指针</td><td>要找“没清零就返回”的缺陷</td></tr>
<tr><td><code>/proc/self/stat</code> 等 proc 文件</td><td>老内核上的 wchan 等符号</td><td>新内核多已改为符号名或清零</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">拿到一个候选地址后，先做三步校验</div>
<pre><code># 1) 是不是内核地址？ARM64 内核地址高位为 0xffff 开头
# 2) 对齐是否合理？指针按 4 / 8 字节对齐，低几位不应乱
# 3) 与已知符号的差值是否合理？差出几 GB 就说明不是这个区段
assert (leak &gt;&gt; 48) == 0xffff
assert leak % 8 == 0
slide = leak - static_addr_of_known_symbol
assert slide % 0x100000 == 0        # KASLR 粒度按页/按块，不会是任意字节</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>泄露出来的指针要先“验货”再用：判断它像不像内核地址、对不对齐、算出来的 slide 合不合理。拿一个随机值当 KASLR 偏移，后面整条链都会错。</div></aside>

<h2 id="sec-5">KR03.5 写的边界：哪些页碰不得</h2>
<p>内核内存不是随便写的。代码段和只读数据在页表里就是只读的；有些结构改坏了会立刻崩溃或死锁。写之前先分清目标属于哪一类。</p>
<div class="tbl"><table>
<thead><tr><th>目标区域</th><th>属性</th><th>直接写的后果</th><th>正确做法</th></tr></thead><tbody>
<tr><td><code>.text</code> / <code>.rodata</code></td><td>只读</td><td>缺页异常，严重时 panic</td><td>先改对应 PTE 的写权限，或找可写的等价数据</td></tr>
<tr><td>slab 对象</td><td>可写</td><td>改坏链表、引用计数就崩</td><td>写前备份原值，按结构布局精确改</td></tr>
<tr><td><code>cred</code></td><td>可写</td><td>只改一半，权限判定仍走旧值</td><td><code>real_cred</code> 与 <code>cred</code> 要一致</td></tr>
<tr><td>页表页</td><td>可写，但极敏感</td><td>映射一错，系统马上崩</td><td>先用读原语把原 PTE 整条读出来备份</td></tr>
<tr><td>栈 / per-CPU 数据</td><td>上下文相关</td><td>破坏现场、调度错乱</td><td>明确自己在哪个上下文里再动手</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">“备份—写—读回—恢复”的稳妥套路</div>
<pre><code>old = arb_read(addr)
assert old == expected_old
arb_write(addr, new_val)
assert arb_read(addr) == new_val     # 读回确认确实写进去了
arb_write(addr, old)                 # 还没确认后续步骤前，先恢复原状</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>“让页表变成可写”不是改一个 AP 位就完了：改完 PTE 还要让 TLB 里缓存的旧映射失效，否则 CPU 还在按旧的只读权限访问。内核里对应 flush_tlb_* 那一组操作。</div></aside>

<h2 id="sec-6">KR03.6 改页表：PTE 里的权限位</h2>
<p>想写只读页，通常得改描述它的页表项（PTE）。ARM64 的 stage-1 页表项里，权限由 <code>AP[2:1]</code> 两位控制：<code>AP[2]</code> 置 1 表示只读。把这一位清零，同一张物理页就变成可写了。</p>
<div class="code">
<div class="code-title">ARM64 页表项低位的角色（示意，高位是输出的物理页号）</div>
<pre><code>bit 0       valid        有效位
bit 1       table/block  页表 / 块描述符
bits 4:2    AttrIndx     属性索引（内存类型、共享性）
bits 7:6    AP[2:1]      访问权限：AP[2]=1 为只读，AP[1]=1 允许 EL0 访问
bit 10      AF           已访问标志
bits 47:12  输出地址     页帧号（每级位宽略有不同）</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="code">
<div class="code-title">改权限的套路</div>
<pre><code>pte = arb_read(pte_addr)             # 先读出原值
pte_mod = pte &amp; ~(1 &lt;&lt; 7)            # 清 AP[2]，变可写
arb_write(pte_addr, pte_mod)
# 让旧映射失效：内核里调用 flush_tlb_* / 发 TLBI 指令
# 写完要还原时：把原值写回去，再 flush 一次</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>改页表的前提是<b>先找到页表</b>：从某个内核虚拟地址出发，按各级表索引逐级读下去（多级页表走表）。所以这一步通常排在“有读原语 + 有泄露”之后，是链的中后段。</div></aside>

<h2 id="sec-7">KR03.7 一条链需要哪些原语：按阶段对号入座</h2>
<p>把“读写原语”放进完整的提权链里看，每一跳需要的能力和产出都不一样：</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>需要的能力</th><th>拿到 / 产出</th></tr></thead><tbody>
<tr><td>① 触发缺陷</td><td>触发漏洞的输入</td><td>越界 / UAF / 类型混淆的现场</td></tr>
<tr><td>② 读原语</td><td>越界读或任意读</td><td>内核指针 → KASLR 偏移</td></tr>
<tr><td>③ 布局</td><td>堆喷、占位</td><td>目标对象在可控位置</td></tr>
<tr><td>④ 写原语</td><td>越界写或任意写</td><td>改 cred / 改 PTE / 改函数指针</td></tr>
<tr><td>⑤ 提权落点</td><td>改 cred 或改只读页</td><td>uid=0 或可持续的提权</td></tr>
<tr><td>⑥ 稳定化</td><td>恢复现场、绕过校验</td><td>系统不崩、改动不被覆盖</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把这条链想成开锁：<b>读原语</b>是手电筒，照见锁芯里每一根弹子（泄露地址）；<b>写原语</b>是那把开锁器，能把弹子拨到正确位置（改 cred / 改 PTE）。只有手电筒没有开锁器，你知道锁长什么样却打不开；只有开锁器没有手电筒，黑暗里瞎拨只会把锁弄坏。</p>
</div></aside>
"""

KR06 = r"""
<h2 id="sec-4">KR06.4 msg_msg 的两种玩法：越界读与任意读</h2>
<p>msg_msg 最基础的玩法是改 <code>m_ts</code> 把读的长度撑大，读到相邻对象。更进阶的玩法是动它那条 <b>段链</b>：消息体很长时会被切成多段，每段用 <code>msg_msgseg</code> 串起来，改 <code>next</code> 指针就能把读取方向引到指定的内核地址。</p>
<div class="code">
<div class="code-title">大消息的分段结构</div>
<pre><code>struct msg_msg {
    struct list_head m_list;
    long m_type;
    size_t m_ts;               // 总长度
    struct msg_msgseg *next;   // 指向第一段续链
    void *security;
    /* 第一段消息体紧跟在后：最多 DATALEN_MSG 字节（约一页减头部） */
};
struct msg_msgseg {
    struct msg_msgseg *next;   // 下一段
    /* 数据 */
};</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>玩法</th><th>改哪个字段</th><th>得到什么</th><th>关键点</th></tr></thead><tbody>
<tr><td>越界读</td><td><code>m_ts</code> 改大</td><td>读到相邻对象里的指针</td><td>相邻对象要先喷好</td></tr>
<tr><td>任意读</td><td><code>m_ts</code> + <code>next</code></td><td>从指定内核地址读到数据</td><td>要让 next 指向伪造的 msg_msgseg</td></tr>
<tr><td>非破坏性读</td><td>不动字段</td><td>不消费消息也能拷贝出来</td><td><code>msgrcv</code> 加 <code>MSG_COPY</code> 标志（需内核支持）</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">MSG_COPY：读消息但不把消息取走</div>
<pre><code>// 传 MSG_COPY | IPC_NOWAIT 时按序号拷贝，不删除消息
// 需要 CONFIG_CHECKPOINT_RESTORE；参数里的 msgtyp 变作序号
ssize_t n = msgrcv(qid, buf, sz, 0, MSG_COPY | IPC_NOWAIT);</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>越界读能不能读到“好东西”，取决于消息后面紧挨着谁。先大量喷同尺寸消息把 slab 填满，再制造空洞放目标对象，这一步就是 KR06.6 要讲的堆布局。</div></aside>

<h2 id="sec-5">KR06.5 pipe_buffer：从 CAN_MERGE 到写只读页</h2>
<p>pipe_buffer 的核心字段是 <code>page</code>（指向某一页）、<code>offset</code>/<code>len</code> 和 <code>flags</code>。其中 <code>flags</code> 里的 <code>PIPE_BUF_FLAG_CAN_MERGE</code> 决定了“往管道写的新数据能不能直接合并进已有那一页”。</p>
<div class="code">
<div class="code-title">关键标志位与结构</div>
<pre><code>#define PIPE_BUF_FLAG_CAN_MERGE  0x10

struct pipe_buffer {
    struct page *page;          // 指向的页（可能是文件页页缓存）
    unsigned int offset, len;   // 页内有效区间
    const struct pipe_buf_operations *ops;
    unsigned int flags;         // 就在这里
    unsigned long private;
};</code></pre>
<button class="copy" type="button">复制</button>
</div>
<p>典型利用（Dirty Pipe 思路）分三步：先把只读文件页塞进 pipe（<code>splice</code> 文件 → pipe），这时 <code>pipe_buffer</code> 指向的是文件的页缓存；再把它的 <code>flags</code> 打开 <code>CAN_MERGE</code>；最后往管道写数据，内核会以为这是可以合并的匿名页，把数据写进那一页——只读文件的页缓存就被改了。</p>
<div class="code">
<div class="code-title">利用步骤（示意）</div>
<pre><code>1. fd = open("/readonly/file", O_RDONLY);
2. pipe(p);                       // 造一个管道
3. splice(fd, &amp;off, p[1], NULL, 1, 0);   // 文件页进入 pipe_buffer
4. 漏洞改写 pipe_buffer.flags |= PIPE_BUF_FLAG_CAN_MERGE
5. write(p[1], payload, len);    // 数据被合并进只读文件页
6. 触发该文件执行或读取 → 看到被改后的内容</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>新版内核在某些路径上会主动清掉 <code>flags</code>（初始化时零化或 splice 时重置），所以能不能用要看内核版本与补丁。先确认目标内核是否受影响，再谈利用。</div></aside>

<h2 id="sec-6">KR06.6 堆喷与布局：怎么把两个对象摆到相邻</h2>
<p>堆利用的三件事：<b>喷</b>（大量分配同尺寸对象把 slab 占满）、<b>开洞</b>（释放其中一块造出空位）、<b>占位</b>（让目标对象落在空位里）。对象尺寸必须对上某个 kmalloc-cg-* 或 kmalloc-* 缓存，才可能相邻。</p>
<div class="tbl"><table>
<thead><tr><th>对象</th><th>大小（64 位典型值）</th><th>能控制什么</th><th>用在哪</th></tr></thead><tbody>
<tr><td><code>msg_msg</code></td><td>48 字节头 + 可控消息体；大消息按页分段</td><td>内容、长度、段链</td><td>越界读 / 泄露</td></tr>
<tr><td><code>pipe_buffer</code></td><td>40 字节</td><td>flags、page 指针</td><td>写只读页 / 任意写</td></tr>
<tr><td><code>setxattr</code> 数据</td><td>可变（常配 kmalloc-4k）</td><td>任意内容</td><td>喷数据、伪造结构</td></tr>
<tr><td><code>sk_buff</code> 数据</td><td>可变</td><td>任意内容</td><td>喷数据</td></tr>
<tr><td><code>seq_operations</code></td><td>32 字节（4 个函数指针）</td><td>函数指针表</td><td>控制流劫持</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">喷—洞—占位的节奏（伪代码）</div>
<pre><code>for (i = 0; i &lt; 1024; i++)
    msgsnd(qid, &amp;msg, SIZE, 0);      // ① 喷：把 slab 填满
for (i = 0; i &lt; 64; i += 2)
    msgrcv(qid, &amp;buf, SIZE, 0, IPC_NOWAIT);  // ② 开洞：留出空位
// ③ 占位：让目标对象（比如某驱动的分配）落进洞里
// ④ 通过漏洞改写已经相邻的 msg_msg 的 m_ts</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>喷什么、喷多少都有讲究：<code>msg_msg</code> 走的是带 <code>GFP_KERNEL_ACCOUNT</code> 的 slab（kmalloc-cg-*），如果目标对象用的是普通 kmalloc，两者根本不在同一个缓存里，永远摆不到相邻。先查清目标走哪条分配路径。</div></aside>

<h2 id="sec-7">KR06.7 排错：利用链崩在哪一步</h2>
<div class="tbl"><table>
<thead><tr><th>现象</th><th>可能原因</th><th>对策</th></tr></thead><tbody>
<tr><td>leak 出来全是 0 或乱码</td><td>m_ts 改错；相邻对象不对；读到的是空闲对象</td><td>先确认读到的值“像不像内核指针”（0xffff 开头、对齐）</td></tr>
<tr><td>改 flags 后写只读页没生效</td><td>pipe_buffer 的 offset / len 没覆盖到目标位置；或 flags 被内核清掉</td><td>检查 offset 与写入位置；对照内核版本</td></tr>
<tr><td>改 cred 之后仍然没权限</td><td>SELinux 仍在 enforcing；只改了 <code>cred</code> 没改 <code>real_cred</code></td><td>看 <code>/proc/self/attr/current</code> 与 <code>getenforce</code></td></tr>
<tr><td>算出来的 KASLR 偏移每次都不一样且不合理</td><td>泄露的指针不是内核代码段的地址</td><td>多找几个泄露点交叉验证</td></tr>
<tr><td>系统直接 panic</td><td>写到了页表、锁或引用计数</td><td>写前读出来备份；先验证地址再写</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>利用链调试时，把每一步的“输入 → 输出”都打印出来：泄露值是多少、改完读回来是不是新值、getuid 返回几。出了错能立刻知道是哪一跳断的，比从头再跑一遍强得多。</div></aside>
"""

AR06 = r"""
<h2 id="sec-4">AR06.4 浮点指令与调用约定：V 寄存器在函数调用里怎么搬</h2>
<p>浮点运算用的是标量视图 <code>S</code>（32 位 float）和 <code>D</code>（64 位 double）。调用约定上它们走 <code>V0–V7</code>，和整数参数的 <code>X0–X7</code> 是两套互不干扰的寄存器。</p>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>含义</th><th>例子</th></tr></thead><tbody>
<tr><td><code>fadd</code> / <code>fsub</code> / <code>fmul</code> / <code>fdiv</code></td><td>浮点四则运算</td><td><code>fadd d0, d0, d1</code></td></tr>
<tr><td><code>fcmp</code></td><td>浮点比较，写 NZCV</td><td><code>fcmp s0, s1</code></td></tr>
<tr><td><code>scvtf</code> / <code>ucvtf</code></td><td>整数转浮点（有符号 / 无符号）</td><td><code>scvtf d0, w1</code></td></tr>
<tr><td><code>fcvtzs</code> / <code>fcvtzu</code></td><td>浮点转整数（向零取整）</td><td><code>fcvtzs w0, d0</code></td></tr>
<tr><td><code>fmov</code></td><td>在通用寄存器和浮点寄存器之间搬位模式</td><td><code>fmov x0, d0</code></td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">float add(float a, float b) { return a + b; }</div>
<pre><code>fadd s0, s0, s1      ; 两个 float 参数在 s0、s1，结果放 s0
ret

; 带转换的写法
scvtf d1, w2         ; int → double
fmul  d0, d0, d1
fcvtzs w0, d0        ; double → int（截断）
fmov  x0, d0         ; 把 double 的位模式原样搬到 x0</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>看到一个函数的参数类型判断不出来时，看它用的是 <code>w0/w1</code> 还是 <code>s0/d0</code>：前者是整数，后者是浮点。同一个函数里两套都出现，说明参数列表里两种类型混着。</div></aside>

<h2 id="sec-5">AR06.5 NEON 常用指令：加载、运算、归约、查表</h2>
<p>NEON 的代码基本是四种动作的组合：<b>加载</b>一批数据、<b>逐通道运算</b>、<b>归约</b>成一个标量、必要时<b>查表</b>。</p>
<div class="code">
<div class="code-title">NEON 指令速览</div>
<pre><code>ld1  {v0.16b}, [x0], #16     ; 加载 16 字节，指针前进 16
st1  {v0.16b}, [x1], #16     ; 存回 16 字节
add  v0.16b, v1.16b, v2.16b  ; 16 个字节逐通道相加
eor  v3.16b, v3.16b, v0.16b  ; 16 通道并行异或
umull v4.8h, v0.8b, v1.8b    ; 8 位乘 8 位，结果扩成 16 位
addp v5.16b, v0.16b, v0.16b  ; 相邻通道两两相加
addv b0, v5.16b              ; 把 16 个字节全部加起来得标量
tbl  v0.16b, {v1.16b}, v2.16b ; 查表：v2 的每个字节作索引查 v1
pmull v0.1q, v1.1d, v2.1d     ; 64×64 多项式乘法（GHASH 用）</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>类别</th><th>典型指令</th><th>看代码时的意义</th></tr></thead><tbody>
<tr><td>批量访存</td><td><code>ld1</code> / <code>st1</code> / <code>ldr qN</code></td><td>一次 16 字节，说明在按块处理数据</td></tr>
<tr><td>逐通道运算</td><td><code>add</code> / <code>sub</code> / <code>eor</code> / <code>and</code></td><td>对整块数据做同样的运算</td></tr>
<tr><td>归约</td><td><code>addv</code> / <code>umaxv</code> / <code>uminv</code></td><td>把一批通道合成一个结果（校验和、最大值）</td></tr>
<tr><td>查表</td><td><code>tbl</code> / <code>tbx</code></td><td>16 字节表查值，典型是 S 盒或置换表</td></tr>
<tr><td>多项式乘</td><td><code>pmull</code></td><td>常见于 GHASH（AES-GCM）</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>tbl</code> 就去找那张 16 字节的表（通常在 <code>.rodata</code> 里是个 256 字节的 S 盒，被切成 16 块）。<code>tbl</code> 一带出现，基本可以断定是加密或哈希类的查表运算。</div></aside>

<h2 id="sec-6">AR06.6 AES / SHA 硬件扩展：一眼认出加密</h2>
<p>ARMv8 的加密扩展把 AES 一轮、SHA 一轮、CRC 一条都做成了指令。它们不会出现在普通代码里，看到就是相关算法。</p>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>算法</th><th>说明</th></tr></thead><tbody>
<tr><td><code>aese</code> / <code>aesd</code></td><td>AES 加密 / 解密一轮</td><td><code>aese</code> 做 AddRoundKey + SubBytes + ShiftRows</td></tr>
<tr><td><code>aesmc</code> / <code>aesimc</code></td><td>AES MixColumns / 逆变换</td><td>与 <code>aese</code> 成对出现</td></tr>
<tr><td><code>sha1h</code> / <code>sha1c</code> / <code>sha1p</code> / <code>sha1m</code> / <code>sha1su0</code> / <code>sha1su1</code></td><td>SHA-1</td><td>一串 sha1 开头的指令就是 SHA-1 压缩函数</td></tr>
<tr><td><code>sha256h</code> / <code>sha256h2</code> / <code>sha256su0</code> / <code>sha256su1</code></td><td>SHA-256</td><td>四指令完成一轮</td></tr>
<tr><td><code>crc32cx</code> / <code>crc32cw</code> / <code>crc32ch</code> / <code>crc32cb</code></td><td>CRC32</td><td>按 64/32/16/8 位输入，多项式是 Castagnoli</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">AES 一轮的典型形状</div>
<pre><code>aese  v0.16b, v1.16b     ; 加密一轮（AddRoundKey + ...）
aesmc v0.16b, v0.16b     ; MixColumns
; 最后几轮不要 MixColumns，所以 aesmc 少一次
</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>aese</code>/<code>aesmc</code> 成对出现 = AES；看到一串 <code>sha256h</code>/<code>sha256su</code> = SHA-256；看到 <code>pmull</code> 配合 <code>eor</code> = 多半是 GCM 里的 GHASH。先认算法，再去找密钥和输入。</div></aside>

<h2 id="sec-7">AR06.7 从 NEON 代码里抓一个校验：常量、循环、归约</h2>
<p>“算法识别”的落点，是把看到的模式对回一个具体的功能。下面两种模式最常遇到：批量比较（找分隔符、查 <code>\0</code>）和批量归约（校验和）。</p>
<div class="code">
<div class="code-title">分批找 0：strlen 的 NEON 写法</div>
<pre><code>ld1   {v0.16b}, [x0]
cmeq  v1.16b, v0.16b, #0    ; 每个字节：等于 0 就变 0xFF
umaxv b2, v1.16b             ; 只要有 0，最大值就是 0xFF
umov  w2, v2.b[0]
cbnz  w2, found              ; 找到了 0 → 进逐字节定位</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="code">
<div class="code-title">逐通道异或再归约：一段校验和的形状</div>
<pre><code>eor  v0.16b, v0.16b, v1.16b   ; 16 个字节一起异或进累加器
add  v2.16b, v2.16b, v3.16b    ; 16 路求和
addv b0, v2.16b                ; 最后把 16 个通道归约成一个数</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>看到的组合</th><th>十有八九在做什么</th></tr></thead><tbody>
<tr><td><code>cmeq</code> + <code>umaxv</code>/<code>uminv</code></td><td>批量比较、找特定字节（<code>\0</code>、分隔符）</td></tr>
<tr><td><code>eor</code> 累加 + <code>addv</code> 归约</td><td>校验和、简单哈希</td></tr>
<tr><td><code>tbl</code> + 256 字节表</td><td>S 盒查表、置换</td></tr>
<tr><td><code>pmull</code> + <code>eor</code></td><td>GHASH / 有限域乘法</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>NEON 里注意大小写：汇编器里 <code>v0.16b</code> 小写，反汇编器常显示成 <code>V0.16B</code>；指令名 <code>ld1</code> 在旧式写法里是 <code>vld1</code>。看到 <code>vldr</code>/<code>vstr</code> 却不像 NEON 时，那可能是浮点标量加载。</div></aside>
"""

AR08 = r"""
<h2 id="sec-4">AR08.4 文件偏移 ↔ 虚拟地址：公式与 ELF 段表</h2>
<p>反汇编器给的地址通常是<b>虚拟地址</b>，而你在十六进制编辑器里看到的位置是<b>文件偏移</b>。两者靠 ELF 的 program header 里的 <code>PT_LOAD</code> 段来换算；so 运行时还要再加上模块基址。</p>
<div class="code">
<div class="code-title">readelf -lW 看段表</div>
<pre><code>$ readelf -lW libfoo.so
  Type   Offset   VirtAddr           FileSiz  MemSiz   Flg Align
  LOAD   0x000000 0x0000000000000000 0x012340 0x012340 R E 0x1000
  LOAD   0x013000 0x0000000000013000 0x003210 0x0036a0 RW  0x1000</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="code">
<div class="code-title">换算公式</div>
<pre><code># 文件偏移 → 虚拟地址（在某一段内）
if seg.p_offset &lt;= off &lt; seg.p_offset + seg.p_filesz:
    vaddr = seg.p_vaddr + (off - seg.p_offset)

# 运行时的绝对地址 = 模块基址 + vaddr
runtime_addr = module_base + vaddr

# 反过来：vaddr 减去所在段的 p_vaddr 再加 p_offset</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div><code>p_filesz &lt; p_memsz</code> 的尾巴是 <code>.bss</code> 这类不占文件空间、只占内存的段；在文件里找不到对应的字节。另外别把 <code>p_vaddr</code> 当成文件偏移——很多 so 第一个 LOAD 段两者恰好相等，换个段就不成立了。</div></aside>

<h2 id="sec-5">AR08.5 符号表与 JNI 注册：静态找不到函数名时</h2>
<p>so 被 strip 之后 <code>.symtab</code> 没了，但 <code>.dynsym</code> 里导出的函数名还在。如果连导出表都找不到你要的函数，可能是 JNI 用了 <code>RegisterNatives</code> 动态注册——这只能动态看。</p>
<div class="tbl"><table>
<thead><tr><th>要找什么</th><th>方法 / 命令</th></tr></thead><tbody>
<tr><td>导出的函数名</td><td><code>nm -D --defined-only libfoo.so</code> 或 <code>readelf -sW libfoo.so</code> 看 <code>.dynsym</code></td></tr>
<tr><td>静态 JNI 函数</td><td>按命名约定找：<code>Java_包名_类名_方法名</code>，<code>nm -D | grep Java_</code></td></tr>
<tr><td>动态注册的 JNI</td><td>看 <code>JNI_OnLoad</code> 里的 <code>RegisterNatives</code> 调用；Frida hook <code>RegisterNatives</code> 打印表项</td></tr>
<tr><td>依赖哪些库</td><td><code>readelf -dW libfoo.so | grep NEEDED</code></td></tr>
<tr><td>初始化函数</td><td><code>readelf -dW libfoo.so | grep -E "INIT|FINI"</code>、<code>readelf -x .init_array libfoo.so</code></td></tr>
<tr><td>只读常量 / 字符串</td><td><code>readelf -p .rodata libfoo.so</code> 或 <code>strings -tx libfoo.so</code></td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">Frida：打印 RegisterNatives 注册了哪些方法</div>
<pre><code>const env = Process.environment;
// 找到 art 里的 RegisterNatives 与 JNIEnv 函数表项后 hook
// 简易做法：直接 hook libart 导出的 RegisterNatives 或各 java 方法的入口
Interceptor.attach(Module.findExportByName("libfoo.so", "JNI_OnLoad"), {
  onEnter(args) { console.log("JNI_OnLoad env=", args[0], "vm=", args[1]); }
});</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div><code>strip</code> 只删 <code>.symtab</code>，不删 <code>.dynsym</code>。所以“strip 过的 so 完全没符号”是错觉：至少动态导出表和函数 <code>JNI_OnLoad</code> 还在。真正的无名函数，要靠调用关系、字符串引用和动态 hook 去找。</div></aside>

<h2 id="sec-6">AR08.6 用 objdump / readelf 走一遍完整流程</h2>
<p>拿到一个陌生的 <code>libfoo.so</code>，按固定顺序过一遍，十分钟就能画出它的骨架：看架构和段 → 看导出函数 → 搜特征指令 → 反汇编具体函数 → 看字符串。</p>
<div class="code">
<div class="code-title">一套可以照着敲的命令</div>
<pre><code># 1) 确认架构与文件类型
readelf -hW libfoo.so | grep -E "Class|Machine|Type"
# 2) 看段表：代码段与数据段各在什么虚拟地址
readelf -lW libfoo.so | grep -E "LOAD|Type"
# 3) 看导出函数列表
nm -D --defined-only libfoo.so | head -30
# 4) 搜特征指令（加密 / 系统调用 / 调试）
llvm-objdump -d --no-show-raw-insn libfoo.so | grep -nE "aese|sha256|svc|brk"
# 5) 反汇编某个函数（用虚拟地址）
llvm-objdump -d --start-address=0x12340 --stop-address=0x12400 libfoo.so
# 6) 看只读段里的字符串
readelf -p .rodata libfoo.so | head -30
strings -tx libfoo.so | grep -iE "key|token|sign|debug"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div><code>llvm-objdump -d</code> 输出的地址列是虚拟地址；<code>--no-show-raw-insn</code> 只看指令不看机器码字节。要对照 hex editor 时，用 <code>readelf -lW</code> 的段表把虚拟地址换算回文件偏移。</div></aside>

<h2 id="sec-7">AR08.7 动态验证的四个姿势</h2>
<p>静态得出的结论都要跑一遍才算数。四个最常用的 Frida 姿势，各管一类问题。</p>
<div class="tbl"><table>
<thead><tr><th>姿势</th><th>解决什么问题</th><th>关键代码</th></tr></thead><tbody>
<tr><td><code>Interceptor.attach</code></td><td>这个函数到底被调用了吗？参数和返回值是什么</td><td><code>Interceptor.attach(addr, { onEnter, onLeave })</code></td></tr>
<tr><td><code>Memory.scan</code></td><td>解密后的字符串 / 特征字节在内存哪里</td><td><code>Memory.scan(addr, size, "48 65 6c 6c", {...})</code></td></tr>
<tr><td><code>Stalker.follow</code></td><td>这段代码执行路径是什么、调了谁</td><td><code>Stalker.follow(Thread.id, { events: { call: true } })</code></td></tr>
<tr><td>gdb / lldb</td><td>单步、看寄存器、看内存的净态</td><td><code>b *addr</code>、<code>si</code>、<code>info registers</code></td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">Frida：按模块偏移 hook + 打调用栈</div>
<pre><code>// 按 so 基址 + 偏移定位函数（没有符号时用）
const mod = Process.findModuleByName("libfoo.so");
Interceptor.attach(mod.base.add(0x1234), {
  onEnter(args) {
    console.log("x0 =", args[0], "x1 =", args[1]);
    console.log(Thread.backtrace(this.context, Backtracer.ACCURATE)
      .map(DebugSymbol.fromAddress).join("\n"));
  },
  onLeave(retval) { console.log("ret =", retval); }
});</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>动态验证会改变时序：反调试代码可能因为 attach 而触发，Stalker 还会让执行变慢。尽量只 hook 一个函数、只跟一小段，验证完立刻 detach。</div></aside>
"""

apply("kr03-memory.html", '<h2 id="sec-4">KR03.4 本章自测</h2>', '<h2 id="sec-8">KR03.8 本章自测</h2>', KR03)
apply("kr06-exploit.html", '<h2 id="sec-4">KR06.4 本章自测</h2>', '<h2 id="sec-8">KR06.8 本章自测</h2>', KR06)
apply("ar06-neon.html", '<h2 id="sec-3">AR06.3 本章自测</h2>', '<h2 id="sec-8">AR06.8 本章自测</h2>', AR06)
apply("ar08-tools.html", '<h2 id="sec-4">AR08.4 本章自测</h2>', '<h2 id="sec-8">AR08.8 本章自测</h2>', AR08)
