# -*- coding: utf-8 -*-
"""薄章节扩写第一批续：AR01 / AR03 / R06。"""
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


AR01 = r"""
<h2 id="sec-4">AR01.4 SP、PC、XZR：不在 31 个里的三个特殊寄存器</h2>
<p>X0–X30 之外，还有三个名字经常出现在反汇编里：栈指针 <code>SP</code>、程序计数器 <code>PC</code>、零寄存器 <code>XZR</code>。它们各有各的脾气，不能当普通寄存器用。</p>
<div class="tbl"><table>
<thead><tr><th>名称</th><th>别名</th><th>作用</th><th>使用限制</th></tr></thead><tbody>
<tr><td><code>SP</code></td><td><code>WSP</code>（低 32 位）</td><td>栈指针，指向当前栈顶</td><td>作基址访问内存时必须 16 字节对齐；不能当 <code>add</code> 的目的寄存器（<code>add sp, sp, #imm</code> 除外）</td></tr>
<tr><td><code>PC</code></td><td>—</td><td>下一条要执行指令的地址</td><td>不能直接读写，只能被分支、异常改变；<code>adr</code>/<code>adrp</code> 读它的相对值</td></tr>
<tr><td><code>XZR</code></td><td><code>WZR</code>（32 位视图）</td><td>恒为 0</td><td>读它永远是 0，写它等于把结果丢弃</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">三个常被用到的写法</div>
<pre><code>; 用 XZR 清零 / 丢弃结果
mov x0, xzr            ; x0 = 0（汇编别名，等价于 orr x0, xzr, #0）
add x0, x1, xzr        ; x0 = x1

; 压栈与建帧：SP 按 16 字节对齐向下生长
stp x29, x30, [sp, #-16]!
mov x29, sp

; 读 PC 相对地址（PIE / so 里取数据常用）
adrp x0, target_page
add  x0, x0, :lo12:target_page</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>ARM64 的调用约定要求进入函数时 <code>SP</code> 是 16 字节对齐的。看到 <code>sub sp, sp, #24</code> 这种不是 16 倍数的调整，通常说明后面还会再调一次，或者这段代码在别的地方保证了对齐。</div></aside>

<h2 id="sec-5">AR01.5 浮点与向量寄存器：V0–V31 的多个视图</h2>
<p>还有 32 个 128 位的向量寄存器 <code>V0–V31</code>。它们在不同指令里会以不同宽度的“视图”出现：标量浮点看 <code>D0</code>/<code>S0</code>，向量运算看 <code>V0.4S</code>、<code>V0.16B</code> 这种写法。</p>
<div class="tbl"><table>
<thead><tr><th>视图</th><th>宽度</th><th>含义</th><th>典型指令</th></tr></thead><tbody>
<tr><td><code>Bn</code> / <code>Hn</code></td><td>8 / 16 位</td><td>单字节、半字标量</td><td>极少单独用</td></tr>
<tr><td><code>Sn</code> / <code>Dn</code></td><td>32 / 64 位</td><td>单精度 / 双精度浮点标量</td><td><code>fadd s0, s1, s2</code> / <code>fadd d0, d0, d1</code></td></tr>
<tr><td><code>Qn</code></td><td>128 位</td><td>整个向量寄存器</td><td><code>ldr q0, [x1]</code> 一次读 16 字节</td></tr>
<tr><td><code>Vn.16B</code> / <code>Vn.8H</code> / <code>Vn.4S</code> / <code>Vn.2D</code></td><td>128 位切分</td><td>NEON 的多通道视图</td><td><code>vadd v0.4s, v1.4s, v2.4s</code></td></tr>
</tbody></table></div>
<p>调用约定上：浮点 / 向量参数用 <code>V0–V7</code>，返回值放 <code>V0</code>；<code>V8–V15</code> 的低 64 位由被调者保存；<code>V16–V31</code> 调用者保存。整数参数与浮点参数互不干扰：<code>double f(double a, int b)</code> 的 <code>a</code> 在 <code>D0</code>，<code>b</code> 在 <code>W1</code>。</p>
<div class="code">
<div class="code-title">浮点与 NEON 的几条典型指令</div>
<pre><code>fadd d0, d0, d1           ; double 加法
fmul s0, s1, s2           ; float 乘法
fcmp d0, d1               ; 浮点比较，也写 NZCV
vadd v0.4s, v1.4s, v2.4s  ; NEON：4 个 32 位通道同时相加
ldr  q0, [x1]             ; 一次读 16 字节进 q0</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div><code>X0</code> 和 <code>D0</code> 是两套完全不同的寄存器。反汇编里看到 <code>fadd d0</code> 别去 <code>X0</code> 里找输入，也别指望 <code>fcmp</code> 的标志位能配 <code>b.lt</code> 直接理解——浮点比较有自己的一套条件码用法。</div></aside>

<h2 id="sec-6">AR01.6 一条指令的读法：常见助记符与后缀</h2>
<p>ARM64 的一行指令长这样：<b>助记符 目的寄存器, 源操作数1, 源操作数2</b>。目的在前（和 x86 相反）；后缀给出宽度、是否更新标志、以及条件。</p>
<div class="tbl"><table>
<thead><tr><th>助记符</th><th>含义</th><th>例子</th></tr></thead><tbody>
<tr><td><code>mov</code> / <code>movz</code> / <code>movk</code></td><td>载入立即数（mov 是汇编别名）</td><td><code>mov w0, #1</code></td></tr>
<tr><td><code>adr</code> / <code>adrp</code></td><td>取 PC 相对地址</td><td><code>adrp x0, page</code></td></tr>
<tr><td><code>ldr</code> / <code>str</code></td><td>读 / 写内存</td><td><code>ldr x0, [sp, #8]</code></td></tr>
<tr><td><code>ldp</code> / <code>stp</code></td><td>一次读 / 写两个寄存器</td><td><code>stp x29, x30, [sp, #-16]!</code></td></tr>
<tr><td><code>bl</code> / <code>blr</code> / <code>ret</code></td><td>调用 / 间接调用 / 返回</td><td><code>bl sub_1234</code>、<code>blr x8</code></td></tr>
<tr><td><code>b</code> / <code>b.cond</code></td><td>无条件 / 条件跳转</td><td><code>b.eq loc</code></td></tr>
<tr><td><code>cbz</code> / <code>cbnz</code></td><td>为 0 / 不为 0 就跳</td><td><code>cbz x0, loc</code></td></tr>
<tr><td><code>svc</code></td><td>系统调用陷入内核</td><td><code>svc #0</code></td></tr>
<tr><td><code>nop</code> / <code>brk</code></td><td>空操作 / 断点自陷</td><td><code>brk #0</code></td></tr>
<tr><td><code>mrs</code> / <code>msr</code></td><td>读写系统寄存器</td><td><code>mrs x0, tpidr_el0</code></td></tr>
</tbody></table></div>
<div class="tbl"><table>
<thead><tr><th>后缀</th><th>含义</th><th>示例</th></tr></thead><tbody>
<tr><td><code>b</code> / <code>h</code> / <code>w</code> / <code>x</code></td><td>操作宽度：8 / 16 / 32 / 64 位（写在助记符尾部时）</td><td><code>ldrb</code>、<code>strh</code></td></tr>
<tr><td><code>s</code></td><td>更新 NZCV 标志位</td><td><code>adds</code>、<code>subs</code>、<code>cmp</code></td></tr>
<tr><td>条件码</td><td><code>eq</code> 相等、<code>ne</code> 不等、<code>lt</code>/<code>gt</code> 有符号、<code>lo</code>/<code>hi</code> 无符号、<code>le</code>/<code>ge</code></td><td><code>b.lt</code>、<code>csel ..., gt</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div><code>bl</code> 的“l”是 link：跳转前把下一条指令地址写进 <code>X30</code>，函数靠 <code>ret</code> 跳回来。<code>b</code> 不写 <code>X30</code>，只能做循环、if、尾调用，不能当函数调用用。</div></aside>

<h2 id="sec-7">AR01.7 从崩溃现场读寄存器：tombstone 怎么读</h2>
<p>App 崩溃后系统会在 <code>/data/tombstones/</code> 下留一份 tombstone，logcat 里也会打出来。它最有价值的部分就是那一屏寄存器快照：<code>x0–x30</code>、<code>pc</code>、<code>sp</code>、<code>lr</code>，以及 fault addr。</p>
<div class="code">
<div class="code-title">tombstone 片段（示意）</div>
<pre><code>signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x0
    x0  0000000000000001  x1  0000007f8a3b1c40  x2  0000000000000000
    ...
    pc  0000007f9a1c2b34  sp  0000007f8a3b1d00
    x29 0000007f8a3b1cf0  lr  0000007f9a1c2b10</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>怎么读</th></tr></thead><tbody>
<tr><td>fault addr</td><td>触发异常的访问地址；<code>0x0</code> 多半是空指针或空指针加了个小偏移</td></tr>
<tr><td>pc</td><td>出错指令的地址。拿它去 <code>llvm-objdump</code> 反汇编附近几条指令</td></tr>
<tr><td>lr</td><td>调用者的下一条指令，回溯调用栈的第一层</td></tr>
<tr><td>sp</td><td>当前栈顶；栈上一层的返回地址在 <code>[x29+8]</code></td></tr>
<tr><td>x29</td><td>帧指针，顺着 <code>[x29]</code> 链能走回 main</td></tr>
<tr><td>x0–x7</td><td>出错函数的参数；常能直接看出是谁传了个非法指针</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">用 pc 找到出错指令</div>
<pre><code># 从 maps 里找 pc 落在哪个模块，算模块内偏移
llvm-objdump -d --start-address=0x1c2b00 --stop-address=0x1c2b60 libfoo.so
# 或者用符号化工具直接定位行号
llvm-symbolizer --obj=libfoo.so 0x1c2b34</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>如果 <code>pc</code> 落在一块匿名映射（<code>/proc/&lt;pid&gt;/maps</code> 里没有文件名的那几行）里，那不是你分析的 so 的代码，而是 JIT 或壳动态生成的代码。这时要靠 Stalker 或模拟器 trace 才能还原指令。</div></aside>
"""

AR03 = r"""
<h2 id="sec-4">AR03.4 除法没有“一步到位”：乘、除与取模的汇编形状</h2>
<p>ARM64 有 <code>sdiv</code>/<code>udiv</code>，但<b>没有取模指令</b>；编译器也不会傻傻地每次都发一条除法——除以常量时，最常见的是“乘以一个模倒数再右移”。</p>
<div class="code">
<div class="code-title">除法与取模的典型编译结果</div>
<pre><code>; 无符号 x0 = x1 / 8      → 右移即可
lsr  x0, x1, #3

; 有符号 x0 = x1 / 8（向零取整）：负数要加偏置
cmp  x1, #0
add  x2, x1, #7
csel x2, x2, x1, lt      ; 若 x1 &lt; 0，先加 7
asr  x0, x2, #3

; x0 = x1 % 10（已知 x2 = x1 / 10）
mov  w3, #10
msub w0, w2, w3, w1      ; w0 = w1 - w2 * w3

; 除以常数的“模倒数”形状：先乘再取高位、右移
mov   x2, #M             ; M 是编译器算出来的定值
umulh x0, x1, x2         ; 取 128 位乘积的高 64 位
lsr   x0, x0, #s         ; 再右移 s 位</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>源码</th><th>编译器常见手法</th></tr></thead><tbody>
<tr><td><code>x / 2^n</code></td><td>无符号用 <code>lsr</code>；有符号用 <code>asr</code>，负数加偏置</td></tr>
<tr><td><code>x % 2^n</code></td><td><code>and x, x, #(2^n − 1)</code></td></tr>
<tr><td><code>x / 常数</code></td><td>乘“模倒数”再右移：<code>umulh</code> / <code>smulh</code> + <code>lsr</code></td></tr>
<tr><td><code>x % 常数</code></td><td>先算出商 <code>q</code>，再用 <code>msub</code> 回减：<code>x − q×d</code></td></tr>
<tr><td><code>x / 变量</code></td><td><code>udiv</code> / <code>sdiv</code>（较慢，循环里少见）</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>umulh</code>、<code>smulh</code> 后面紧跟一条 <code>lsr</code>，先别以为是什么高级算法——它大概率只是“除以某个常数”。反混淆时在草稿纸上记下 <code>M</code> 和 <code>s</code>，就能还原出除数。</div></aside>

<h2 id="sec-5">AR03.5 位操作惯用法：掩码、位段、字节序</h2>
<p>位操作是加密、哈希、协议解析和混淆代码的重灾区。常用的其实就几板斧：取位段、插位段、清 / 置位、反转字节序。</p>
<div class="code">
<div class="code-title">位操作指令速览</div>
<pre><code>ubfx  x0, x1, #12, #8    ; 取 x1 的第 12–19 位，右对齐放 x0（零扩展）
sbfx  x0, x1, #12, #8    ; 同上，但做符号扩展
bfi   x2, x3, #4, #8     ; 把 x3 的低 8 位插进 x2 的第 4–11 位
and   x0, x1, #0xFF      ; 只留最低字节
orr   x0, x1, #0x1       ; 置第 0 位
bic   x0, x1, #0x1       ; 清第 0 位（bit clear）
rev   x0, x1             ; 64 位内字节序反转
rev16 x0, x1             ; 每 16 位内部反转字节
rev32 x0, x1             ; 每 32 位内部反转
clz   x0, x1             ; 前导零的个数
rbit  x0, x1             ; 整个寄存器的位序反转</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>想做什么</th><th>一条指令</th></tr></thead><tbody>
<tr><td>取某个字段</td><td><code>ubfx</code>（无符号）/ <code>sbfx</code>（有符号）</td></tr>
<tr><td>往字段里写值</td><td><code>bfi</code>（插位段）/ <code>bfxil</code></td></tr>
<tr><td>判奇偶、清低位</td><td><code>and x, x, #1</code>、<code>and x, x, #-2</code></td></tr>
<tr><td>大端数据转小端</td><td><code>rev</code> / <code>rev32</code> / <code>rev16</code></td></tr>
<tr><td>最高位在哪 / 位反转</td><td><code>clz</code> / <code>rbit</code></td></tr>
</tbody></table></div>
<p>字节序：网络字节序是大端，手机（ARM64）是小端。所以协议解析、证书解析的代码里，读到 16/32 位字段后紧跟一条 <code>rev</code> 或 <code>rev16</code>，是在做字节序转换。</p>
<aside class="note"><span class="note-tag">要点</span><div><code>ubfx x0, x1, #12, #8</code> 两个立即数的含义：<b>起点 12</b>、<b>宽度 8</b>。旧代码常用 <code>lsr #12</code> + <code>and #0xff</code> 两条实现同样的效果，新版编译器更爱用一条 <code>ubfx</code>。</div></aside>

<h2 id="sec-6">AR03.6 无分支条件：csel 家族</h2>
<p>现代 CPU 分支预测失败代价很大，所以编译器会把短的 if 翻成<b>条件选择</b>指令：不做跳转，而是“按条件从两个值里挑一个写进目的寄存器”。</p>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>结果</th><th>含义</th></tr></thead><tbody>
<tr><td><code>csel Rd, Rn, Rm, cond</code></td><td>cond ? Rn : Rm</td><td>条件选择</td></tr>
<tr><td><code>csinc Rd, Rn, Rm, cond</code></td><td>cond ? Rn : Rm + 1</td><td>选择或加一</td></tr>
<tr><td><code>csinv Rd, Rn, Rm, cond</code></td><td>cond ? Rn : ~Rm</td><td>选择或取反</td></tr>
<tr><td><code>csneg Rd, Rn, Rm, cond</code></td><td>cond ? Rn : −Rm</td><td>选择或取负</td></tr>
<tr><td><code>cset Rd, cond</code></td><td>cond ? 1 : 0</td><td>条件置位（<code>csinc Rd, zr, zr, !cond</code> 的别名）</td></tr>
<tr><td><code>csetm Rd, cond</code></td><td>cond ? −1 : 0</td><td>条件全位置位</td></tr>
<tr><td><code>cinc Rd, Rn, cond</code></td><td>cond ? Rn + 1 : Rn</td><td>条件加一</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">常见 C 写法对应的指令</div>
<pre><code>cmp  x0, x1
csel x2, x3, x4, gt      ; x2 = (x0 &gt; x1) ? x3 : x4     → ternary
cset w2, eq              ; w2 = (x0 == x1) ? 1 : 0       → return a == b;
csetm w2, ne             ; w2 = (x0 != x1) ? -1 : 0
cmp  w0, #0
cinc w0, w0, lt          ; if (w0 &lt; 0) w0++;
cneg w1, w0, lt          ; 求绝对值：负数取反</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>cset</code>/<code>csel</code> 不要以为是什么“高级指令”——它就是源码里的 <code>a &gt; b ? c : d</code>、<code>return x == y;</code>、<code>max</code>、<code>abs</code> 这类短表达式。混淆器也爱用它把分支藏进数据流，读的时候把条件反向拼回去即可。</div></aside>

<h2 id="sec-7">AR03.7 混淆里的算术：几种常见变形</h2>
<p>反混淆的第一课：识别 <code>eor</code>、移位、加减的固定组合，并把它还原成 C 的表达式。</p>
<div class="code">
<div class="code-title">常见变形快对照</div>
<pre><code>; x0 = x1 ^ 0x5A
eor  x0, x1, #0x5A
; x0 = x1 * 5
add  x0, x1, x1, lsl #2
; x0 = x1 * 3
add  x0, x1, x1, lsl #1
; x0 = -x1（取负）
mvn  x0, x1
add  x0, x0, #1
; x0 = x1 的最低字节
and  x0, x1, #0xFF</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>变形</th><th>等价的 C 表达式</th></tr></thead><tbody>
<tr><td><code>add x0, x1, x1, lsl #k</code></td><td><code>x1 * (1 + 2^k)</code></td></tr>
<tr><td><code>sub x0, x1, x1, lsl #k</code></td><td><code>x1 * (1 − 2^k)</code></td></tr>
<tr><td><code>eor x0, x1, x2</code> 做两次</td><td><code>a ^ b ^ b == a</code>，密文解回明文</td></tr>
<tr><td><code>mvn</code> + <code>add #1</code></td><td><code>-x</code>（<code>neg x0, x1</code> 的展开）</td></tr>
<tr><td>先 <code>add</code> 一个常量再 <code>sub</code> 同一个常量</td><td>无效指令（bogus op），直接跳过</td></tr>
</tbody></table></div>
<p>遇到层层异或和移位，别急着逐条模拟。把每一步的表达式在草稿纸上写出来——例如先写 <code>t1 = x ^ a</code>，再写 <code>t2 = t1 - b</code>，写到最后往往自动消掉。能把表达式合并时就合并，合并不掉的再上工具。</p>
<aside class="note"><span class="note-tag">踩坑</span><div>混淆器常插“加减同一个随机数”“异或两次同一个数”这类垃圾指令。它们对结果没有影响，但在汇编里占了大量篇幅——识别出来直接划掉，别浪费时间逐条算。</div></aside>
"""

R06 = r"""
<h2 id="sec-4">R06.4 看分区表：先确认“这台机器上都有什么”</h2>
<p>动手前先摸清设备当前的分区布局。最快的办法是三条 shell 命令加两条 fastboot 命令：</p>
<div class="code">
<div class="code-title">查看分区与槽位</div>
<pre><code>adb shell lsblk
adb shell cat /proc/partitions
adb shell ls -l /dev/block/by-name/
fastboot getvar current-slot
fastboot getvar all 2&gt;&amp;1 | grep -i "partition-size"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>命令 / 位置</th><th>看什么</th></tr></thead><tbody>
<tr><td><code>lsblk</code></td><td>块设备列表：设备名、大小、挂载点，能一眼看出是不是 super 结构</td></tr>
<tr><td><code>/proc/partitions</code></td><td>内核视角的分区表：主次设备号、块数、名字</td></tr>
<tr><td><code>/dev/block/by-name/</code></td><td>按名字的符号链接，例如 <code>system_a -&gt; ../../sda12</code>；fastboot 认的名字就来自这里</td></tr>
<tr><td><code>fastboot getvar current-slot</code></td><td>当前从 a 还是 b 槽启动</td></tr>
<tr><td><code>fastboot getvar all</code></td><td>所有变量，包括每个分区的 <code>partition-size</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div><code>/dev/block/by-name/</code> 下的名字是<b>符号链接</b>，真正的块设备名（<code>sdaN</code> / <code>dm-N</code>）在后面。<code>ls -l</code> 看箭头指向哪里，就知道这个分区是物理分区还是 device-mapper 逻辑分区。</div></aside>

<h2 id="sec-5">R06.5 super 的解剖：lpdump 里的元数据讲什么</h2>
<p>动态分区的核心是一张<b>元数据表</b>，记录了每个逻辑分区的名字、大小、偏移、所属组和属性。<code>lpdump</code> 能把这张表打印出来：</p>
<div class="code">
<div class="code-title">lpdump 输出（示意）</div>
<pre><code>Metadata version: 10.2
Metadata size: 65536 bytes
Metadata slot count: 2
Partition table:
  Name: system_a
  Group: main
  Attributes: readonly
  Size: 2147483648
  ...
  Name: vendor_a
  Group: main
  Attributes: readonly
  Size: 1073741824</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>含义</th></tr></thead><tbody>
<tr><td><code>Metadata slot count: 2</code></td><td>元数据存了两份（主备），一份写坏还能从另一份回滚</td></tr>
<tr><td><code>Name</code></td><td>逻辑分区名（常带 <code>_a</code> / <code>_b</code> 后缀）</td></tr>
<tr><td><code>Group</code></td><td>分组名，用来整体限制/统计空间</td></tr>
<tr><td><code>Attributes: readonly</code></td><td>只读分区，运行时不允许直接写</td></tr>
<tr><td><code>Size</code></td><td>分区大小（字节）</td></tr>
</tbody></table></div>
<p>开机时 <code>init</code> 读这张表，用 device-mapper 的 <code>dm-linear</code> 把 super 里的一段连续区间映射成 <code>/dev/block/dm-N</code>，再挂到 <code>/system</code>、<code>/vendor</code>。所以逻辑分区本身不是一个独立的“盘”，而是 super 里的一段。</p>

<h2 id="sec-6">R06.6 改分区大小：重新打包 super，或 fastboot 原地调整</h2>
<p>想给 <code>system</code> 扩容、或者把 <code>product</code> 调小，有两条路：用 fastboot 直接改元数据，或者用 <code>lpmake</code> 重新生成一个 <code>super.img</code> 整包刷入。</p>
<div class="code">
<div class="code-title">fastboot 原地调整逻辑分区（示意）</div>
<pre><code>fastboot getvar current-slot
fastboot delete-logical-partition system_a
fastboot create-logical-partition system_a 3000000000
fastboot flash system_a system.img
fastboot reboot</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="code">
<div class="code-title">lpmake 重新打包整个 super.img</div>
<pre><code>lpmake --metadata-size 65536 --super-name super \
  --metadata-slots 2 \
  --device super:9126805504 \
  --group main:9126805504 \
  --partition system:readonly:3000000000:main \
  --partition vendor:readonly:1073741824:main \
  --image system=system.img \
  --image vendor=vendor.img \
  --output super.img
fastboot flash super super.img</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>方式</th><th>适合场景</th><th>注意</th></tr></thead><tbody>
<tr><td>fastboot delete / create 逻辑分区</td><td>只想调一个分区大小</td><td>删分区会丢内容，必须随后重新 flash 镜像</td></tr>
<tr><td>lpmake 重打包 super.img</td><td>批量改多个分区、做发行镜像</td><td>所有子分区的大小之和不能超过 super 总大小</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>扩容前先算好剩余空间：<code>create-logical-partition</code> 要求的空间超过 super 剩余空间时，要么直接失败，要么把设备刷到开不了机。改之前先 <code>lpdump</code> 把现有大小抄下来。</div></aside>

<h2 id="sec-7">R06.7 分区与镜像对照：刷什么、用什么命令</h2>
<p>改完什么要刷什么，一张表说清：</p>
<div class="tbl"><table>
<thead><tr><th>分区 / 镜像</th><th>装了什么</th><th>刷写命令</th><th>风险</th></tr></thead><tbody>
<tr><td><code>boot</code> / <code>boot.img</code></td><td>内核 + ramdisk</td><td><code>fastboot flash boot boot.img</code></td><td>刷错直接不开机</td></tr>
<tr><td><code>dtbo</code> / <code>dtbo.img</code></td><td>设备树覆盖</td><td><code>fastboot flash dtbo dtbo.img</code></td><td>与内核不匹配会起不来</td></tr>
<tr><td><code>vbmeta</code> / <code>vbmeta.img</code></td><td>AVB 元数据与签名</td><td><code>fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img</code></td><td>关验证后系统校验状态变黄</td></tr>
<tr><td><code>system</code> / <code>system.img</code></td><td>框架、系统应用、库</td><td><code>fastboot flash system system.img</code></td><td>动态分区里要落到当前槽</td></tr>
<tr><td><code>vendor</code> / <code>vendor.img</code></td><td>厂商闭源库与配置</td><td><code>fastboot flash vendor vendor.img</code></td><td>与 system 版本要匹配</td></tr>
<tr><td><code>super</code> / <code>super.img</code></td><td>整个动态分区容器</td><td><code>fastboot flash super super.img</code></td><td>整包覆盖，所有逻辑分区都会变</td></tr>
<tr><td><code>userdata</code></td><td>用户数据</td><td><code>fastboot erase userdata</code> 或 <code>fastboot -w</code></td><td><b>清空所有数据</b></td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">A/B 设备的注意事项</div>
<pre><code>fastboot getvar current-slot              # 先确认当前槽：a 还是 b
fastboot --slot=all flash boot boot.img   # 两个槽一起刷
fastboot --set-active=a                   # 手动切换活动槽
fastboot reboot bootloader                # 回到 bootloader</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>刷 A/B 设备永远先看一眼 <code>current-slot</code>。不指定槽位时默认刷当前槽；设备刚重启过、悄悄切过槽时，你以为刷的是 a，其实刷进了 b——表现就是“刷完没变化”。</div></aside>
"""

apply("ar01-regs.html", '<h2 id="sec-4">AR01.4 本章自测</h2>', '<h2 id="sec-8">AR01.8 本章自测</h2>', AR01)
apply("ar03-alu.html", '<h2 id="sec-4">AR03.4 本章自测</h2>', '<h2 id="sec-8">AR03.8 本章自测</h2>', AR03)
apply("r06-partitions.html", '<h2 id="sec-4">R06.4 本章自测</h2>', '<h2 id="sec-8">R06.8 本章自测</h2>', R06)
