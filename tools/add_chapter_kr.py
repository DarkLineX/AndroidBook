# -*- coding: utf-8 -*-
"""第十部：内核逆向与漏洞利用（KR01–KR10）+ 分部页。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B

PREFIX = "../"

def fig(name, num, cap):
    return B.fig(name, num, cap)

def A(key):
    return B.anim_block(key, PREFIX)

CH = {}

# ── KR01 ────────────────────────────────────────────────────────
CH["kr01-image.html"] = dict(
    no="KR01", title="内核镜像：boot.img、vmlinux 与设备树拆解",
    en="动手之前，先知道手里这几个文件分别是什么",
    prev=None,
    body = '''
<p class="lead">内核逆向的起点不是 IDA，而是把一个 <code>boot.img</code> 拆开，弄清楚哪一段是内核、哪一段是 ramdisk、哪一段是设备树，以及它们各自会被加载到哪里。</p>
''' + B.plain('''
<p>很多人一上来就找 <code>vmlinux</code>，但手机给你的往往只有一个 <code>boot.img</code>。它像一个快递盒：外面是头，里面塞着内核、ramdisk、设备树和启动参数。先把盒子拆对，后面才有得谈。</p>
<p>这一章只做一件事：<strong>把镜像里的每一段认出来</strong>。认错了，后面所有地址、符号、偏移全是错的。</p>
''') + '''
<h2 id="sec-1">KR01.1 镜像里到底有几段</h2>
<p>Android 的 boot 镜像格式（boot header v0–v4）基本固定：头部记录版本、各段大小与加载地址，后面紧跟各段内容。</p>
''' + B.tbl(["段", "内容", "常见格式", "加载到"], [
    ["kernel", "内核镜像", "gzip / lz4 / 未压缩 Image", "内核加载地址（如 0x80008000）"],
    ["ramdisk", "init 与第一阶段脚本", "cpio.gz / lz4", "ramdisk 加载地址"],
    ["dtb", "设备树", "FDT blob", "dtb 加载地址"],
    ["cmdline", "内核命令行", "ASCII", "—"],
    ["bootconfig", "附加参数（新版本）", "文本", "—"],
]) + '''
<p>头部里的 <code>magic</code> 是判断格式的第一步。看到 <code>ANDROID!</code> 就是标准 boot header；看到 <code>VNDRBOOT</code> 是 vendor_boot；看到 <code>AVB0</code> 说明这个镜像带 AVB 签名尾巴。</p>
''' + fig("f_kr01_layers.png", "KR01-1", "同一份内核被包装、压缩、重定位了三次：boot.img → 压缩 kernel → Image → 运行时内存") + '''
<h2 id="sec-2">KR01.2 解包：三条命令</h2>
''' + B.code_block("解包 boot.img（Magisk 的 magiskboot 最好用）", '''# 1) 最省事：magiskboot
magiskboot unpack boot.img
# 产出：kernel、ramdisk.cpio、dtb、header、kernel_dtb 等

# 2) 看头部信息
magiskboot unpack -h boot.img

# 3) AOSP 自带：unpack_bootimg（需要 Python 环境）
unpack_bootimg --boot_img boot.img --out boot_out/

# 4) 打包回去（改完内核后）
magiskboot repack boot.img new_boot.img''') + '''
<p>解包之后先别急着反编译，先做三个确认：</p>
<ol>
<li><code>file kernel</code>：它是 gzip、lz4 还是裸 Image？</li>
<li><code>hexdump -C kernel | head</code>：前 4 字节是不是压缩魔数（<code>1f 8b</code> 是 gzip，<code>04 22 4d 18</code> 是 lz4）？</li>
<li><code>strings kernel | grep -i "Linux version"</code>：能读到内核版本与编译者。</li>
</ol>
''' + A("a_bootimg_unpack") + '''
<h2 id="sec-3">KR01.3 从 Image 到 vmlinux</h2>
<p>解压出来的是裸的 <code>Image</code>（ARM64 通常是 <code>Image.gz</code> 解压后得到的 ELF 或 binary）。它没有符号表，但内核镜像里其实<strong>自带压缩的 kallsyms</strong>，用 <code>vmlinux-to-elf</code> 可以把它还原成带符号的 ELF。</p>
''' + B.code_block("还原 vmlinux", '''# 解压（如果还没解）
gunzip -c kernel > Image

# vmlinux-to-elf 会把内嵌的 kallsyms 还原成符号表
pip install vmlinux-to-elf
vmlinux-to-elf Image vmlinux.elf

# 验证
nm vmlinux.elf | head
readelf -S vmlinux.elf | grep -E "text|rodata|data"''') + '''
<p>拿到带符号的 <code>vmlinux.elf</code> 后，IDA / Ghidra 才能正确识别函数边界。如果还原失败，说明这个内核的 kallsyms 被裁剪或压缩格式不标准，退一步可以用 <code>System.map</code>（如果设备树或源码里有）或直接从运行时读 <code>/proc/kallsyms</code>。</p>
''' + fig("f_kr02_symbols.png", "KR01-2", "拿到内核地址的几条路：静态符号、运行时表、指针泄露与结构反推") + '''
<h2 id="sec-4">KR01.4 设备树：硬件的地图</h2>
<p>设备树（DTB）是内核了解硬件布局的唯一途径：内存基址与大小、中断控制器、串口、GPIO、电源管理芯片都在里面。做内核调试时，它决定了你串口打印能不能出来。</p>
''' + B.code_block("查看设备树", '''# 反编译 dtb
dtc -I dtb -O dts dtb > board.dts

# 看关键节点
grep -n -E "memory|chosen|serial|interrupt" board.dts | head -40''') + '''
<aside class="note"><span class="note-tag">要点</span><div>镜像拆解的顺序是固定的：<strong>头部 → kernel → ramdisk → dtb → cmdline</strong>。任何一步的格式判断错了，后面都会连锁出错。</div></aside>

<h2 id="sec-5">KR01.5 本章自测</h2>
<ul>
<li>怎么判断 <code>kernel</code> 段是 gzip 还是 lz4？</li>
<li><code>vmlinux-to-elf</code> 还原的符号从哪来？为什么没有符号表也能还原？</li>
<li>设备树里的 <code>memory</code> 节点写错了，会发生什么？</li>
<li>ramdisk 里的 <code>init</code> 是谁写的？它和内核的关系是什么？</li>
</ul>
''')

# ── KR02 ────────────────────────────────────────────────────────
CH["kr02-symbols.html"] = dict(
    no="KR02", title="符号、地址与 KASLR",
    en="先有地图再谈打点：地址从哪来，偏移怎么算",
    body = '''
<p class="lead">内核逆向里最常被问的一句话是“这个地址对不对”。答案取决于三件事：静态符号、运行时的 KASLR 偏移、以及你从哪里泄露到的那个指针。</p>
''' + B.plain('''
<p>编译出来的内核里，每个函数都有一个<strong>静态地址</strong>（写在 vmlinux 里）。但手机每次启动时，内核会被整体随机平移一段距离——这就是 KASLR。于是运行时地址 = 静态地址 + 偏移。</p>
<p>你只要拿到<strong>任意一个</strong>运行时内核指针，减去它在 vmlinux 里的静态地址，偏移就出来了。之后所有符号的运行时地址都能算。</p>
''') + '''
<h2 id="sec-1">KR02.1 符号从哪来</h2>
''' + B.tbl(["来源", "优点", "局限"], [
    ["vmlinux / System.map", "静态符号完整，带类型", "不含 KASLR 偏移"],
    ["/proc/kallsyms", "运行时真实地址", "权限收紧后常被清零或过滤"],
    ["内嵌 kallsyms 还原", "无需 root 也能拿到符号", "依赖压缩格式，可能被裁剪"],
    ["指针泄露", "直接给出一个运行时地址", "需要先有漏洞或信息泄露点"],
]) + '''
<p>Android 上 <code>/proc/kallsyms</code> 的地址字段通常会被内核按 <code>kptr_restrict</code> 清零。但符号名还在，配合静态 vmlinux 就能知道“谁是谁”，只差一个偏移。</p>
''' + A("a_kallsyms_lookup") + '''
<h2 id="sec-2">KR02.2 算偏移</h2>
''' + B.code_block("从泄露指针算 KASLR 偏移", '''# 假设泄露到某个内核函数的运行时地址
LEAK = 0xffffffc009a3c4d0

# 在 vmlinux 里查这个符号的静态地址
# nm vmlinux | grep do_sys_openat2
STATIC = 0xffffffc008c0a4d0

kaslr_offset = LEAK - STATIC
print(hex(kaslr_offset))   # 例如 0xe32000，应是 2MB 对齐

# 之后任意符号：
def runtime(sym_static):
    return sym_static + kaslr_offset''') + '''
<p>自检技巧：ARM64 内核的 KASLR 偏移通常按 2MB 对齐。如果算出来的偏移不是 2MB 的整数倍，说明你泄露的不是内核指针（可能是用户态地址，或某个数据区的值）。</p>
''' + A("a_kaslr_leak") + '''
<h2 id="sec-3">KR02.3 从结构里找地址</h2>
<p>没有直接泄露时，可以顺着已知结构体指针往下找。最常见的两条链：</p>
<ul>
<li><code>current</code> → <code>task_struct</code> → <code>cred</code>：用来找当前进程的权限结构；</li>
<li><code>task_struct</code> → <code>mm</code> → <code>pgd</code>：用来找页表；</li>
<li><code>task_struct</code> → <code>files</code> → <code>fdtable</code> → <code>file</code> → <code>f_op</code>：用来找文件操作函数表。</li>
</ul>
<p>但要注意：<strong>结构体偏移取决于内核版本与配置</strong>。一定要用对应版本的 BTF（<code>/sys/kernel/btf/vmlinux</code>）或 vmlinux 里的 DWARF 来确认，而不是背固定偏移。</p>
''' + B.code_block("用 BTF 查结构体偏移", '''# 设备上（需要 root）导出 BTF
adb shell "cat /sys/kernel/btf/vmlinux" > vmlinux.btf

# 本机用 bpftool 查看结构体
bpftool btf dump file vmlinux.btf format c | grep -A 40 "struct task_struct"

# 或者用 pahole（需要带 debug info 的 vmlinux）
pahole -C cred vmlinux''') + '''
<aside class="note"><span class="note-tag">要点</span><div>结构体偏移不是常量，是<strong>版本相关的配置产物</strong>。任何写死的偏移都只对特定内核有效，必须用 BTF/DWARF 核对。</div></aside>

<h2 id="sec-4">KR02.4 本章自测</h2>
<ul>
<li>KASLR 偏移为什么通常是 2MB 对齐？</li>
<li><code>/proc/kallsyms</code> 里地址被清零，还能怎么用？</li>
<li>拿到一个泄露指针后，怎么验证它确实是内核指针？</li>
<li>BTF 和 DWARF 各适合什么场景？</li>
</ul>
''')

# ── KR03 ────────────────────────────────────────────────────────
CH["kr03-memory.html"] = dict(
    no="KR03", title="内核内存原语：读、写与权限",
    en="没有原语就没有利用：先搞清楚你能动到什么",
    body = '''
<p class="lead">漏洞利用的一切，最后都要落到两个动作上：<strong>读一块内存</strong>和<strong>写一块内存</strong>。这一章讲内核里可用的读写路径，以及它们各自的限制。</p>
''' + B.plain('''
<p>把内核想成一个有权限管理的仓库：大多数门是锁着的，但总有些门开着——<code>/dev/mem</code>、<code>/proc/kcore</code>、或者某个驱动提供的 ioctl。找到那扇开着的门，就等于拿到了一把万能钥匙。</p>
<p>但“能读能写”还不等于“能提权”：还有 SELinux、还有只读页、还有完整性校验。先看清路，再动手。</p>
''') + '''
<h2 id="sec-1">KR03.1 三条常见读写路径</h2>
''' + B.tbl(["路径", "能力", "限制"], [
    ["/dev/mem", "映射物理内存直接读写", "很多设备默认禁用，受 CONFIG_STRICT_DEVMEM 限制"],
    ["/proc/kcore", "以 ELF 形式读内核虚拟内存", "只读，且通常仅 root 可读"],
    ["驱动 ioctl / 越界对象", "任意读写或受控读写", "需要对应漏洞或驱动缺陷"],
    ["内核模块 / KPM", "内核内直接读写", "需要能加载模块，受签名与 SELinux 约束"],
]) + '''
''' + A("a_kernel_rw") + '''
<h2 id="sec-2">KR03.2 从“能读写”到“有用”</h2>
<p>拿到写原语之后，第一件事不是改 cred，而是<strong>先做一次无害读写验证</strong>：读一个已知内容的内核变量，确认读出来的值符合预期；写一个无关紧要的字段，确认写进去了且系统没崩。</p>
''' + B.code_block("验证读写原语（示意）", '''# 1) 读：找一个已知初值的全局变量
val = arb_read(addr_of("some_global"))
assert val == expected_value

# 2) 写：改一个不影响功能的字段，再读回来确认
arb_write(addr_of("some_flag"), 1)
assert arb_read(addr_of("some_flag")) == 1''') + '''
<p>这一步的意义在于：把“可能能写”变成“确实能写”。很多利用链崩在第一步，是因为地址算错了，或者写到了只读页。</p>
<h2 id="sec-3">KR03.3 只读页与页表</h2>
<p>内核的 <code>.rodata</code> 与函数代码段是只读的。直接写会触发缺页异常，轻则报错重则 panic。想改这些地方，通常要经过页表：把对应 PTE 的写位打开。</p>
<p>改页表本身又需要先找到页表地址，而这往往需要先有读原语和地址泄露。所以利用链通常是：<strong>读原语 → 泄露 → 找页表 → 改 PTE → 写只读区</strong>。</p>
<aside class="note"><span class="note-tag">要点</span><div>读和写是两种不同的能力，代价也不同。很多漏洞只给读或只给写，此时要去找另一条链把另一半补齐。</div></aside>

<h2 id="sec-4">KR03.4 本章自测</h2>
<ul>
<li>为什么 <code>/dev/mem</code> 在现代设备上通常不可用？</li>
<li>拿到写原语后，第一步应该做什么？</li>
<li>想改 <code>.rodata</code> 里的常量，为什么需要动页表？</li>
<li>“读原语”和“写原语”各自能用来干什么？</li>
</ul>
''')

# ── KR04 ────────────────────────────────────────────────────────
CH["kr04-heap.html"] = dict(
    no="KR04", title="内核堆布局：SLUB、缓存与跨缓存",
    en="越界能读到什么，取决于邻居是谁",
    body = '''
<p class="lead">内核堆不是一块连续的大内存，而是按大小分桶的多个缓存。理解 SLUB 的分配规则，才能控制“谁和谁挨着”，而这正是堆利用的核心。</p>
''' + B.plain('''
<p>想象一个快递分拣中心：包裹按大小分到不同的货架（kmalloc-32、kmalloc-64、kmalloc-192……）。同一个货架上的包裹紧挨着放，所以一个包裹的“越界”只能碰到同货架上的邻居。</p>
<p>于是堆利用的第一课是：<strong>想办法让目标对象和你可控的对象待在同一个货架、且相邻</strong>。</p>
''') + '''
<h2 id="sec-1">KR04.1 SLUB 的分配规则</h2>
<ul>
<li>按请求大小选缓存：<code>kmalloc-8/16/32/64/96/128/192/256…</code>；</li>
<li>同一 CPU 有 per-cpu 缓存，分配优先从当前 CPU 的 freelist 取；</li>
<li>释放的对象进入 freelist，<strong>下一次同尺寸分配大概率复用同一块</strong>；</li>
<li>不同 CPU 的 freelist 相互独立，这会影响“占位”是否成功。</li>
</ul>
''' + fig("f_kr04_heap.png", "KR04-1", "SLUB 缓存：同尺寸对象紧挨着放，越界读能碰到谁取决于邻居是谁") + '''
<h2 id="sec-2">KR04.2 占位与释放的节奏</h2>
<p>一个典型的堆布局操作序列：</p>
<ol>
<li><strong>喷</strong>：大量分配可控对象（如 msg_msg），把空闲槽填满；</li>
<li><strong>开洞</strong>：释放其中一个，留下空洞；</li>
<li><strong>占位</strong>：分配目标对象，让它落进空洞；</li>
<li><strong>触发</strong>：对旧指针操作，读或写落到目标对象上。</li>
</ol>
<p>这套“喷—洞—占—触”的节奏在几乎所有堆利用里都会出现，区别只在对象和原语不同。</p>
''' + A("a_msg_msg") + '''
<h2 id="sec-3">KR04.3 常见可占位对象</h2>
''' + B.tbl(["对象", "大小", "可控程度", "常见用途"], [
    ["msg_msg", "可变（头部 48 字节 + 数据）", "内容与长度可控", "占位、越界读"],
    ["pipe_buffer", "固定约 40 字节", "flags 等字段可被改", "写只读页"],
    ["sk_buff", "可变", "数据可控", "跨缓存占位"],
    ["setxattr", "可变", "内容可控", "临时占位、释放时机"],
    ["seq_operations", "小对象", "函数指针", "控制流劫持"],
]) + '''
<p>注意：不同内核版本里这些结构的大小与字段顺序会变。一定要用 BTF 查当前版本的 <code>sizeof</code> 与偏移。</p>
''' + B.code_block("用 BTF 查对象大小", '''bpftool btf dump file vmlinux.btf format c | grep -A 12 "struct msg_msg"
bpftool btf dump file vmlinux.btf format c | grep -A 12 "struct pipe_buffer"''') + '''
<aside class="note"><span class="note-tag">要点</span><div>堆利用不是“找到漏洞就赢”，而是<strong>布局的艺术</strong>。同一个漏洞，布局对了稳定提权，布局错了就是随机 panic。</div></aside>

<h2 id="sec-4">KR04.4 本章自测</h2>
<ul>
<li>为什么不同尺寸的对象不会互相影响？</li>
<li>per-cpu freelist 对占位有什么影响？</li>
<li>“喷—洞—占—触”四步各自的作用是什么？</li>
<li>怎么确认某个对象的实际大小？</li>
</ul>
''')

# ── KR05 ────────────────────────────────────────────────────────
CH["kr05-vuln.html"] = dict(
    no="KR05", title="常见内核漏洞类型：越界、UAF 与类型混淆",
    en="先会认 bug，再谈利用",
    body = '''
<p class="lead">内核漏洞五花八门，但按“原语”归类其实就几类：越界读写、释放后使用、类型混淆、以及逻辑错误导致的权限绕过。认清类别，才知道该找什么原语。</p>
''' + B.plain('''
<p>把漏洞想成“门没锁好”。越界是门框太大，你能伸手够到隔壁；UAF 是门锁拆了但钥匙还在你手里；类型混淆是把仓库当成了办公室，按错的图纸去用里面的东西。</p>
<p>这一章讲怎么从代码或补丁里认出它们，以及每一类通常能给什么原语。</p>
''') + '''
<h2 id="sec-1">KR05.1 四类漏洞对照</h2>
''' + B.tbl(["类型", "典型成因", "常见原语", "利用难点"], [
    ["越界读/写", "长度校验缺失、整数溢出", "相邻对象读写", "控制布局、找到有价值邻居"],
    ["UAF", "释放后仍有指针引用", "读写已释放对象", "重新占位、时机控制"],
    ["类型混淆", "错误的 union / 强转", "按错误结构解释内存", "构造合法但语义错误的对象"],
    ["逻辑漏洞", "权限检查缺失或可绕过", "绕过访问控制", "不涉及内存破坏，靠语义"],
]) + '''
''' + fig("f_kr03_chain.png", "KR05-1", "内核漏洞利用的通用链：从 bug 到原语，再到地址、布局与改写") + '''
<h2 id="sec-2">KR05.2 UAF 的典型形态</h2>
<p>UAF 的本质是“还拿着指针”。常见来源：</p>
<ul>
<li>并发竞争：一个线程释放，另一个线程仍在用；</li>
<li>错误处理路径：出错分支释放了对象，但调用方继续使用；</li>
<li>引用计数错误：少加一次引用，对象被提前释放。</li>
</ul>
''' + A("a_uaf_chain") + '''
<h2 id="sec-3">KR05.3 类型混淆长什么样</h2>
<p>典型写法是 <code>union</code> 或 <code>container_of</code> 用错。比如同一个指针既被当成 <code>struct file</code> 又被当成 <code>struct socket</code>，字段偏移完全不同，于是读到的“函数指针”其实是别的数据。</p>
<p>这类漏洞的利用往往是：构造一个对象，让它在 A 视角下是合法数据，在 B 视角下是可控的函数指针。</p>
<h2 id="sec-4">KR05.4 从补丁反推漏洞</h2>
<p>最有效的学习方式是看真实补丁：一个 <code>if (len > sizeof(buf)) return -EINVAL;</code> 的新增，往往对应一个越界。把补丁前后的代码对比，再去找触发路径，比空想快得多。</p>
''' + B.code_block("从补丁看漏洞（示意）", '''--- a/drivers/foo/bar.c
+++ b/drivers/foo/bar.c
@@ -120,6 +120,9 @@ static long foo_ioctl(struct file *f, unsigned int cmd, unsigned long arg)
     struct foo_req req;
     if (copy_from_user(&req, (void __user *)arg, sizeof(req)))
         return -EFAULT;
+    if (req.len > sizeof(req.buf))
+        return -EINVAL;
     memcpy(kbuf, req.buf, req.len);   // 修复前：req.len 未校验 → 越界''') + '''
<aside class="note"><span class="note-tag">要点</span><div>看补丁时先问三个问题：<strong>谁触发、触发条件是什么、修复前会越界到哪里</strong>。三个都答上来，才算真看懂了。</div></aside>

<h2 id="sec-5">KR05.5 本章自测</h2>
<ul>
<li>UAF 和“悬空指针”是同一个东西吗？</li>
<li>类型混淆为什么能绕过类型检查？</li>
<li>从补丁反推漏洞时，最该关注哪几行？</li>
<li>逻辑漏洞为什么不需要内存破坏也能提权？</li>
</ul>
''')

# ── KR06 ────────────────────────────────────────────────────────
CH["kr06-exploit.html"] = dict(
    no="KR06", title="典型利用链：msg_msg 与 pipe_buffer",
    en="两个经典原语，看懂就能迁移到大多数堆利用",
    body = '''
<p class="lead">内核堆利用里有两个反复出现的名字：<code>msg_msg</code> 负责“读”，<code>pipe_buffer</code> 负责“写”。把这两条链吃透，大多数堆利用只是换对象。</p>
''' + B.plain('''
<p><code>msg_msg</code> 是消息队列里的消息对象，它的特点是“长度可控、内容可控”，所以很适合做占位和越界读。你把它的长度字段改大，读消息时就会多读一截，读到邻居的内容——里面的指针就是泄露。</p>
<p><code>pipe_buffer</code> 是管道缓冲区，它指向一个内存页。如果能把它的标志位改掉，就能往只读页里写数据。这是很多“改只读文件”利用的起点。</p>
''') + '''
<h2 id="sec-1">KR06.1 msg_msg 的结构</h2>
''' + B.code_block("msg_msg 结构（简化）", '''struct msg_msg {
    struct list_head m_list;   // 链表指针
    long m_type;               // 消息类型
    size_t m_ts;               // 消息长度（关键字段）
    struct msg_msgseg *next;   // 超出首段时的续链
    void *security;            // SELinux 等安全字段
    /* 消息体紧跟其后 */
};''') + '''
<p>越界读的关键就是 <code>m_ts</code>：它决定 <code>msgrcv</code> 时拷贝多少字节。把它改大，就能读到消息体后面的相邻对象。</p>
''' + A("a_msg_msg") + '''
<h2 id="sec-2">KR06.2 pipe_buffer 的结构</h2>
''' + B.code_block("pipe_buffer 结构（简化）", '''struct pipe_buffer {
    struct page *page;     // 指向的页
    unsigned int offset;
    unsigned int len;
    const struct pipe_buf_operations *ops;
    unsigned int flags;    // PIPE_BUF_FLAG_CAN_MERGE 等
    unsigned long private;
};''') + '''
<p>如果能把 <code>flags</code> 的 <code>CAN_MERGE</code> 位打开，再向管道写数据，数据就会合并进 <code>page</code> 指向的那一页——即使那一页本来是只读的文件页。</p>
''' + A("a_pipe_buffer") + '''
<h2 id="sec-3">KR06.3 一条完整链的样子</h2>
<ol>
<li>用 UAF 或越界，拿到对某个 <code>msg_msg</code> 的改写能力；</li>
<li>改 <code>m_ts</code>，读消息，泄露相邻对象里的内核指针；</li>
<li>用泄露的指针算出 KASLR 偏移；</li>
<li>换目标：把 <code>pipe_buffer</code> 摆到可控位置，改它的 <code>flags</code>；</li>
<li>往管道写，改写只读文件页（如 <code>/etc/passwd</code> 或某个可执行文件）；</li>
<li>触发修改后的文件，完成提权。</li>
</ol>
''' + B.tbl(["阶段", "用的原语", "要拿到的东西"], [
    ["信息泄露", "msg_msg 越界读", "内核指针 → KASLR 偏移"],
    ["布局", "喷对象、开洞、占位", "目标对象在可控位置"],
    ["写只读页", "pipe_buffer flags", "改写文件内容"],
    ["提权", "触发被改文件", "root 或持久化"],
]) + '''
<aside class="note"><span class="note-tag">要点</span><div>不要背链，要背<strong>阶段</strong>：泄露 → 布局 → 改写 → 触发。换了对象，阶段还是这四个。</div></aside>

<h2 id="sec-4">KR06.4 本章自测</h2>
<ul>
<li><code>msg_msg</code> 的哪个字段决定越界读的长度？</li>
<li><code>pipe_buffer</code> 的哪个标志位能实现“写只读页”？</li>
<li>为什么信息泄露阶段要先算 KASLR 偏移？</li>
<li>写只读页之后，通常怎么触发提权？</li>
</ul>
''')

# ── KR07 ────────────────────────────────────────────────────────
CH["kr07-privesc.html"] = dict(
    no="KR07", title="提权落点与稳定化",
    en="改哪里最稳：cred、全局变量还是页表",
    body = '''
<p class="lead">拿到写原语之后，真正的选择才开始：改 <code>cred</code>、改全局变量、还是改页表？每种落点的稳定性、可检测性和后果都不一样。</p>
''' + B.plain('''
<p>提权不是“改个字段就完事”。改完之后系统还要能跑、进程还要能活、改动还要不被校验打回。选落点就是在选“怎么改最不容易出问题”。</p>
''') + '''
<h2 id="sec-1">KR07.1 常见落点对比</h2>
''' + fig("f_kr05_priv.png", "KR07-1", "提权的几条常见落点：cred、modprobe_path、core_pattern、页表与函数指针") + '''
''' + B.tbl(["落点", "做法", "优点", "风险"], [
    ["cred", "把当前进程 cred 的 uid/gid 改成 0", "干净、只影响当前进程", "需要先找到 cred 地址"],
    ["modprobe_path", "改成自己的脚本路径，触发未知格式执行", "实现简单", "全局变量，可能影响其他进程"],
    ["core_pattern", "改崩溃处理程序路径，触发 coredump", "不需找到 cred", "同样全局，触发条件受限"],
    ["页表", "改 PTE 让只读页可写", "能力最强", "一步错就 panic"],
    ["函数指针", "替换 ops 回调跳转", "可直接控制流", "依赖具体对象与加固状态"],
]) + '''
<h2 id="sec-2">KR07.2 找到当前进程的 cred</h2>
<p>ARM64 上没有现成的“当前进程”符号可直接读，通常走这几步：</p>
<ol>
<li>通过某个内核 API 或结构拿到当前 <code>task_struct</code>；</li>
<li>按 BTF 查到的偏移读 <code>task_struct-&gt;cred</code>；</li>
<li>读 <code>cred</code> 里的 <code>uid</code>、<code>euid</code>、<code>cap_effective</code>；</li>
<li>改写这些字段；</li>
<li>验证 <code>getuid()</code> 与能力位是否变化。</li>
</ol>
''' + B.code_block("cred 的关键字段（简化）", '''struct cred {
    atomic_t usage;
    kuid_t uid, gid, suid, sgid, euid, egid, fsuid, fsgid;
    kernel_cap_t cap_inheritable, cap_permitted, cap_effective;
    /* ... */
};''') + '''
<h2 id="sec-3">KR07.3 稳定化：别让系统崩</h2>
<ul>
<li>改之前先保存原值，便于回滚；</li>
<li>改完立刻做最小验证（<code>id</code>、读一个 root 文件）；</li>
<li>不要一次改多个对象，出错时分不清是哪一步；</li>
<li>注意引用计数：改完别把对象提前释放；</li>
<li>避免在中断上下文或持锁路径里做重活。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>稳定化的核心是<strong>可回滚、可验证、最小改动</strong>。一次只改一个字段，改完立刻验证。</div></aside>

<h2 id="sec-4">KR07.4 本章自测</h2>
<ul>
<li>改 <code>cred</code> 和改 <code>modprobe_path</code> 各有什么代价？</li>
<li>怎么确认自己真的提权了，而不是只改了内存？</li>
<li>为什么改全局变量比改 <code>cred</code> 更容易出问题？</li>
<li>改完页表后，怎么验证没有破坏其他映射？</li>
</ul>
''')

# ── KR08 ────────────────────────────────────────────────────────
CH["kr08-hardening.html"] = dict(
    no="KR08", title="内核加固与对抗：PAC、BTI、CFI 与 seccomp",
    en="每道墙拦的是哪一步，先搞清楚再谈绕过",
    body = '''
<p class="lead">现代 Android 内核叠了多层加固：地址随机化、页表隔离、指针认证、控制流完整性、以及系统调用过滤。这一章讲每一层在拦什么，以及它改变了利用链的哪一环。</p>
''' + B.plain('''
<p>加固不是“让你做不了”，而是“让你多花几步”。KASLR 让你先泄露，PAC 让你不能随便跳，BTI 让你不能跳到函数中间，CFI 让你只能跳到合法目标，seccomp 让你不能随便调系统调用。</p>
<p>每绕开一层，利用链就多一环；所以真正要问的是：<strong>这一层逼我多做哪一步？</strong></p>
''') + '''
<h2 id="sec-1">KR08.1 加固对照表</h2>
''' + fig("f_kr06_hardening.png", "KR08-1", "内核加固：每一层拦的是哪一步，常见应对是什么") + '''
''' + B.tbl(["机制", "拦什么", "对利用链的影响"], [
    ["KASLR", "直接使用静态地址", "先要泄露一个内核指针"],
    ["KPTI", "内核页表与用户页表共用", "需要单独的页表切换或 gadget"],
    ["PAC", "伪造返回地址/函数指针", "指针必须带正确签名，否则崩溃"],
    ["BTI", "跳到指令中间", "间接跳转只能落在 bti 指令上"],
    ["CFI", "间接调用到非法目标", "只能跳到类型匹配的函数"],
    ["SMEP/SMAP", "内核执行/访问用户页", "不能把用户态代码当跳板"],
    ["seccomp", "任意系统调用", "可用调用集合被白名单限制"],
]) + '''
<h2 id="sec-2">KR08.2 PAC 与 BTI</h2>
<p>PAC（Pointer Authentication）用密钥给指针签名，把签名放在指针高位；使用前验证，不匹配就触发异常。BTI（Branch Target Identification）要求间接跳转的目标以 <code>bti</code> 指令开头。</p>
''' + A("a_pac_bti") + '''
<p>对 hook 的影响很直接：改函数入口做 inline hook，如果目标是间接跳转进来的，可能直接触发 BTI 异常；改返回地址，PAC 校验不过。于是绕过思路往往从“改控制流”转向“改数据”——改 <code>cred</code> 这类数据字段不需要经过指针认证。</p>
<h2 id="sec-3">KR08.3 seccomp 与系统调用过滤</h2>
<p>Android 的应用进程普遍挂了 seccomp 过滤器，按调用号白名单放行。被拦的调用返回 <code>EPERM</code>，表现就是“某个功能突然不可用”。</p>
''' + A("a_seccomp") + '''
<p>分析时看到 <code>EPERM</code> 先别怀疑权限，先确认是不是 seccomp 拦的：查 <code>/proc/&lt;pid&gt;/status</code> 里的 <code>Seccomp</code> 字段，以及 <code>seccomp_filters</code>。</p>
''' + B.code_block("确认 seccomp 状态", '''adb shell "grep -i seccomp /proc/<pid>/status"
# Seccomp: 2 表示过滤器已启用（strict/filter 取决于内核）

adb shell "cat /proc/<pid>/status | grep -i cap"''') + '''
<aside class="note"><span class="note-tag">要点</span><div>面对加固，先判断<strong>它拦的是哪一步</strong>：是地址、是控制流、还是调用权限。然后决定是绕开它，还是换一条不需要经过它的路径。</div></aside>

<h2 id="sec-4">KR08.4 本章自测</h2>
<ul>
<li>PAC 保护的是哪类指针？为什么改数据不受它影响？</li>
<li>BTI 对 inline hook 有什么具体限制？</li>
<li>seccomp 拦下的调用返回什么错误码？</li>
<li>KPTI 改变了利用链的哪一步？</li>
</ul>
''')

# ── KR09 ────────────────────────────────────────────────────────
CH["kr09-debug.html"] = dict(
    no="KR09", title="内核调试与追踪：QEMU、ftrace 与 kprobe",
    en="内核逆向的一半功夫在“看得见”",
    body = '''
<p class="lead">内核崩溃时没有堆栈、没有日志，是最难受的。这一章讲怎么把内核“看住”：用 QEMU 起一个可调试的环境，用 ftrace 看函数调用，用 kprobe 打点。</p>
''' + B.plain('''
<p>调试内核有两种思路：一种是<strong>静态</strong>——反编译 vmlinux，读代码；另一种是<strong>动态</strong>——真的跑起来，看它每一步做了什么。前者快，后者准，通常两个一起用。</p>
<p>最舒服的环境是自己用 QEMU 起一个 ARM64 虚拟机，挂上 <code>-s -S</code>，然后用 gdb 连上去单步。崩了重来只要几秒。</p>
''') + '''
<h2 id="sec-1">KR09.1 用 QEMU 起一个可调试内核</h2>
''' + B.code_block("QEMU + gdb 调试内核", '''# 启动（-s 开 gdb 端口 1234，-S 启动即暂停）
qemu-system-aarch64 \\
  -M virt -cpu cortex-a57 -m 2048 -nographic \\
  -kernel Image -append "console=ttyAMA0 nokaslr" \\
  -initrd rootfs.cpio.gz -s -S

# 另一个终端连 gdb
gdb vmlinux.elf
(gdb) target remote :1234
(gdb) hbreak start_kernel
(gdb) continue''') + '''
<p>注意 <code>nokaslr</code>：调试时关掉 KASLR，符号地址直接可用，省掉算偏移的麻烦。研究完再打开 KASLR 验证真实行为。</p>
<h2 id="sec-2">KR09.2 ftrace：看函数调用</h2>
''' + B.code_block("用 ftrace 追踪函数", '''# 挂载 debugfs
mount -t debugfs none /sys/kernel/debug

# 设置要追踪的函数
cd /sys/kernel/debug/tracing
echo function > current_tracer
echo do_sys_openat2 > set_ftrace_filter
echo 1 > tracing_on
cat trace
echo 0 > tracing_on''') + '''
<p>ftrace 的好处是<strong>不需要改代码、不需要重启</strong>，只要有 root 就能开。代价是它只能看函数进出，看不到参数与返回值（要看这些得用 kprobe）。</p>
<h2 id="sec-3">KR09.3 kprobe：在任意指令处打点</h2>
''' + B.code_block("用 kprobe 打印参数", '''# 在 do_sys_openat2 入口打点，打印第一个参数
cd /sys/kernel/debug/tracing
echo 'p:myopen do_sys_openat2 dfd=%di filename=+0(%si):string' > kprobe_events
echo 1 > events/kprobes/myopen/enable
cat trace_pipe''') + '''
<p>kprobe 能看到参数，但要注意寄存器约定：ARM64 上前几个参数在 <code>x0–x7</code>，不是 <code>di/si</code>（那是 x86 的写法）。写 probe 前先确认架构。</p>
<h2 id="sec-4">KR09.4 panic 之后怎么办</h2>
<ul>
<li>打开 <code>panic_on_oops</code> 与串口日志，保证崩溃信息能打出来；</li>
<li>用 <code>pstore</code> / <code>ramoops</code> 保存上一次崩溃的日志；</li>
<li>用 <code>CONFIG_DEBUG_INFO</code> 编译，让堆栈能翻译成函数名；</li>
<li>崩溃地址配合 vmlinux 做 <code>addr2line</code>，定位到具体行。</li>
</ul>
''' + B.code_block("把崩溃地址翻译成代码行", '''addr2line -e vmlinux.elf -f -i 0xffffffc009a3c4d0''') + '''
<aside class="note"><span class="note-tag">要点</span><div>调试内核的第一原则：<strong>先让它能复现，再让它能观察</strong>。复现不了的问题，看再多代码也没用。</div></aside>

<h2 id="sec-5">KR09.5 本章自测</h2>
<ul>
<li><code>nokaslr</code> 在调试时有什么作用？</li>
<li>ftrace 和 kprobe 各能看什么？</li>
<li>ARM64 上 kprobe 的参数在哪些寄存器？</li>
<li>崩溃后日志在哪？怎么把地址翻译成代码行？</li>
</ul>
''')

# ── KR10 ────────────────────────────────────────────────────────
CH["kr10-module.html"] = dict(
    no="KR10", title="内核模块：编写、加载与逆向",
    en=".ko 是内核的插件，也是最好的学习材料",
    body = '''
<p class="lead">内核模块（<code>.ko</code>）是内核功能的可加载单元。会写一个最简单的模块，就能理解内核代码怎么被加载、怎么导出符号、怎么被限制。</p>
''' + B.plain('''
<p>把内核模块想成“内核的插件”：它自己不能独立运行，必须被内核加载，加载后就和内核共享地址空间。所以模块里写错一行，整个系统就崩。</p>
<p>逆向一个厂商模块时，你看的是它在内核里做了什么；写一个自己的模块时，你是在用同样的规则和内核对话。</p>
''') + '''
<h2 id="sec-1">KR10.1 一个最小模块</h2>
''' + B.code_block("hello.c", '''#include <linux/module.h>
#include <linux/kernel.h>

static int __init hello_init(void)
{
    pr_info("hello: loaded\\n");
    return 0;
}

static void __exit hello_exit(void)
{
    pr_info("hello: unloaded\\n");
}

module_init(hello_init);
module_exit(hello_exit);
MODULE_LICENSE("GPL");
MODULE_AUTHOR("you");
MODULE_DESCRIPTION("minimal example");''') + '''
''' + B.code_block("Makefile（外部模块编译）", '''obj-m += hello.o
KDIR ?= /lib/modules/$(shell uname -r)/build

all:
	$(MAKE) -C $(KDIR) M=$(PWD) modules

clean:
	$(MAKE) -C $(KDIR) M=$(PWD) clean''') + '''
<h2 id="sec-2">KR10.2 加载与查看</h2>
''' + B.code_block("加载模块", '''sudo insmod hello.ko
lsmod | grep hello
dmesg | tail -5

# 查看模块信息
modinfo hello.ko

# 卸载
sudo rmmod hello''') + '''
<p>模块加载时内核会检查：签名（如果开启了模块签名强制）、版本魔数（<code>vermagic</code>）、以及依赖符号是否能解析。任何一项不对，<code>insmod</code> 就会失败并给出具体原因。</p>
<h2 id="sec-3">KR10.3 逆向一个厂商 .ko</h2>
<ol>
<li>用 <code>readelf -s</code> 看导出与导入符号，了解它依赖内核哪些接口；</li>
<li>用 <code>modinfo</code> 看作者、描述、参数（<code>parm=</code>）；</li>
<li>用 IDA/Ghidra 反编译，从 <code>init_module</code> 开始读；</li>
<li>关注它注册了什么：<code>file_operations</code>、<code>miscdevice</code>、<code>proc_create</code>、<code>kprobe</code>；</li>
<li>看它有没有修改内核数据结构（这往往是“隐藏”功能的所在）。</li>
</ol>
''' + B.code_block("看模块依赖的符号", '''readelf -s vendor.ko | grep UND | head -30
# 关注：printk、kallsyms_lookup_name、filp_open、register_kprobe 等''') + '''
<h2 id="sec-4">KR10.4 限制：为什么很多设备不让加载</h2>
<ul>
<li><strong>模块签名</strong>：<code>CONFIG_MODULE_SIG_FORCE</code> 打开时，只加载有正确签名的模块；</li>
<li><strong>SELinux</strong>：加载模块需要 <code>kernel_load_module</code> 权限；</li>
<li><strong>GKI</strong>：内核与模块 ABI 必须匹配，否则加载失败；</li>
<li><strong>只读分区</strong>：模块文件通常放在只读的 vendor 分区。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>写模块是理解内核最快的方式；读厂商模块是理解“设备到底在做什么”最快的方式。两者用的是同一套规则。</div></aside>

<h2 id="sec-5">KR10.5 本章自测</h2>
<ul>
<li><code>module_init</code> 和 <code>module_exit</code> 分别什么时候被调用？</li>
<li>模块加载失败时，怎么知道是签名问题还是符号问题？</li>
<li>反编译一个 <code>.ko</code>，第一步看哪里？</li>
<li>为什么很多 Android 设备禁止加载模块？</li>
</ul>
''')

# 文件顺序
ORDER = [
    ("kr01-image.html", "KR01", "内核镜像：boot.img、vmlinux 与设备树拆解"),
    ("kr02-symbols.html", "KR02", "符号、地址与 KASLR"),
    ("kr03-memory.html", "KR03", "内核内存原语：读、写与权限"),
    ("kr04-heap.html", "KR04", "内核堆布局：SLUB、缓存与跨缓存"),
    ("kr05-vuln.html", "KR05", "常见内核漏洞类型：越界、UAF 与类型混淆"),
    ("kr06-exploit.html", "KR06", "典型利用链：msg_msg 与 pipe_buffer"),
    ("kr07-privesc.html", "KR07", "提权落点与稳定化"),
    ("kr08-hardening.html", "KR08", "内核加固与对抗：PAC、BTI、CFI 与 seccomp"),
    ("kr09-debug.html", "KR09", "内核调试与追踪：QEMU、ftrace 与 kprobe"),
    ("kr10-module.html", "KR10", "内核模块：编写、加载与逆向"),
]

def build():
    for i, (fn, no, title) in enumerate(ORDER):
        prev = None if i == 0 else (ORDER[i - 1][0], "%s %s" % (ORDER[i - 1][1], ORDER[i - 1][2]))
        nxt = None if i == len(ORDER) - 1 else (ORDER[i + 1][0], "%s %s" % (ORDER[i + 1][1], ORDER[i + 1][2]))
        c = CH[fn]
        html_text = B.chapter_shell(no, c["title"], c["en"], c["body"], prev, nxt)
        B.write_chapter(fn, html_text)
    # 分部页
    cards = "\n".join(
        '<a class="card" href="../ch/%s"><span class="k" style="background:#2563eb">%s</span><h3>%s</h3><p>%s</p></a>'
        % (fn, no, title, SUB[fn]) for fn, no, title in ORDER)
    body = ('<article><div class="ch-head"><span class="ch-no">内核逆向</span><h1>第十部 · 内核逆向与漏洞利用</h1>'
            '<p class="ch-en">共 10 讲</p></div><p class="lead">从 boot.img 拆解到内核堆利用与加固对抗：'
            '看懂内核镜像、拿到符号地址、认识漏洞类型、走通一条完整利用链。</p><div class="cards">%s</div></article>' % cards)
    html_text = B.chapter_shell("KR", "第十部 · 内核逆向与漏洞利用", "共 10 讲", body, None, None)
    # 分部页不需要 pager 样式，直接写
    open(os.path.join(B.ROOT, "part", "10-kernel-re.html"), "w", encoding="utf-8").write(html_text)
    print("wrote part/10-kernel-re.html")

SUB = {
    "kr01-image.html": "boot.img 拆包、vmlinux 还原、设备树与加载地址",
    "kr02-symbols.html": "静态符号、kallsyms、KASLR 偏移计算与结构反推",
    "kr03-memory.html": "/dev/mem、/proc/kcore、越界对象与页表",
    "kr04-heap.html": "SLUB 分配规则、喷洞占触、常见可占位对象",
    "kr05-vuln.html": "越界、UAF、类型混淆、逻辑漏洞与补丁反推",
    "kr06-exploit.html": "msg_msg 越界读、pipe_buffer 写只读页",
    "kr07-privesc.html": "cred、modprobe_path、core_pattern、页表与函数指针",
    "kr08-hardening.html": "KASLR、KPTI、PAC、BTI、CFI、SMEP/SMAP 与 seccomp",
    "kr09-debug.html": "QEMU + gdb、ftrace、kprobe 与 panic 日志",
    "kr10-module.html": "最小模块、加载限制、厂商 .ko 逆向",
}

if __name__ == "__main__":
    build()
