# -*- coding: utf-8 -*-
"""四节章节扩写第四批：AR04 / AR02 / KR01。"""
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


AR04 = r"""
<h2 id="sec-4">AR04.4 尾调用与叶子函数：没有 bl 的“调用”</h2>
<p>不是所有函数调用都用 <code>bl</code>。编译器会把“调用之后直接返回”的代码优化成一条 <code>b</code>（尾调用），还会把不调用其他函数的“叶子函数”写得极短，甚至连栈帧都不建。认出这两种形态，才不会把函数边界读错。</p>
<div class="code">
<div class="code-title">两种省略帧的形态</div>
<pre><code>; int caller(int x) { return foo(x + 1); }
add  w0, w0, #1
b    foo              ; 尾调用：直接跳，不保存返回地址

; 叶子函数：不调别人，自己也不建栈帧
add  w0, w0, #1
ret</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>看到的形状</th><th>是什么</th><th>怎么判断</th></tr></thead><tbody>
<tr><td>函数末尾的 <code>b foo</code></td><td>尾调用</td><td>没有对应的 <code>bl</code>，也不会再 <code>ret</code></td></tr>
<tr><td>函数末尾的 <code>br xN</code></td><td>通过函数指针尾调用</td><td>前面通常刚从一个对象里读出 xN</td></tr>
<tr><td>没有 <code>stp x29, x30</code>、也没有 <code>bl</code></td><td>叶子函数</td><td>只用了 x0–x18 这类调用者保存寄存器</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>尾调用不会在调用栈上留下当前函数的帧，所以 backtrace 时可能“少一层”——不代表这个函数没被调用过。看调用关系时以 <code>b</code> 的目标为准，而不是只看栈回溯。</div></aside>

<h2 id="sec-5">AR04.5 间接调用：blr 的目标从哪来，函数指针怎么读</h2>
<p><code>blr xN</code> 跳到哪里，完全取决于 xN 里装了什么。这个值往往来自结构体里的一个函数指针字段——读懂了“取指针的那几条指令”，也就看懂了 C++ 虚函数、驱动的 file_operations 回调是怎么被调起来的。</p>
<div class="code">
<div class="code-title">典型虚函数调用：this->ops->func(this, arg)</div>
<pre><code>ldr  x8, [x0]            ; x8 = *x0（对象头里存的 ops 指针）
ldr  x8, [x8, #0x18]     ; x8 = ops->func（偏移 0x18）
blr  x8                  ; 调用它</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>含义</th><th>备注</th></tr></thead><tbody>
<tr><td><code>blr xN</code></td><td>间接调用，把返回地址写进 X30</td><td>普通函数指针调用</td></tr>
<tr><td><code>br xN</code></td><td>间接跳转，不写 X30</td><td>跳转表、尾调用</td></tr>
<tr><td><code>blraa</code> / <code>blrab</code></td><td>带 PAC 认证的间接调用</td><td>ARMv8.3+，认证失败直接崩</td></tr>
<tr><td><code>braa</code> / <code>brab</code></td><td>带 PAC 认证的间接跳转</td><td>同上，常见于回调分发</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>反汇编器遇到 <code>blr x8</code> 通常认不出目标，只会显示“indirect call”。要手工往前翻几条指令，看 x8 是从哪个对象、哪个偏移读出来的——这个偏移，就是“函数指针表在第几项”的答案。</div></aside>

<h2 id="sec-6">AR04.6 条件分支与循环：回跳、比较与 cbz / tbz</h2>
<p>循环的本质就是“往回跳的分支”。把比较指令和跳转条件配对读，再看循环变量每次怎么变，循环在做什么就清楚了。</p>
<div class="code">
<div class="code-title">一个完整的 for 循环与一个 while 写法</div>
<pre><code>; for (int i = 0; i &lt; n; i++) sum += a[i];
mov  w2, wzr
mov  w3, wzr
loop:
cmp  w3, w1
b.ge done
ldr  w4, [x0, w3, uxtw #2]
add  w2, w2, w4
add  w3, w3, #1
b    loop
done:
mov  w0, w2
ret

; while (--n) 的写法：subs 一边减一边设标志
subs w1, w1, #1
b.ne loop</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>看什么</th><th>典型场景</th></tr></thead><tbody>
<tr><td><code>cbz</code> / <code>cbnz</code></td><td>寄存器是否为 0</td><td>判空、判结束</td></tr>
<tr><td><code>tbz</code> / <code>tbnz</code></td><td>某一位是 0 还是 1</td><td>检查标志位</td></tr>
<tr><td><code>b.lt</code> / <code>b.ge</code></td><td>有符号比较结果</td><td>for 循环计数</td></tr>
<tr><td><code>b.lo</code> / <code>b.hs</code></td><td>无符号比较结果</td><td>长度、边界检查</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>读循环时别只看 <code>b.lt</code> 就下结论：先找到计数器是哪个寄存器、初始值是多少、每次加几、和谁比较。这四样凑齐，才能说出循环跑多少次——这是判断“越界能不能被触发”的前提。</div></aside>
"""

AR02 = r"""
<h2 id="sec-4">AR02.4 符号扩展与位宽：ldrb / ldrsh / ldrsw 什么时候用</h2>
<p>同一个地址，用 <code>ldrb</code> 读出来是 0–255，用 <code>ldrsb</code> 读出来是 -128–127。指令选错（或者你读错了指令），算出来的值就完全不是 C 代码里的那个数。</p>
<div class="code">
<div class="code-title">同地址不同读法</div>
<pre><code>ldrb  w0, [x1]        ; unsigned char → 零扩展到 32 位
ldrsb w0, [x1]        ; signed char   → 符号扩展到 32 位
ldrsh w0, [x1]        ; int16_t       → 符号扩展到 32 位
ldrsw x0, [x1]        ; int32_t       → 符号扩展到 64 位
ldr   x0, [x1]        ; 指针 / int64_t</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>读多少</th><th>扩展方式</th><th>对应 C 类型</th></tr></thead><tbody>
<tr><td><code>ldrb</code> / <code>ldrh</code> / <code>ldr wN</code></td><td>1 / 2 / 4 字节</td><td>零扩展</td><td><code>uint8_t</code> / <code>uint16_t</code> / <code>uint32_t</code></td></tr>
<tr><td><code>ldrsb</code> / <code>ldrsh</code> / <code>ldrsw</code></td><td>1 / 2 / 4 字节</td><td>符号扩展</td><td><code>int8_t</code> / <code>int16_t</code> / <code>int32_t</code></td></tr>
<tr><td><code>ldr xN</code></td><td>8 字节</td><td>—</td><td>指针 / <code>int64_t</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>看到 <code>ldrsw</code> 把 32 位读成 64 位，说明这个值在 C 里是有符号的 <code>int</code>，后面多半要参与地址计算或长度比较。如果长度校验用的也是有符号比较，就要警惕负数绕过的可能。</div></aside>

<h2 id="sec-5">AR02.5 成对访存与原子操作：ldp / stp、ldxr / stxr、cas</h2>
<p>反汇编里常见一次读写两个寄存器的 <code>ldp/stp</code>，也常见“读出—改—写回”的原子序列。前者让代码更紧凑，后者是锁和引用计数的实现方式。</p>
<div class="code">
<div class="code-title">成对访存与三类原子序列</div>
<pre><code>; 拷贝 16 字节
ldp  x0, x1, [x2]
stp  x0, x1, [x3]

; LL/SC：独占读-写，失败要重试
ldxr x0, [x1]
add  x0, x0, #1
stxr w2, x0, [x1]     ; w2 != 0 表示期间被别人改过，重试

; ARMv8.1 LSE：一条指令完成的原子操作
ldadd x0, x1, [x2]    ; *x2 += x1，旧值返回到 x0
cas   w0, w1, [x2]    ; compare-and-swap</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>指令</th><th>作用</th><th>典型场景</th></tr></thead><tbody>
<tr><td><code>ldp</code> / <code>stp</code></td><td>一次读写两个寄存器</td><td>函数首尾、结构体拷贝</td></tr>
<tr><td><code>ldxr</code> / <code>stxr</code></td><td>独占读 / 独占写（LL/SC）</td><td>自旋锁、引用计数</td></tr>
<tr><td><code>ldadd</code> / <code>ldclr</code> / <code>swp</code></td><td>原子读改写（LSE）</td><td>计数器、标志位</td></tr>
<tr><td><code>cas</code> / <code>casal</code></td><td>比较并交换</td><td>无锁结构、refcount</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>stxr</code> 后面跟着一条 <code>cbnz</code> 跳回去重试，就是一个完整的“CAS 循环”。这是并发代码的典型形状——分析竞态漏洞时，这类循环里的窗口期就是重点关注对象。</div></aside>

<h2 id="sec-6">AR02.6 偏移、对齐与位宽：读出来的数不对，先查这三样</h2>
<p>反汇编读出来的值跟预期对不上，多半不是指令读错，而是<b>字段偏移算错</b>、<b>位宽不对</b>或<b>结构体填充</b>没算进去。结构体为了对齐会插入空洞，字段在源码里的顺序不等于它在内存里的偏移。</p>
<div class="code">
<div class="code-title">结构体填充导致的“偏移 4 而不是 1”</div>
<pre><code>struct s {
    char  flag;    // 偏移 0
    // 3 字节填充：让 int 对齐到 4
    int   value;   // 偏移 4
};

ldrb  w0, [x1]       ; flag
ldr   w1, [x1, #4]   ; value（不是 #1）</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>坑</th><th>现象</th><th>怎么查</th></tr></thead><tbody>
<tr><td>字段偏移算错</td><td>读到的值不对或像指针</td><td>用 BTF / DWARF 看真实偏移（<code>pahole -C</code>）</td></tr>
<tr><td>位宽不对</td><td>只读到一半，或带进垃圾高位</td><td>看 <code>ldrb</code> / <code>ldr w</code> / <code>ldr x</code></td></tr>
<tr><td>字节序</td><td>魔数、协议字段的值对不上</td><td>注意 ARM64 通常小端；必要时用 <code>rev</code> 系列</td></tr>
<tr><td>对齐</td><td>独占/原子指令直接崩</td><td>检查地址是不是 4/8 的倍数</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>别背偏移。同一个结构体在不同内核版本、不同配置下字段顺序都可能变；写脚本前一定先用 BTF 或带调试信息的 vmlinux 核对当前版本的偏移。</div></aside>
"""

KR01 = r"""
<h2 id="sec-5">KR01.5 看头部：boot header 各字段与 unpack_bootimg 的输出</h2>
<p>拆包前先看头。不同版本（v0–v4）的头部字段布局不同：老版本里带 <code>recovery_dtbo</code>、<code>dtb</code> 等字段，新版本把页大小固定成 4096，还把 dtb 挪到了 <code>vendor_boot</code>。版本认错，切出来的“内核”可能是一堆乱码。</p>
<div class="code">
<div class="code-title">先读头部再动手</div>
<pre><code>magiskboot unpack -h boot.img
# 会打印 HEADER_VER、KERNEL_SZ、RAMDISK_SZ、CMDLINE 等字段

unpack_bootimg --boot_img boot.img --out boot_out/
# 输出目录里有 kernel、ramdisk、dtb 等，具体取决于 header 版本</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>含义</th><th>拆包时怎么用</th></tr></thead><tbody>
<tr><td>magic</td><td><code>ANDROID!</code> / <code>VNDRBOOT</code> / <code>AVB0</code></td><td>判断这是什么镜像</td></tr>
<tr><td><code>kernel_size</code> / <code>ramdisk_size</code></td><td>各段字节数</td><td>按页对齐往后切</td></tr>
<tr><td><code>header_version</code></td><td>0–4</td><td>决定后续字段布局</td></tr>
<tr><td><code>cmdline</code></td><td>内核命令行</td><td>看 <code>console=</code>、<code>androidboot.*</code> 等参数</td></tr>
<tr><td><code>os_version</code> / patch level</td><td>系统版本</td><td>用于对齐对应的 AOSP 与内核源码</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>老格式页大小可能是 2048，新格式固定 4096，各段都要按页向上取整。手工算偏移时这一步最容易错：<b>大小不是按实际字节紧挨着的</b>，中间按页对齐的空隙要算进去。</div></aside>

<h2 id="sec-6">KR01.6 bootconfig 与 cmdline：启动参数的后半段</h2>
<p>较新的 Android 把一部分启动参数从 cmdline 挪进了 <code>bootconfig</code>（一段 key=value 文本，常附在镜像末尾）。看启动参数时，<code>cmdline</code> 和 <code>bootconfig</code> 要一起看，设备上可以直接读运行时版本。</p>
<div class="code">
<div class="code-title">查看启动参数</div>
<pre><code># 设备上：运行时真实生效的参数
adb shell "cat /proc/cmdline"
adb shell "cat /proc/bootconfig"
# 镜像里：magiskboot 解包会产出 bootconfig 文件
bootconfig -d bootconfig   # 需要 bootconfig 工具</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>参数形式</th><th>例子</th><th>作用</th></tr></thead><tbody>
<tr><td><code>androidboot.*</code></td><td><code>androidboot.hardware=qcom</code></td><td>映射成系统属性 <code>ro.boot.*</code></td></tr>
<tr><td><code>console=</code></td><td><code>console=ttyMSM0,115200n8</code></td><td>串口日志输出到哪</td></tr>
<tr><td><code>nokaslr</code></td><td>—</td><td>关闭内核地址随机化（调试友好）</td></tr>
<tr><td><code>androidboot.selinux=</code></td><td><code>permissive</code></td><td>临时切 SELinux 模式（调试用）</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>改 cmdline 后如果不生效，先确认参数是不是已经挪到了 bootconfig 里——两边各看一遍，别只改一边。</div></aside>

<h2 id="sec-7">KR01.7 boot.img 之外：vendor_boot、dtbo 与 super</h2>
<p>现代设备上，一个“能开机”的包往往不止 boot.img：内核之外的厂商 ramdisk 和设备树在 <code>vendor_boot.img</code>，设备树叠加层在 <code>dtbo.img</code>，而 system/vendor 这些逻辑分区则被打包进 <code>super.img</code>（动态分区）。</p>
<div class="code">
<div class="code-title">拆这几个盒子</div>
<pre><code># vendor_boot：magic 是 VNDRBOOT
magiskboot unpack vendor_boot.img
# dtbo：设备树叠加层，反编译看节点
dtc -I dtb -O dts dtbo.img &gt; dtbo.dts 2&gt;/dev/null || true
# super：动态分区容器
lpdump super.img
lpunpack super.img out/
ls out/          # system_a.img vendor_a.img product_a.img ...</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>镜像</th><th>标识</th><th>里面有什么</th><th>常用工具</th></tr></thead><tbody>
<tr><td><code>boot.img</code></td><td>魔数 <code>ANDROID!</code></td><td>kernel（部分设备还带通用 ramdisk）</td><td><code>magiskboot</code> / <code>unpack_bootimg</code></td></tr>
<tr><td><code>vendor_boot.img</code></td><td>魔数 <code>VNDRBOOT</code></td><td>vendor ramdisk + dtb</td><td><code>magiskboot</code> / <code>unpack_bootimg</code></td></tr>
<tr><td><code>dtbo.img</code></td><td>—</td><td>设备树叠加层</td><td><code>dtc</code></td></tr>
<tr><td><code>super.img</code></td><td>—</td><td>动态分区容器（system / vendor / product / odm）</td><td><code>lpdump</code> / <code>lpunpack</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>“内核在哪个镜像里”不同设备不一样：老设备只在 <code>boot.img</code>，新设备的内核在 <code>boot</code>、dtb 在 <code>vendor_boot</code>。动手之前先 <code>fastboot getvar all</code> 看一眼分区清单，再决定拆哪个、刷哪个。</div></aside>
"""

apply("ar04-branch.html", '<h2 id="sec-4">AR04.4 本章自测</h2>', '<h2 id="sec-7">AR04.7 本章自测</h2>', AR04)
apply("ar02-loadstore.html", '<h2 id="sec-4">AR02.4 本章自测</h2>', '<h2 id="sec-7">AR02.7 本章自测</h2>', AR02)
apply("kr01-image.html", '<h2 id="sec-5">KR01.5 本章自测</h2>', '<h2 id="sec-8">KR01.8 本章自测</h2>', KR01)
