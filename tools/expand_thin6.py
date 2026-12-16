# -*- coding: utf-8 -*-
"""四节章节扩写第三批：KR09 / KR10 / KR07 / KR05。"""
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


KR09 = r"""
<h2 id="sec-5">KR09.5 ftrace 进阶：function_graph、按进程过滤与 trace-cmd</h2>
<p><code>function</code> 只能告诉你“进了哪个函数”，<code>function_graph</code> 还能画出调用层级和耗时。但它开销也大，只适合短时间、窄范围的追踪。</p>
<div class="code">
<div class="code-title">画一张函数调用图</div>
<pre><code>cd /sys/kernel/debug/tracing
echo 0 &gt; tracing_on
echo function_graph &gt; current_tracer
echo &lt;pid&gt; &gt; set_ftrace_pid        # 只追这个进程
echo 1 &gt; tracing_on
# 触发一次操作后
echo 0 &gt; tracing_on
cat trace | head -60
# 或者用 trace-cmd 录一段
trace-cmd record -p function_graph -P &lt;pid&gt; -- sleep 2
trace-cmd report | head -50</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>接口（tracing 目录下）</th><th>作用</th></tr></thead><tbody>
<tr><td><code>current_tracer</code></td><td>选择追踪器：<code>function</code> / <code>function_graph</code> / <code>nop</code></td></tr>
<tr><td><code>set_ftrace_filter</code></td><td>只追踪指定函数（名字列表）</td></tr>
<tr><td><code>set_ftrace_pid</code></td><td>只追踪指定进程，避免全系统噪音</td></tr>
<tr><td><code>set_graph_function</code></td><td>只画某个函数往下的调用图</td></tr>
<tr><td><code>trace_pipe</code></td><td>实时流式读取，适合边触发边看</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>开 <code>function_graph</code> 前后记得 <code>echo 0 &gt; tracing_on</code>，否则 ring buffer 很快被刷满、旧记录被覆盖。追踪完把 <code>current_tracer</code> 切回 <code>nop</code>，别让调试开销留在设备上。</div></aside>

<h2 id="sec-6">KR09.6 kprobe 与 eBPF：打印参数、返回值与调用栈</h2>
<p>kprobe 的写法有固定语法：<code>p:事件名 函数 字段=%寄存器 ...</code>，返回点用 <code>r:</code>。ARM64 上参数寄存器是 <code>x0–x7</code>，别照抄 x86 的 <code>di/si</code>。</p>
<div class="code">
<div class="code-title">ARM64 下的 kprobe：入口 + 返回</div>
<pre><code>cd /sys/kernel/debug/tracing
# 入口：打印 dfd、filename 字符串、flags
echo 'p:myopen do_sys_openat2 dfd=%x0 filename=+0(%x1):string flags=%x2' &gt; kprobe_events
# 返回：打印返回值
echo 'r:myopen_ret do_sys_openat2 ret=$retval' &gt;&gt; kprobe_events
echo 1 &gt; events/kprobes/myopen/enable
echo 1 &gt; events/kprobes/myopen_ret/enable
cat trace_pipe</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>写法</th><th>含义</th></tr></thead><tbody>
<tr><td><code>%x0</code> / <code>%di</code></td><td>取寄存器值（ARM64 用 x0–x7，x86 用 di/si）</td></tr>
<tr><td><code>+0(%x1):string</code></td><td>把 x1 当指针解引用，按字符串打印</td></tr>
<tr><td><code>$retval</code></td><td>kretprobe 里的返回值</td></tr>
<tr><td><code>p:name func ...</code></td><td>函数入口打点</td></tr>
<tr><td><code>r:name func ...</code></td><td>函数返回打点</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">bpftrace 一行看参数与调用栈</div>
<pre><code>bpftrace -e 'kprobe:do_sys_openat2 { printf("%s %s\n", comm, str(reg("x1"))); }'
bpftrace -e 'kretprobe:do_sys_openat2 { @ret[comm] = count(); }'</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>设备上不一定有 bpftrace 或 eBPF 支持，先确认内核配置（<code>CONFIG_BPF</code>、<code>CONFIG_BPF_SYSCALL</code>、是否开了 <code>kernel.unprivileged_bpf_disabled</code>）。没有的话退回 kprobe_events，同样能看参数与返回值。</div></aside>

<h2 id="sec-7">KR09.7 从崩溃打印到源码行：一整条流水线</h2>
<p>panic 时内核会打印 PC、LR、各寄存器和调用栈。把这些地址变成“函数名 + 行号”，是调试的最后一步，也是最有成就感的一步。</p>
<div class="code">
<div class="code-title">把运行时地址翻译回源码</div>
<pre><code># 1) 从 dmesg 或串口抓崩溃现场
adb shell "dmesg | tail -80"
# 2) 若有 KASLR：用 KR02 的方法算出 slide，runtime - slide = static
# 3) 翻译 PC 到函数与行号
addr2line -e vmlinux -f -i 0x&lt;static_pc&gt;
# 4) 反汇编出错指令附近，对照源码
llvm-objdump -d --start-address=0x... --stop-address=0x... vmlinux</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>打印里的字段</th><th>含义</th></tr></thead><tbody>
<tr><td><code>PC</code></td><td>出错指令的地址</td></tr>
<tr><td><code>LR</code></td><td>返回地址，即调用者的下一条指令</td></tr>
<tr><td><code>SP</code> / <code>X29</code></td><td>栈指针与帧指针，可以沿链回溯调用栈</td></tr>
<tr><td><code>Call trace</code></td><td>内核打印的调用栈列表</td></tr>
<tr><td><code>Code:</code></td><td>出错指令附近的机器码字节</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>调试时用 <code>nokaslr</code> 启动，打印出来的地址直接就是静态地址，省掉算 slide 的步骤；真机上开了 KASLR，就先按 KR02 算 slide 再翻译。没有带符号的 vmlinux，addr2line 只能给出 <code>??</code>。</div></aside>
"""

KR10 = r"""
<h2 id="sec-5">KR10.5 模块参数与符号导出：让模块“可配置、可被调用”</h2>
<p>模块不是只能写死行为：用 <code>module_param</code> 可以把参数暴露到 <code>/sys/module/&lt;name&gt;/parameters/</code>，用 <code>EXPORT_SYMBOL</code> 可以把函数导出给别的模块用。</p>
<div class="code">
<div class="code-title">参数与导出符号</div>
<pre><code>static int target_pid = 0;
module_param(target_pid, int, 0444);
MODULE_PARM_DESC(target_pid, "pid to inspect");

static int __init foo_init(void)
{
    pr_info("foo: target_pid=%d\n", target_pid);
    return 0;
}

int foo_do(int x) { return x + 1; }
EXPORT_SYMBOL_GPL(foo_do);      // 只给 GPL 模块用

MODULE_LICENSE("GPL");
MODULE_VERSION("1.0");</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>宏</th><th>作用</th></tr></thead><tbody>
<tr><td><code>module_param(name, type, perm)</code></td><td>把变量暴露为模块参数，<code>perm</code> 控制 sysfs 读写权限</td></tr>
<tr><td><code>MODULE_PARM_DESC</code></td><td>参数说明，<code>modinfo</code> 里能看到</td></tr>
<tr><td><code>EXPORT_SYMBOL</code> / <code>EXPORT_SYMBOL_GPL</code></td><td>导出符号供其他模块解析（GPL 版只对 GPL 模块开放）</td></tr>
<tr><td><code>MODULE_LICENSE</code></td><td>许可证；不是 GPL 的模块用不了 GPL-only 符号</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>GKI 上，自己的模块只能使用内核<b>已经导出</b>的符号；新加的 <code>EXPORT_SYMBOL</code> 如果不在 KMI 符号列表里，ABI 校验会报错。想给模块加接口，要在符号列表允许的范围内做。</div></aside>

<h2 id="sec-6">KR10.6 模块签名：从 sign-file 到加载失败的四类报错</h2>
<p>内核开了模块签名校验后，只有用信任密钥签过的模块才能加载。签名不对时，<code>insmod</code> 会失败并在 dmesg 里留下具体原因。</p>
<div class="code">
<div class="code-title">签名与检查</div>
<pre><code># 用内核构建里的签名工具给模块签名
scripts/sign-file sha256 certs/signing_key.pem certs/signing_key.x509 hello.ko
# 看模块有没有签名信息
modinfo hello.ko | grep -iE "sig|signer"
# 加载失败时先看 dmesg
dmesg | tail -5</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>报错关键字</th><th>原因</th><th>处理</th></tr></thead><tbody>
<tr><td><code>Invalid module format</code></td><td>vermagic 与内核不匹配</td><td>用同版本内核源码重新编译</td></tr>
<tr><td><code>Key was rejected by service</code> / <code>PKCS#7 signature not signed with a trusted key</code></td><td>签名密钥不被信任</td><td>用正确密钥重签，或换允许未签名模块的调试内核</td></tr>
<tr><td><code>Operation not permitted</code></td><td>SELinux 拒绝加载</td><td>看 dmesg 里的 avc denied，确认域权限</td></tr>
<tr><td><code>Unknown symbol</code></td><td>符号内核没导出</td><td>查 <code>/proc/kallsyms</code> 与 <code>Module.symvers</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div><code>insmod</code> 背后用的是 <code>finit_module</code> 系统调用。某些设备上 SELinux 会直接拦在系统调用入口，表现为“Operation not permitted”，但 dmesg 里不一定有签名提示——先分清是签名、版本、符号还是 SELinux 哪一类，别一上来就以为是签名问题。</div></aside>

<h2 id="sec-7">KR10.7 逆向厂商 .ko 的实战路线：从导入符号猜它在干什么</h2>
<p>拿到一个陌生的 <code>vendor.ko</code>，不用一上来就逐行读汇编：先看它<b>导入了哪些内核符号</b>、<b>注册了什么东西</b>，功能的轮廓就出来了。</p>
<div class="code">
<div class="code-title">先看三样</div>
<pre><code>readelf -hW vendor.ko | grep -E "Machine|Type"
readelf -sW vendor.ko | grep -E "UND|FUNC" | head -40
modinfo vendor.ko
strings -a vendor.ko | grep -iE "ioctl|proc|debug|magic|cmd"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>导入符号 / 字符串</th><th>说明它在干什么</th></tr></thead><tbody>
<tr><td><code>register_chrdev</code> / file_operations 结构</td><td>注册字符设备，用户态通过 ioctl / read / write 进入</td></tr>
<tr><td><code>misc_register</code></td><td>注册杂项设备（<code>/dev/xxx</code>）</td></tr>
<tr><td><code>proc_create</code> / <code>proc_create_data</code></td><td>创建 /proc 节点，常见于调试或隐藏接口</td></tr>
<tr><td><code>register_kprobe</code></td><td>挂钩内核函数</td></tr>
<tr><td><code>kallsyms_lookup_name</code></td><td>动态查找内核符号（hook 或 rootkit 常见）</td></tr>
<tr><td><code>filp_open</code> / <code>kernel_read</code></td><td>在内核里直接读写文件</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>看导入符号能猜出大概 80% 的功能，剩下 20% 再从 <code>init_module</code> 往下看它注册了什么、往哪个结构里写了什么。别忘了对照 <code>file_operations</code> 里的函数指针，逐个看 ioctl 的 <code>cmd</code> 分支。</div></aside>
"""

KR07 = r"""
<h2 id="sec-4">KR07.4 modprobe_path 与 core_pattern：改一个全局字符串就能触发</h2>
<p>有些提权不需要动 cred，而是改内核里的一个<b>全局字符串</b>，然后主动触发内核以 root 身份去执行它。最常见的两个落点是 <code>modprobe_path</code> 和 <code>core_pattern</code>。</p>
<div class="code">
<div class="code-title">modprobe_path 的触发方式</div>
<pre><code># 1) 准备一个未知格式的可执行文件并运行它
printf '\xff\xff\xff\xff' &gt; /data/local/tmp/trigger
chmod +x /data/local/tmp/trigger
/data/local/tmp/trigger
# 内核发现无法识别的可执行格式，会以 root 身份调用 modprobe_path 指向的程序
# 把它改成你的脚本路径，脚本就会以 root 执行</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>落点</th><th>改什么</th><th>怎么触发</th></tr></thead><tbody>
<tr><td><code>modprobe_path</code></td><td>全局字符数组（默认 <code>/sbin/modprobe</code>）</td><td>执行一个未知格式的文件</td></tr>
<tr><td><code>core_pattern</code></td><td>崩溃处理程序路径</td><td>让某个进程崩溃产生 coredump</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>改完记得把原值写回去，不然下次正常加载模块也会跑到你的脚本上。另外 SELinux 可能限制 usermodehelper 执行脚本的 domain，脚本的位置和权限都要留意。</div></aside>

<h2 id="sec-5">KR07.5 改 cred 的具体步骤与验证：从 task_struct 到 uid=0</h2>
<p>改 cred 是最“干净”的提权落点，因为它只影响当前进程。步骤固定为：找到当前 task → 找到 cred → 逐字段改成 0 → 补齐能力位 → 在用户态验证。</p>
<div class="code">
<div class="code-title">改 cred 的字段清单（伪代码）</div>
<pre><code>task = get_current();                    // 或从 per-cpu 的 current_task 读
cred = arb_read64(task + OFF_CRED);      // 偏移用 BTF 查
arb_write32(cred + OFF_UID,   0);
arb_write32(cred + OFF_EUID,  0);
arb_write32(cred + OFF_SUID,  0);
arb_write32(cred + OFF_FSUID, 0);
arb_write32(cred + OFF_GID,   0);
arb_write32(cred + OFF_EGID,  0);
// 省事做法：直接把 cred 指针整个指向 init_cred（需要 8 字节写）</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>作用</th><th>改完怎么验证</th></tr></thead><tbody>
<tr><td><code>uid</code> / <code>euid</code> / <code>suid</code> / <code>fsuid</code></td><td>用户身份（四个都要改）</td><td>执行 <code>id</code> 看 uid=0</td></tr>
<tr><td><code>gid</code> / <code>egid</code> / <code>sgid</code> / <code>fsgid</code></td><td>组身份</td><td>执行 <code>id</code> 看 gid=0</td></tr>
<tr><td><code>cap_effective</code> / <code>cap_permitted</code></td><td>能力位</td><td>能否读受保护目录、执行需要特权的操作</td></tr>
<tr><td><code>security</code>（SELinux blob）</td><td>进程的安全标签</td><td><code>cat /proc/self/attr/current</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>只改 uid 不改能力位，有些 root 操作仍然会返回 EPERM（比如需要 <code>CAP_DAC_OVERRIDE</code> 的目录访问）。SELinux 还在 enforcing 时，domain 没变，读某些文件照样被拒——这正是“uid=0 不等于什么都能干”。</div></aside>

<h2 id="sec-6">KR07.6 稳定化与可检测性：怎么改得“像个正常进程”</h2>
<div class="tbl"><table>
<thead><tr><th>风险</th><th>表现</th><th>对策</th></tr></thead><tbody>
<tr><td>改到共享对象</td><td>其他进程行为异常或崩溃</td><td>只改当前进程独有的 cred；共享结构要谨慎</td></tr>
<tr><td>改全局变量（modprobe_path 等）</td><td>系统级副作用</td><td>用完立刻恢复原值</td></tr>
<tr><td>改了只读页没刷新 TLB</td><td>行为不一致、时好时坏</td><td>改完执行对应的 TLB 失效操作</td></tr>
<tr><td>线程被调度到别的 CPU</td><td>拿到的是别的任务的 current</td><td>绑核，并在同一线程里完成所有写入</td></tr>
<tr><td>写坏引用计数</td><td>对象释放时报错或 use-after-free</td><td>改前读出 <code>usage</code> 字节，确认没被破坏</td></tr>
<tr><td>改动被后续路径覆盖</td><td>一会儿又没权限了</td><td>确认改的是持久生效的字段，并在用户态验证</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">提权后的最小自检</div>
<pre><code>id
cat /proc/self/attr/current
getenforce
ls -ld /data/adb
dmesg | tail -10</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>稳定化就是三句话：<b>可回滚</b>（改前存原值）、<b>可验证</b>（改完立刻测）、<b>最小改动</b>（一次只动一个字段/一个对象）。做完这三步再谈“提权成功”，否则只是碰运气。</div></aside>
"""

KR05 = r"""
<h2 id="sec-5">KR05.5 整数溢出与越界：长度字段的七种坑</h2>
<p>越界漏洞里，一大半都出在“长度计算”上：先校验、后计算，中间溢出；或者校验用的和实际用到的不是同一个数。审代码时看到长度相关的乘法和加法，就得多停一下。</p>
<div class="code">
<div class="code-title">经典模式：校验通过，乘法却溢出了</div>
<pre><code>// 检查了 count 的上限，却没检查 count * size 会不会回绕
if (count &gt; MAX_COUNT)
    return -EINVAL;
buf = kmalloc(count * size, GFP_KERNEL);   // 32 位乘法溢出后变小
copy_from_user(buf, user, count * size);   // 实际写了很多</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>坑</th><th>典型写法</th><th>看点</th></tr></thead><tbody>
<tr><td>乘法溢出</td><td><code>kmalloc(count * size)</code></td><td>用 <code>check_mul_overflow</code> 或先做除法校验</td></tr>
<tr><td>加法溢出</td><td><code>alloc(len + sizeof(hdr))</code></td><td>用 <code>check_add_overflow</code></td></tr>
<tr><td>有符号比较</td><td><code>int len</code> 与 <code>sizeof(buf)</code> 比较</td><td>负数会被当成通过</td></tr>
<tr><td>截断</td><td><code>u64</code> 转 <code>u32</code> 后再用</td><td>强制类型转换的位置</td></tr>
<tr><td>先查后用</td><td>两次 <code>copy_from_user</code> 读同一个字段</td><td>中间用户内存被改（TOCTOU）</td></tr>
<tr><td>边界差一</td><td><code>if (len &lt;= sizeof(buf))</code></td><td>正好多写一字节</td></tr>
<tr><td>对齐溢出</td><td><code>round_up(len, 8)</code></td><td>接近上限时回绕成 0</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>kmalloc(x * y)</code> 前面没有溢出检查，基本就是嫌疑点。对照修复补丁，通常就是往里加了一个 <code>check_mul_overflow</code> 或者把乘法改成先除后判。</div></aside>

<h2 id="sec-6">KR05.6 竞态与 TOCTOU：窗口怎么找、怎么放大</h2>
<p>“双取”（double fetch）是竞态里最常见的形态：内核从用户内存读同一个字段两次，校验用第一次的值，使用第二次的值；两个线程在中间把内存改掉，校验就形同虚设。</p>
<div class="code">
<div class="code-title">双取模式</div>
<pre><code>copy_from_user(&amp;req, arg, sizeof(req));
if (req.size &gt; MAX)            // 第一次读：通过校验
    return -EINVAL;
// ……窗口：另一个线程把用户内存里的 req.size 改成更大的值……
copy_from_user(kbuf, req.ptr, req.size);   // 第二次读：用的是被改后的值</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>放大手段</th><th>原理</th><th>注意</th></tr></thead><tbody>
<tr><td><code>userfaultfd</code></td><td>缺页时让内核线程停在拷贝上</td><td>很多设备与 Android 已限制非特权使用</td></tr>
<tr><td>FUSE</td><td>用户态文件系统让拷贝变慢</td><td>挂载 FUSE 通常需要 root</td></tr>
<tr><td>多线程循环</td><td>反复切换内存内容，撞窗口</td><td>概率型，需要大量重试</td></tr>
<tr><td>信号/定时</td><td>在窗口里反复修改</td><td>同样概率型，注意线程调度</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>竞态类问题一开调试或加打印就“消失”——时序被改变了。复现时要尽量保持原始时序，用轻量级的手段（比如只改用户侧线程的循环频率）去放大窗口，而不是往内核里加 <code>printk</code>。</div></aside>

<h2 id="sec-7">KR05.7 从崩溃到可利用：给一个 bug 分级</h2>
<p>不是每个 bug 都值得做利用。先问四个问题：<b>输入可不可控、能不能稳定复现、影响是什么、加固拦不拦</b>。答完再决定要不要继续。</p>
<div class="tbl"><table>
<thead><tr><th>观察到的现象</th><th>初步判断</th><th>下一步</th></tr></thead><tbody>
<tr><td>空指针解引用</td><td>多半只能拒绝服务，除非能把 0 页映射出来</td><td>看指针是否真的不可控</td></tr>
<tr><td>写地址可控</td><td>任意写候选</td><td>找落点（cred / 页表 / 全局变量）</td></tr>
<tr><td>越界读到相邻对象</td><td>信息泄露候选</td><td>做堆布局测试，看能不能读到指针</td></tr>
<tr><td>只有多线程才能复现</td><td>竞态</td><td>先写稳定复现脚本，再谈利用</td></tr>
<tr><td>KASAN 报 <code>slab-out-of-bounds in kmalloc-cg-*</code></td><td>越界写，且对象走 cg 缓存</td><td>核对喷的对象是不是 cg 缓存</td></tr>
<tr><td>只崩当前进程、系统不崩</td><td>影响面小</td><td>评估是不是只能 DoS</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">一个最小的复现记录模板</div>
<pre><code># bug 名：
# 触发步骤： 1) ... 2) ... 3) ...
# 观察到的现象：KASAN / panic / 返回码
# 复现率： N / 100
# 版本与内核： uname -r / 配置
# 用到的原始输入： 附件或脚本路径</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>别急着做利用。先把<b>稳定复现</b>和<b>最小化触发</b>做出来：能稳定复现，才有资格谈“可控”；能最小化触发，才看得清到底是哪一行出的问题。</div></aside>
"""

apply("kr09-debug.html", '<h2 id="sec-5">KR09.5 本章自测</h2>', '<h2 id="sec-8">KR09.8 本章自测</h2>', KR09)
apply("kr10-module.html", '<h2 id="sec-5">KR10.5 本章自测</h2>', '<h2 id="sec-8">KR10.8 本章自测</h2>', KR10)
apply("kr07-privesc.html", '<h2 id="sec-4">KR07.4 本章自测</h2>', '<h2 id="sec-7">KR07.7 本章自测</h2>', KR07)
apply("kr05-vuln.html", '<h2 id="sec-5">KR05.5 本章自测</h2>', '<h2 id="sec-8">KR05.8 本章自测</h2>', KR05)
