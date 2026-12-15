import io, os

C = {}

C["kr01-image.html"] = """
<h2 id="deep-1">深入：把 boot.img 当成一个快递包裹来拆</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>boot.img 就是快递箱：箱盖上的<b>面单</b>（header）写着里面装了什么、各多大；箱子里塞了四样东西——<b>内核</b>（kernel）、<b>内存盘</b>（ramdisk）、<b>设备树</b>（dtb/dtbo）、以及少量<b>附加数据</b>。bootloader 拆箱时先看面单，再按面单上的尺寸和偏移把东西一个个取出来。</p>
<p>拆箱口诀：<b>先看 magic，再读尺寸，按页对齐往后切</b>。magic 是 <code>ANDROID!</code>，页大小通常是 2048 或 4096，每个块都按页向上取整，所以“算出来的偏移”和“看到的偏移”差几个字节是正常的。</p>
</div></aside>
<p>真正的内核文件是 ELF 格式的 <code>vmlinux</code>；手机上常见的 <code>Image</code> / <code>Image.gz</code> / <code>Image.lz4</code> 是扁平镜像或压缩镜像。拿到 <code>Image.gz</code> 不能直接丢给反汇编器，先 <code>gunzip</code> 得到 <code>Image</code>，再用 <code>llvm-objdump -D -b binary -m aarch64 Image</code> 才会看到真正的 ARM64 指令。</p>
<div class="code">
<div class="code-title">拆 boot.img（Python 思路）</div>
<pre><code>data = open("boot.img","rb").read()
assert data[0:8] == b"ANDROID!"
kernel_size = int.from_bytes(data[8:12], "little")
ramdisk_size = int.from_bytes(data[16:20], "little")
page = 4096                       # 老格式页大小，也可能是 2048
off = page                        # header 占一页
kernel = data[off:off+kernel_size]
off += (kernel_size + page - 1) // page * page
ramdisk = data[off:off+ramdisk_size]</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>含义</th><th>拆包时的用处</th></tr></thead><tbody>
<tr><td>magic</td><td><code>ANDROID!</code></td><td>确认这是 boot 镜像而不是随便一个文件</td></tr>
<tr><td>kernel_size</td><td>内核镜像字节数</td><td>切出 kernel 块，判断是否压缩（看头几个字节）</td></tr>
<tr><td>ramdisk_size</td><td>initrd 字节数</td><td>切出 ramdisk，解开后能看到 <code>init</code>、<code>fstab</code>、<code>sepolicy</code></td></tr>
<tr><td>header_version</td><td>0/1/2/3/4</td><td>v2 起多了 dtb，v3 起 header 占 4096 且带 bootconfig</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>同一台手机，<code>boot.img</code> 和 <code>vendor_boot.img</code> 都可能带 dtb/dtbo；只看 boot.img 找不到设备树，不代表它不存在，只是被搬到了 vendor_boot。反过来，把 <code>Image</code> 当 ELF 用 <code>readelf</code> 去读，只会得到“不是 ELF 文件”。</div></aside>
"""

C["kr02-symbols.html"] = """
<h2 id="deep-1">深入：KASLR 偏移是一把“一次性算出来”的钥匙</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把 vmlinux 想成一张<b>按固定比例画好的城市地图</b>，而手机开机时，市政工人会把整张地图平移一段距离再钉到墙上。地图上每条路的相对位置没变，但“门牌号”全变了。</p>
<p>KASLR 偏移就是那段平移距离。只要拿到<b>任意一个</b>运行时地址（泄露点），减去它在地图上的静态地址，平移量就算出来了，之后整张地图上任何一条路的门牌号都能推出来。</p>
</div></aside>
<p>所以内核逆向的固定动作只有三步：<b>找泄露</b> → <b>算偏移</b> → <b>查表得地址</b>。常见泄露点包括 <code>/proc/self/stat</code> 的老内核字段、某些驱动的日志、ioctl 回传的指针、以及 <code>/proc/kallsyms</code> 在 <code>kptr_restrict=0</code> 时的真实地址。拿到一个候选指针后先验证：内核地址在 ARM64 上通常落在 <code>0xffffff8000000000</code> 以上，且低 12 位对齐到 4 或 8。</p>
<div class="tbl"><table>
<thead><tr><th>现象</th><th>原因</th><th>对策</th></tr></thead><tbody>
<tr><td>偏移不是 2MB 的整数倍</td><td>算错基线，或指针不是内核代码段地址</td><td>换一个已知符号做基准，核对对齐</td></tr>
<tr><td>算出来的偏移每次开机都变</td><td>正常，KASLR 每次启动重新随机</td><td>在当次启动内完成计算，不要缓存跨重启</td></tr>
<tr><td>符号名在 kallsyms 里有，地址是 0</td><td><code>kptr_restrict</code> 清零了地址字段</td><td>符号名配合静态 vmlinux 反推顺序，或用泄露算偏移</td></tr>
<tr><td>符号对上了，反汇编是乱码</td><td>内核被压缩，或拿的是 ARM32 镜像</td><td>先解压，确认架构和位宽</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>偏移是一个<b>本次启动有效</b>的标量，不要写死在脚本里；正确的做法是运行时先算一次，再统一加在所有符号上。</div></aside>
"""

C["kr03-memory.html"] = """
<h2 id="deep-1">深入：用户态和内核态之间那道“复制墙”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>内核不能直接拿用户传进来的指针去解引用——那个指针可能是假的、可能是别的进程的、也可能指向内核自己的地址。<b>那道墙叫“校验 + 拷贝”</b>：先 <code>access_ok</code> 检查范围，再用 <code>copy_from_user</code> / <code>copy_to_user</code> 把数据真正搬过墙。</p>
<p>漏洞往往就出在“搬的时候没检查边界”：说好搬 64 字节，结果用户给了个长度字段是 4096，或者对象已经被释放了还在用，于是多搬的部分就变成了<b>越界读/写</b>。</p>
</div></aside>
<p>内核里看到地址时先分清三种：<b>用户虚拟地址</b>（低地址，<code>0x0000_xxxx</code> 开头）、<b>内核直接映射</b>（physmap，<code>0xffff_xxxx</code>）、<b>vmalloc 区</b>（同样高地址但映射不连续）。同一个物理页可能在 physmap 和 vmalloc 区各有一张“门牌”，所以“改了一处没生效”时，先想想是不是改到了另一张门牌。</p>
<div class="code">
<div class="code-title">典型 ioctl 的参数校验顺序</div>
<pre><code>if (copy_from_user(&amp;req, arg, sizeof(req)))
    return -EFAULT;
if (req.len &gt; MAX_LEN)          /* 长度校验必须在分配之前 */
    return -EINVAL;
buf = kmalloc(req.len, GFP_KERNEL);
if (!buf) return -ENOMEM;
if (copy_to_user(arg, buf, req.len)) { kfree(buf); return -EFAULT; }
kfree(buf);</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>用 <code>kfree</code> 之后指针还在，如果后面又读它一次，就是典型的 use-after-free 入口；能写内存不代表能提权，还得看目标页是否只读、是否受完整性校验保护。</div></aside>
"""

C["kr04-heap.html"] = """
<h2 id="deep-1">深入：SLUB 分配器像一排“按尺寸分格的储物柜”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>内核堆不是一个大仓库，而是一排<b>按格子大小分好的储物柜</b>：你要 64 字节，就去 <code>kmalloc-64</code> 那组柜子；要 192 字节，就去 <code>kmalloc-192</code>。同一组柜子里的格子<b>紧挨着</b>，这就是为什么“越界写 16 字节”能改到旁边那个对象。</p>
<p>每个格子（slab）上还有一条<b>空闲链表</b>，指向下一个空格。如果这个链表指针被改写，下次分配就会把对象放到你指定的地址——这就是“堆利用”的经典入口。</p>
</div></aside>
<p>堆风水（heap grooming）的思路就是控制“谁挨着谁”：先分配一批对象占位，再释放中间几个制造空洞，然后让目标对象落进空洞里。常见可被利用的对象包括 <code>msg_msg</code>、<code>pipe_buffer</code>、<code>seq_operations</code>、<code>tty_struct</code>，它们的共同点是<b>包含函数指针</b>，改掉就能劫持执行流。</p>
<div class="tbl"><table>
<thead><tr><th>动作</th><th>目的</th><th>观察点</th></tr></thead><tbody>
<tr><td>批量分配同尺寸对象</td><td>把某个 slab 页占满</td><td><code>/proc/slabinfo</code> 的 active_objs 变化</td></tr>
<tr><td>释放中间几个</td><td>制造空洞</td><td>空洞数 = 目标对象需要的位置数</td></tr>
<tr><td>触发目标分配</td><td>让目标落进空洞</td><td>用泄露验证相邻对象内容</td></tr>
<tr><td>越界或 UAF 改写</td><td>覆盖函数指针/长度字段</td><td>控制流是否跳到你指定的地址</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>内核开了 <code>CONFIG_SLAB_FREELIST_HARDENED</code> 后，空闲链表指针会被混淆编码；直接写原始地址会让分配器检测到异常并崩溃，需要按混淆规则构造。</div></aside>
"""

C["kr05-vuln.html"] = """
<h2 id="deep-1">深入：漏洞不是“猜”出来的，是“比”出来的</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>找内核漏洞最实在的办法是<b>拿修补后的代码和修补前的代码对着看</b>：安全补丁通常只改了几行——加一个边界检查、加一个引用计数、把一个 <code>kfree</code> 挪到后面。这几行“差异”就是漏洞的<b>坐标</b>。</p>
<p>另一种办法是让机器自己去撞：syzkaller 之类的模糊测试器不停构造奇怪的系统调用参数，撞出崩溃后再看崩溃点。前者靠耐心，后者靠算力。</p>
</div></aside>
<p>拿到一个崩溃现场后，先判断三件事：<b>能不能控制输入</b>（参数是否来自用户）、<b>能不能重复触发</b>（是否稳定复现）、<b>影响面是什么</b>（只崩当前进程，还是整机 panic）。只有稳定且可控的那类才值得继续做利用。</p>
<div class="tbl"><table>
<thead><tr><th>漏洞类型</th><th>典型特征</th><th>利用切入点</th></tr></thead><tbody>
<tr><td>UAF（释放后使用）</td><td>对象已 <code>kfree</code> 但仍被引用</td><td>用同尺寸对象占位，改函数指针</td></tr>
<tr><td>越界写 OOB</td><td>长度字段没校验，写超缓冲区</td><td>改相邻对象的字段</td></tr>
<tr><td>类型混淆</td><td>同一块内存被当成两种结构体用</td><td>伪造虚表/函数指针</td></tr>
<tr><td>竞态</td><td>多线程同时进临界区</td><td>用 <code>userfaultfd</code> 或 <code>FUSE</code> 拉长窗口</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>补丁差分时注意版本：同一个 CVE 在不同内核版本里修复形式可能不同，先确认目标设备的内核版本和厂商补丁状态。</div></aside>
"""

C["kr06-exploit.html"] = """
<h2 id="deep-1">深入：从“能读写”到“拿到 root”，中间还差三跳</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>第一跳：<b>找到当前进程的身份证</b>（<code>task_struct</code> → <code>cred</code>）。第二跳：<b>改身份证</b>（把 uid 改成 0，或者直接指向内核自带的 <code>init_cred</code>）。第三跳：<b>让改动生效且不被发现</b>（确认权限真的变了、SELinux 状态、不要触发崩溃）。</p>
<p>很多新手卡在第一跳：拿到了任意读写，却不知道自己的 cred 在哪。其实 <code>current</code> 在当前栈指针里，靠 <code>SP_EL0</code> 或 <code>thread_info</code> 就能找到。</p>
</div></aside>
<p>提权后还有一层：<b>SELinux 的 enforcing 状态</b>。就算 uid 变成 0，如果 SELinux 还在 enforcing，你的进程仍然受 domain 约束。所以完整链路通常是：改 cred → 关 enforcing 或换 domain → 验证 <code>getuid()==0</code> 且能读受保护文件。</p>
<div class="code">
<div class="code-title">提权后自检清单</div>
<pre><code>id                       # 看 uid/gid 是否真的变了
cat /proc/self/attr/current   # 看 SELinux domain
getenforce               # 是否仍是 Enforcing
ls -l /data/adb          # 用一个实际受保护路径验证
dmesg | tail             # 看有没有报错/告警</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>改 cred 时常见错误是只改 <code>cred</code> 里的 uid 却忘了 <code>real_cred</code>；只改了一个指针，另一些路径仍然按旧值判断。两个字段都要一致地指向目标 cred。</div></aside>
"""

C["kr07-privesc.html"] = """
<h2 id="deep-1">深入：init_cred 是内核里“现成的 root 身份证”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>内核启动时给自己准备了一张<b>永远有效的 root 身份证</b>，叫 <code>init_cred</code>。与其自己造一张（要填一堆字段、还要骗过各种检查），不如直接把自己的 cred 指针指过去——省事又不容易出错。</p>
<p>另一条老路是调用 <code>commit_creds(prepare_kernel_creds(0))</code>：现场造一张 uid=0 的新身份证再换上。前者是“改指针”，后者是“调函数”，前者更隐蔽，后者更依赖能调用内核函数。</p>
</div></aside>
<p>注意 ARM64 上还有 <b>PAN/UAO</b> 和 <b>KPTI</b> 等机制：从内核态访问用户态内存可能被拦，返回用户态前还要正确恢复 <code>SP_EL0</code>、<code>ELR_EL1</code>、<code>SPSR_EL1</code>。如果用的是“调内核函数”那条路，通常通过 <code>modprobe_path</code> 或 <code>core_pattern</code> 这类“写一个路径，等内核帮你执行”的方式绕开返回用户态的问题。</p>
<div class="tbl"><table>
<thead><tr><th>手法</th><th>做法</th><th>适用前提</th></tr></thead><tbody>
<tr><td>改 cred 指针</td><td>把 <code>current->cred</code> 指向 <code>init_cred</code></td><td>有任意写 + 知道符号地址</td></tr>
<tr><td>调 commit_creds</td><td>执行内核函数完成提权</td><td>能劫持控制流且能构造参数</td></tr>
<tr><td>改 modprobe_path</td><td>让内核执行你的脚本</td><td>能写内核数据，且触发路径存在</td></tr>
<tr><td>namespace 逃逸</td><td>从容器/沙箱里跑出去</td><td>目标环境本身有命名空间隔离</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>提权不是终点：SELinux 的 domain 与 <code>cred</code> 是两套东西，uid=0 只解决前者的一半问题。</div></aside>
"""

C["kr08-hardening.html"] = """
<h2 id="deep-1">深入：现代内核的“防弹衣”一件件穿上</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>内核加固像给房子装防盗门：<b>KASLR</b> 是让小偷不知道门牌号，<b>CFI</b> 是给每个电话装来电校验（只能打给合法的号码），<b>SCS</b> 是给返回地址装保险丝，<b>init_on_alloc</b> 是每次分配前把柜子擦干净。</p>
<p>它们不会让漏洞消失，但会让“利用”的每一步都变难：地址猜不到、函数指针不能乱改、返回地址被校验、内存里的残留数据被清零。</p>
</div></aside>
<p>看设备的安全状态时，优先查内核配置 <code>/proc/config.gz</code>（或 <code>zcat</code>）里的几个开关：<code>CONFIG_RANDOMIZE_BASE</code>、<code>CONFIG_ARM64_PTR_AUTH</code>、<code>CONFIG_CFI_CLANG</code>、<code>CONFIG_INIT_ON_ALLOC_DEFAULT_ON</code>、<code>CONFIG_SLAB_FREELIST_HARDENED</code>。再看 SELinux 是否 enforcing、dm-verity 是否开启、bootloader 是否锁定。</p>
<div class="tbl"><table>
<thead><tr><th>机制</th><th>挡住什么</th><th>可能的绕法</th></tr></thead><tbody>
<tr><td>KASLR</td><td>静态地址直接可用</td><td>信息泄露算偏移</td></tr>
<tr><td>PAN/UAO</td><td>内核直接访问用户内存</td><td>改用内核自身的内存</td></tr>
<tr><td>CFI</td><td>任意函数指针调用</td><td>找合法的函数做“跳板”</td></tr>
<tr><td>SCS</td><td>栈上返回地址被覆盖</td><td>改数据而不是改返回地址</td></tr>
<tr><td>dm-verity</td><td>系统分区被改</td><td>改内存里的判断，而不是改磁盘</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>加固项是“配置 + 编译 + 运行时”三者共同作用的结果，只看配置文件里有没有某个 CONFIG，不代表它真的在生效。</div></aside>
"""

C["kr09-debug.html"] = """
<h2 id="deep-1">深入：内核调试的三种“看”法</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p><b>打印</b>是最朴素的办法（<code>printk</code> / <code>dmesg</code>），像在代码里插路牌；<b>追踪</b>是不改代码就能看（<code>ftrace</code>、<code>kprobe</code>、eBPF），像在路口装摄像头；<b>断点</b>是让程序停下来慢慢看（kgdb、QEMU + gdb），像把车拦下来检查。</p>
<p>设备上通常只有前两种可用；第三种一般要在 QEMU 里跑内核，或者用支持 kgdb 的调试版本。</p>
</div></aside>
<p>崩溃现场最值钱的是 <b>调用栈和寄存器</b>。如果设备开了 pstore/ramoops，重启后 <code>/sys/fs/pstore</code> 里还能找到上一次的日志；否则只能靠串口（UART）或者提前把 <code>panic_on_oops</code> 关掉、让进程崩而系统不崩。</p>
<div class="code">
<div class="code-title">常用调试入口</div>
<pre><code>dmesg -w                       # 实时看内核日志
echo 1 &gt; /proc/sys/kernel/panic_on_oops
cat /sys/kernel/debug/tracing/available_filter_functions | head
echo function &gt; /sys/kernel/debug/tracing/current_tracer
cat /sys/kernel/debug/tracing/trace_pipe
cat /proc/kallsyms | grep -m5 " T "</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>调试开关本身会改变时序，竞态类问题一开调试就“消失”；这时需要保留原始时序，用低开销的追踪手段，或者改成压测放大窗口。</div></aside>
"""

C["kr10-module.html"] = """
<h2 id="deep-1">深入：内核模块是一段“插进内核里的代码”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>普通程序是独立运行的进程；内核模块没有自己的地址空间，它加载后<b>直接成为内核的一部分</b>，能调用内核函数、读写内核数据。所以它的编译产物要和内核“严丝合缝”：版本号、符号、编译选项都得对得上。</p>
<p>KPM（Kernel Patch Module）是这条路上的另一种形态：它不依赖标准 <code>insmod</code>，而是通过一段引导代码把自己挂进内核，常见于对模块加载有限制的设备。</p>
</div></aside>
<p>模块能不能加载，取决于三关：<b>签名</b>（是否被内核信任）、<b>vermagic</b>（版本与配置字符串是否匹配）、<b>SELinux</b>（加载进程的 domain 是否被允许）。任何一关不过，<code>insmod</code> 都会返回错误码；先从 <code>dmesg</code> 里找原因，比反复改代码有效得多。</p>
<div class="tbl"><table>
<thead><tr><th>错误现象</th><th>常见原因</th><th>检查点</th></tr></thead><tbody>
<tr><td>Invalid module format</td><td>vermagic 不匹配</td><td><code>modinfo</code> 与 <code>uname -r</code> 对比</td></tr>
<tr><td>Operation not permitted</td><td>SELinux 或签名校验</td><td><code>dmesg</code> 中的 avc denied</td></tr>
<tr><td>Unknown symbol</td><td>目标符号未导出</td><td><code>/proc/kallsyms</code> 里符号类型</td></tr>
<tr><td>加载成功但没效果</td><td>入口函数没被调用</td><td>加 <code>printk</code> 确认执行路径</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>内核模块里的任何崩溃都是整机崩溃，没有“进程级容错”。改动前先想好怎么恢复（重启、备用启动槽、可回滚的镜像）。</div></aside>
"""

C["r01-aosp.html"] = """
<h2 id="deep-1">深入：AOSP 是一棵“用清单管理的大树”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>AOSP 源码不是一个仓库，而是<b>几百个 Git 仓库</b>，靠一份叫 <code>manifest</code> 的清单串起来。<code>repo init</code> 就是“按清单拉取”，<code>repo sync</code> 是“把清单里所有仓库同步到指定分支”。</p>
<p>编译时先 <code>source build/envsetup.sh</code>（把一堆构建命令加载进当前 shell），再 <code>lunch</code> 选一个产品组合，最后 <code>m</code> 开始编。产物统一落在 <code>out/</code> 下。</p>
</div></aside>
<p>理解目录结构能少走很多弯路：<code>frameworks/</code> 是 Java 框架，<code>system/</code> 是核心原生服务（init、logd、servicemanager），<code>hardware/</code> 是 HAL 接口，<code>device/</code> 是厂商设备配置，<code>vendor/</code> 是厂商私有代码，<code>build/</code> 是构建系统本身。找某个系统服务在哪，先看它属于哪一层。</p>
<div class="code">
<div class="code-title">标准起手式</div>
<pre><code>repo init -u https://android.googlesource.com/platform/manifest -b android-14.0.0_r1
repo sync -c -j8
source build/envsetup.sh
lunch aosp_arm64-userdebug
m -j8                      # 全量编译
m bootimage                # 只编 boot.img</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div><code>lunch</code> 选的组合决定了输出目录和编译宏；同一份源码切 <code>lunch</code> 后不要复用旧的 <code>out/</code>，否则会出现莫名其妙的“找不到符号”。</div></aside>
"""

C["r02-device.html"] = """
<h2 id="deep-1">深入：设备配置就是“告诉构建系统这台机器长什么样”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>同一套 AOSP 能跑在不同手机上，靠的是 <code>device/&lt;厂商&gt;/&lt;机型&gt;/</code> 这一目录：里面写着<b>用什么芯片、有哪些分区、装哪些包、内核怎么编</b>。可以把它想成一张“装机单”。</p>
<p>装机单里最关键的两个文件是 <code>BoardConfig.mk</code>（板级配置：分区、内核、AB 槽位）和 <code>device.mk</code>（产品配置：装哪些模块、拷哪些文件）。</p>
</div></aside>
<p>设备树（DTS/DTB）描述的是<b>硬件拓扑</b>：内存地址、中断号、GPIO、I2C 设备。它和 AOSP 的设备配置是两套东西——前者给内核看，后者给构建系统看。排查“某个外设不工作”时，先确认设备树里节点是否存在、状态是否是 <code>okay</code>。</p>
<div class="tbl"><table>
<thead><tr><th>文件</th><th>作用</th><th>常见改动</th></tr></thead><tbody>
<tr><td>BoardConfig.mk</td><td>板级：分区表、内核、AB 支持</td><td>改分区大小、内核路径、sepolicy 目录</td></tr>
<tr><td>device.mk</td><td>产品：模块与文件清单</td><td>增删 APK、加权限、加 overlay</td></tr>
<tr><td>fstab</td><td>挂载表</td><td>分区名、挂载点、挂载选项</td></tr>
<tr><td>*.dts / dtbo</td><td>硬件拓扑</td><td>外设节点、引脚复用</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>分区名在 fstab、分区表和 fastboot 命令里必须完全一致；大小写或 <code>_a</code> 后缀写错，表现往往是“刷机成功但开机卡在 logo”。</div></aside>
"""

C["r03-soong.html"] = """
<h2 id="deep-1">深入：Soong 是“把蓝图翻译成施工单”的翻译官</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>以前写 Android 构建用 <code>Android.mk</code>（Make 语法，灵活但慢）；现在用 <code>Android.bp</code>（声明式，快而清晰）。<b>Soong</b> 读 <code>Android.bp</code>，把它翻译成 Ninja 文件，再由 Ninja 真正去执行编译。</p>
<p>所以排查构建问题时先分清层次：<code>Android.bp</code> 写错 → Soong 报错；依赖图没问题但编译命令失败 → 去 Ninja 或编译器输出里找。</p>
</div></aside>
<p>一个模块通常由 <code>cc_library_shared</code>（动态库）、<code>cc_binary</code>（可执行文件）、<code>android_app</code>（APK）、<code>java_library</code>（Java 库）等类型声明，属性里写源文件、头文件路径、依赖和编译选项。依赖关系由 <code>static_libs</code> / <code>shared_libs</code> / <code>libs</code> 表达，写错会导致链接期才报错。</p>
<div class="code">
<div class="code-title">最小 Android.bp 示例</div>
<pre><code>cc_binary {
    name: "hello",
    srcs: ["hello.c"],
    shared_libs: ["liblog"],
    cflags: ["-Wall", "-O2"],
}</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>Soong 不允许变量和条件分支（除非用 <code>soong_config</code> 之类机制），不要指望把 Makefile 的写法照搬过去；复杂逻辑要拆成多个模块或改用 <code>genrule</code>。</div></aside>
"""

C["r04-kernel.html"] = """
<h2 id="deep-1">深入：GKI 与 KMI——内核和厂商代码的“接口合同”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>Google 把内核分成两半：<b>GKI</b>（通用内核镜像，Google 维护）和<b>厂商模块</b>（驱动等，厂商维护）。两者之间靠一份<b>符号与结构体布局的合同</b>——KMI（Kernel Module Interface）来对接。</p>
<p>合同一旦定了，厂商模块就能在 GKI 升级后继续用；反过来，如果你改动了被合同覆盖的符号或结构体，模块加载就会失败。这就是为什么内核改动要格外小心“ABI 稳定”。</p>
</div></aside>
<p>编译内核时最关键的是 <code>defconfig</code>（决定开哪些功能）和 <code>KERNEL_IMAGE</code> 路径（决定产物放到哪）。产物通常是 <code>arch/arm64/boot/Image</code> 或 <code>Image.gz</code>，再由构建系统打包进 <code>boot.img</code> / <code>vendor_boot.img</code>。</p>
<div class="tbl"><table>
<thead><tr><th>概念</th><th>含义</th><th>出问题时表现</th></tr></thead><tbody>
<tr><td>GKI</td><td>Google 提供的通用内核</td><td>厂商驱动不匹配，模块加载失败</td></tr>
<tr><td>KMI</td><td>内核模块接口的稳定性约定</td><td>升级内核后驱动崩溃</td></tr>
<tr><td>defconfig</td><td>内核功能开关集合</td><td>功能缺失或驱动不生效</td></tr>
<tr><td>模块签名</td><td>内核是否信任该模块</td><td><code>insmod</code> 被拒绝</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>改内核前先备份能启动的 <code>boot.img</code>；内核一崩就是黑屏/重启循环，没有“退回上一版进程”的说法。</div></aside>
"""

C["r05-avb.html"] = """
<h2 id="deep-1">深入：AVB 是一串“哈希的哈希”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>系统分区很大，不可能每读一次就整体校验一次。AVB 的做法是：把分区按块做哈希，再把哈希再哈希，最后形成一棵<b>哈希树</b>，树根写进 <code>vbmeta</code> 并签名。</p>
<p>开机时 bootloader 只验 <code>vbmeta</code> 的签名；运行时 <code>dm-verity</code> 按需校验每个块。这样一来，改任何一个块都会对不上，而且不用每次全量扫一遍。</p>
</div></aside>
<p><code>vbmeta</code> 里除了哈希，还记录着各个分区的描述符（大小、盐值、算法）。所以刷机时改了 <code>boot</code> 或 <code>system</code> 却没有同步更新 <code>vbmeta</code>，开机就会红字警告或直接拒绝启动。</p>
<div class="tbl"><table>
<thead><tr><th>文件/分区</th><th>作用</th><th>改动的后果</th></tr></thead><tbody>
<tr><td>vbmeta.img</td><td>存哈希与签名</td><td>签名不匹配 → 启动失败</td></tr>
<tr><td>vbmeta_system.img</td><td>system 相关的哈希</td><td>同上</td></tr>
<tr><td>dm-verity</td><td>运行时块校验</td><td>被改块 → 读取报错</td></tr>
<tr><td>AVB 公钥</td><td>bootloader 信任的根</td><td>用自定义密钥需先解锁</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div><code>fastboot --disable-verity</code> 只是改了 vbmeta 里的标志位，不代表签名问题解决了；签名不匹配时，仍然需要正确的 vbmeta 或解锁状态。</div></aside>
"""

C["r06-partitions.html"] = """
<h2 id="deep-1">深入：A/B 与 super——两种“腾挪空间”的思路</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p><b>A/B 槽位</b>是准备两套一模一样的系统：在 A 上正常用，在 B 上偷偷更新，更新完切换过去。更新失败就切回 A，不会变砖。代价是分区空间翻倍。</p>
<p><b>super 动态分区</b>是把 system、vendor、product 等放进一个大容器，按需切成逻辑分区。好处是不用给每个分区预留固定空间，升级时还能调整大小。</p>
</div></aside>
<p>查看分区现状最直接的是 <code>lsblk</code>、<code>/proc/partitions</code> 和 <code>fastboot getvar all</code>。看到 <code>system_a</code>、<code>system_b</code> 就说明是 A/B；看到 <code>super</code> 就说明用了动态分区，需要 <code>lpdump</code> 或 <code>fastboot</code> 查看逻辑分区。</p>
<div class="code">
<div class="code-title">查看分区布局</div>
<pre><code>fastboot getvar current-slot
fastboot getvar all 2&gt;&amp;1 | grep -i "partition-size"
adb shell lsblk
adb shell lpdump 2&gt;/dev/null | head -40</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>刷 A/B 设备时忘记指定槽位，<code>fastboot flash boot boot.img</code> 可能刷到非活动槽，导致“刷了但没变”；用 <code>--slot all</code> 或先确认 <code>current-slot</code>。</div></aside>
"""

C["r07-custom.html"] = """
<h2 id="deep-1">深入：定制 ROM 的改动应该“长在树上”，而不是手改产物</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>直接解包 <code>system.img</code>、塞进去一个 APK、再重新打包，是“改成品”；在源码里加一个模块、写一条产品配置、重新编译，是“改配方”。前者快但不可重复，后者慢但可复现。</p>
<p>正规做法是把改动拆成四类：<b>加文件</b>（<code>PRODUCT_PACKAGES</code>）、<b>改默认值</b>（overlay 或配置资源）、<b>加权限</b>（sepolicy 与 <code>privapp-permissions</code>）、<b>改行为</b>（改源码或打补丁）。</p>
</div></aside>
<p>替换系统 APK 时，最容易忽略的是<b>签名</b>和<b>权限白名单</b>：系统应用通常用平台签名，换成自己的签名会导致权限被拒；特权应用还需要在 <code>etc/permissions/</code> 里声明允许的权限，否则会被 <code>PackageManager</code> 拒绝。</p>
<div class="tbl"><table>
<thead><tr><th>改动</th><th>放哪里</th><th>验证方式</th></tr></thead><tbody>
<tr><td>新增 APK</td><td><code>device.mk</code> 的 <code>PRODUCT_PACKAGES</code></td><td>编译后确认 <code>out/.../system/app</code> 有产物</td></tr>
<tr><td>默认设置</td><td><code>overlay/</code> 或 <code>PRODUCT_PROPERTY_OVERRIDES</code></td><td>刷机后读 <code>getprop</code></td></tr>
<tr><td>权限</td><td><code>privapp-permissions-*.xml</code></td><td><code>logcat</code> 看是否报权限拒绝</td></tr>
<tr><td>sepolicy</td><td><code>device/.../sepolicy/</code></td><td><code>audit2allow</code> 确认规则</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>定制改动要能“一键复现”：把补丁和配置都留在源码树里，而不是只留一份改过的镜像。</div></aside>
"""

C["r08-selinux.html"] = """
<h2 id="deep-1">深入：SELinux 管的是“谁对什么做什么”，不是“你是几号用户”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>传统权限看 uid：root 什么都能干。SELinux 换了个思路：给<b>进程</b>贴标签（domain），给<b>文件</b>贴标签（type），然后规定“哪个 domain 对哪个 type 能做哪种操作”。规则没写，就默认拒绝。</p>
<p>所以一个 root 进程如果 domain 是 <code>shell</code>，它读某个文件被拒绝，很正常——这不是权限不够，而是<b>规则里没允许</b>。</p>
</div></aside>
<p>排查拒绝先看 <code>dmesg</code> 或 <code>logcat</code> 里的 <code>avc: denied</code> 行，它会给出 source、target、class 和权限四要素。用 <code>audit2allow</code> 可以把这类日志转成规则草稿，但草稿要人工收紧——不要直接放行整类操作。</p>
<div class="code">
<div class="code-title">从拒绝日志到规则</div>
<pre><code># 1) 看拒绝日志
adb shell dmesg | grep "avc: denied"
# 2) 生成草稿（在主机侧）
adb shell dmesg | audit2allow
# 3) 典型拒绝长这样：
# avc: denied { read } for comm="myapp" scontext=u:r:myapp:s0 \
#     tcontext=u:object_r:system_file:s0 tclass=file</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>概念</th><th>含义</th><th>常见文件</th></tr></thead><tbody>
<tr><td>domain</td><td>进程的标签</td><td><code>*.te</code> 里的 <code>type myapp, domain;</code></td></tr>
<tr><td>type</td><td>文件/资源的标签</td><td><code>file_contexts</code></td></tr>
<tr><td>allow 规则</td><td>允许的操作</td><td><code>allow myapp system_file:file read;</code></td></tr>
<tr><td>enforcing</td><td>拒绝时是否真的拦截</td><td><code>getenforce</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div><code>setenforce 0</code> 只是临时关闭，重启即恢复；而且 Android 上不少设备不允许直接从 shell 改这个值。</div></aside>
"""

C["r09-ota.html"] = """
<h2 id="deep-1">深入：OTA 包是一个“带着说明书的压缩包”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>OTA 包（<code>payload.bin</code>）里装的不是完整镜像，而是一串<b>操作指令</b>：把某块数据放到某分区的某个偏移。全量包就是“把整个分区重写一遍”，增量包则只写“差异部分”。</p>
<p>手机上负责执行这些指令的是 <code>update_engine</code>：它一边读 <code>payload.bin</code>，一边按指令写分区，同时校验哈希。A/B 设备会把新系统写到非活动槽，写完后切换槽位重启。</p>
</div></aside>
<p>自己做 OTA 时，最关键的是<b>签名</b>和<b>元数据</b>：包必须用设备信任的密钥签名，<code>payload.bin</code> 的属性（版本、分区大小）要和当前系统对得上。增量包还依赖“旧版本的精确内容”，旧镜像差一个字节，增量就可能应用失败。</p>
<div class="tbl"><table>
<thead><tr><th>文件</th><th>作用</th><th>排错方向</th></tr></thead><tbody>
<tr><td>payload.bin</td><td>分区更新指令与数据</td><td>用 <code>payload_dumper</code> 解出来验证</td></tr>
<tr><td>payload_properties.txt</td><td>哈希与大小</td><td>与包内容核对</td></tr>
<tr><td>META-INF/</td><td>签名与更新脚本</td><td>签名是否被设备信任</td></tr>
<tr><td>metadata</td><td>设备信息、时间戳</td><td>是否与目标机型匹配</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>增量 OTA 失败后设备可能停在旧槽位，看起来“什么都没发生”；先查 <code>logcat -b all | grep update_engine</code> 找失败原因。</div></aside>
"""

C["r10-porting.html"] = """
<h2 id="deep-1">深入：移植一台新设备，本质是“凑齐三份说明书”</h2>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>要把 AOSP 跑在一台新手机上，需要三份东西：<b>内核与设备树</b>（告诉系统硬件怎么驱动）、<b>厂商二进制与 HAL</b>（厂商闭源驱动，给硬件“翻译”）、<b>设备配置</b>（告诉构建系统这台机器叫什么、怎么装）。</p>
<p>缺任何一份都不行：缺设备树，外设全不工作；缺 HAL，相机/音频/传感器这些模块起不来；缺设备配置，编出来的包根本装不进这台机器。</p>
</div></aside>
<p>实际工作中最常见的是“从一台相似设备抄配置”：先让系统能启动（哪怕外设都不工作），再逐个把驱动和 HAL 补齐。顺序上优先保证 <b>能进系统、能 adb、能看 logcat</b>，然后才去修相机和传感器。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>目标</th><th>关键动作</th></tr></thead><tbody>
<tr><td>启动</td><td>能进系统</td><td>内核 + dtb + fstab 正确</td></tr>
<tr><td>连通</td><td>能 adb/logcat</td><td>init 启动、adbd 起来</td></tr>
<tr><td>显示</td><td>屏幕亮</td><td>framebuffer/GPU 驱动</td></tr>
<tr><td>外设</td><td>相机、音频、传感器</td><td>补齐 HAL 与权限</td></tr>
<tr><td>稳定</td><td>能日常使用</td><td>修休眠、温控、电源管理</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>移植过程中“能启动”和“能用”差得很远；每加一个组件都要能回退，保持一个可启动的最小版本作为基线。</div></aside>
"""

base = "ch"
for fn, html in C.items():
    p = os.path.join(base, fn)
    s = io.open(p, encoding="utf-8").read()
    if 'id="deep-1"' in s:
        print("skip", fn); continue
    i = s.rindex('<h2 id="sec-')
    s = s[:i] + html.strip() + "\n\n" + s[i:]
    io.open(p, "w", encoding="utf-8").write(s)
    print("ok", fn)
