# -*- coding: utf-8 -*-
"""把只有 3 个正文小节的薄章节扩写到 7 节：第一批 AR05 / R01。"""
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


AR05 = r"""
<h2 id="sec-4">AR05.4 调用号速查：ARM64 系统调用表怎么查</h2>
<p>系统调用号是一份 ABI 约定：ARM64 的 Linux 内核用的是 asm-generic 编号表，x86_64 的表完全不同。Android 上的 bionic、unidbg 里的 SyscallHandler、内核的 <code>sys_call_table</code>，三处用的是同一张 ARM64 表。</p>
<div class="tbl"><table>
<thead><tr><th>调用号</th><th>名称</th><th>做什么</th><th>备注</th></tr></thead><tbody>
<tr><td>56</td><td>openat</td><td>打开文件</td><td>带 dirfd 与 flags，libc 的 open() 也落到它</td></tr>
<tr><td>57</td><td>close</td><td>关闭 fd</td><td></td></tr>
<tr><td>63</td><td>read</td><td>读文件 / 管道</td><td>返回实际读到的字节数，0 表示末尾</td></tr>
<tr><td>64</td><td>write</td><td>写文件 / 日志</td><td></td></tr>
<tr><td>61</td><td>getdents64</td><td>读目录项</td><td>遍历目录的真正入口</td></tr>
<tr><td>79</td><td>newfstatat</td><td>取文件属性</td><td>fstatat / stat 的底层</td></tr>
<tr><td>291</td><td>statx</td><td>扩展文件属性</td><td>新内核与新版 bionic 在用</td></tr>
<tr><td>48</td><td>faccessat</td><td>检查访问权限</td><td>access() 的底层</td></tr>
<tr><td>215 / 222 / 226</td><td>munmap / mmap / mprotect</td><td>映射、解映射、改权限</td><td>加载 so、改代码页必用</td></tr>
<tr><td>214</td><td>brk</td><td>调整堆尾</td><td>malloc 向上扩展时</td></tr>
<tr><td>220</td><td>clone</td><td>创建进程 / 线程</td><td>pthread_create 落到这里</td></tr>
<tr><td>221</td><td>execve</td><td>执行新程序</td><td>exec 家族只有这一个真正入口</td></tr>
<tr><td>93 / 94</td><td>exit / exit_group</td><td>退出线程 / 进程</td><td></td></tr>
<tr><td>172 / 174 / 178</td><td>getpid / getuid / gettid</td><td>取进程号、用户号、线程号</td><td>检测与标识采集的常客</td></tr>
<tr><td>113 / 169 / 101</td><td>clock_gettime / gettimeofday / nanosleep</td><td>取时间、睡眠</td><td>模拟器里要固定的“不确定源”</td></tr>
<tr><td>98</td><td>futex</td><td>用户态锁的等待 / 唤醒</td><td>pthread_mutex 的底座</td></tr>
<tr><td>129 / 131</td><td>kill / tgkill</td><td>发信号</td><td>反调试常用 SIGSTOP / SIGTRAP</td></tr>
<tr><td>134 / 135</td><td>rt_sigaction / rt_sigprocmask</td><td>注册 / 屏蔽信号</td><td>调试器、壳都在改信号处理</td></tr>
<tr><td>167</td><td>prctl</td><td>进程属性</td><td>PR_SET_DUMPABLE、PR_SET_NAME 等</td></tr>
<tr><td>277</td><td>seccomp</td><td>安装系统调用过滤</td><td>Android 的 seccomp 策略由它装入</td></tr>
<tr><td>278</td><td>getrandom</td><td>取随机数</td><td></td></tr>
<tr><td>29 / 25</td><td>ioctl / fcntl</td><td>设备控制 / 文件控制</td><td>改 fd 标志、FIONREAD 等</td></tr>
<tr><td>198 / 200 / 201 / 203 / 206 / 207 / 242</td><td>socket / bind / listen / connect / sendto / recvfrom / accept4</td><td>网络</td><td>抓包与模拟器网络要处理</td></tr>
<tr><td>117 / 260 / 261</td><td>ptrace / wait4 / prlimit64</td><td>调试、等待子进程、取 / 设资源限制</td><td>注入与反调试主线</td></tr>
</tbody></table></div>
<p>不要硬背整张表，记住两类就够：<b>文件类</b>（56–79）和<b>进程 / 内存类</b>（214–226）。剩下拿不准的，可以在头文件里 grep：</p>
<div class="code">
<div class="code-title">直接查头文件里的定义</div>
<pre><code># bionic 自带的 uapi 头（源码树里）
grep -rn "__NR_openat" bionic/libc/kernel/uapi/asm-generic/unistd.h
# 或者通用 Linux 机器上
grep -rn "__NR_openat" /usr/include/asm-generic/unistd.h</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>调用号是<strong>架构相关</strong>的：x86_64 的 <code>openat</code> 是 257，ARM64 是 56。从 x86 设备拿来的经验直接套到 ARM64 上，会得到“调用号不存在”或调错函数。</div></aside>

<h2 id="sec-5">AR05.5 把 strace 输出读明白：一次 openat 的完整字段</h2>
<p>strace 的输出就是把每次 <code>svc</code> 的“单号、参数、回执”逐条记下来。读法固定：<b>调用名(参数1, 参数2, …) = 返回值</b>，失败时等号后面是 <code>-1</code> 加上 errno 名字。</p>
<div class="code">
<div class="code-title">strace 片段（打开并读一个文件）</div>
<pre><code>openat(AT_FDCWD, "/proc/self/maps", O_RDONLY|O_CLOEXEC) = 3
read(3, "1c000000\n", 1024)             = 14
close(3)                                = 0
openat(AT_FDCWD, "/data/app", O_RDONLY) = -1 EACCES (Permission denied)
mmap(NULL, 4096, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = 0x7f8a3b1000</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>输出片段</th><th>含义</th></tr></thead><tbody>
<tr><td>AT_FDCWD</td><td>常量 -100，表示“相对当前工作目录”（没有给 dirfd）</td></tr>
<tr><td>O_RDONLY | O_CLOEXEC</td><td>只读打开，并设 <code>FD_CLOEXEC</code>（exec 时自动关掉）</td></tr>
<tr><td>= 3</td><td>成功，返回 fd 3（0/1/2 已被 stdin/stdout/stderr 占了）</td></tr>
<tr><td>= 14</td><td>read 返回读到的字节数</td></tr>
<tr><td>= -1 EACCES</td><td>失败，返回 -EACCES（-13），原因 Permission denied</td></tr>
<tr><td>mmap(...) = 0x7f8a3b1000</td><td>成功时返回映射基址，而不是 fd</td></tr>
</tbody></table></div>
<p>常用参数：<code>-f</code> 跟住 fork 出来的线程，<code>-p &lt;pid&gt;</code> 附加到运行中的进程，<code>-e trace=openat,read</code> 只看关心的调用，<code>-yy</code> 把 fd 还原成路径。在 Android 上 strace 需要 root 或 debuggable 的 App 进程，普通 release 包会被 <code>ptrace_scope</code> 与 SELinux 拦住。</p>
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>-1 EACCES</code> 先别怪 strace：这是用户态拿到的返回值，对应内核里的 <code>-EACCES</code>，可能是 SELinux，也可能是文件权限。可以再开 <code>-e trace=file</code> 过滤出所有文件调用，看是哪一条失败的。</div></aside>

<h2 id="sec-6">AR05.6 在 Frida 与 unidbg 里拦 svc</h2>
<p>观察系统调用有高低两个入口：<b>高入口</b>是 bionic 的 C 封装（如 <code>openat</code>），写起来方便，但壳里手写的裸 <code>svc #0</code> 会绕过去；<b>低入口</b>是 <code>svc</code> 指令本身或内核的 <code>sys_call_table</code>，要写得多，但什么也漏不掉。</p>
<div class="code">
<div class="code-title">Frida：hook bionic 的 openat 封装</div>
<pre><code>// bionic 的 openat 最终会走 svc #0，这是“高入口”
const openat = Module.findGlobalExportByName("openat");
Interceptor.attach(openat, {
  onEnter(args) {
    console.log("[openat]", args[1].readCString(), "flags=0x" + args[2].toInt32().toString(16));
  },
  onLeave(retval) {
    console.log("   =&gt; fd", retval.toInt32());
  }
});</code></pre>
<button class="copy" type="button">复制</button>
</div>
<p>如果目标代码不经过 libc（比如脱壳后自己拼了 <code>mov x8, #56; svc #0</code>），就要靠 Frida Stalker 的 <code>putCallout</code>；在 unidbg 里则是另一回事：每条 <code>svc</code> 都由 <code>SyscallHandler</code> 按调用号分发，在分发处按号打点即可（下面为伪代码示意）：</p>
<div class="code">
<div class="code-title">unidbg 示意：按调用号拦截 openat</div>
<pre><code>// 伪代码，示意结构：unidbg 由 SyscallHandler 按 X8 的号分发
handler.on(SYSCALL_OPENAT, (emulator, args) -&gt; {
    String path = args.readString(1);          // X0 = dirfd, X1 = path
    System.out.println("openat -&gt; " + path);
    return super.handle(emulator);             // 交回默认实现
});</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>拦截点越高越省事，越低越可信。只想看 App 读了哪些文件，挂 libc 的 <code>openat</code> 就够了；要确认“有没有绕过 libc 的裸 svc”，就得在 <code>svc</code> 指令或 <code>SyscallHandler</code> 这一层看。</div></aside>

<h2 id="sec-7">AR05.7 排错：-ENOSYS、-EPERM、-EACCES 分清楚</h2>
<p>系统调用失败时，内核返回一个负数，值在 -4095 到 -1 之间；libc 再把它转换成 <code>-1</code> 并设置 <code>errno</code>。直接看 syscall 层的返回值（strace、调试器、unidbg 的 hook）时，看到的是负数本身。</p>
<div class="tbl"><table>
<thead><tr><th>返回值</th><th>errno</th><th>名字</th><th>常见原因</th><th>怎么查</th></tr></thead><tbody>
<tr><td>-38</td><td>ENOSYS</td><td>功能未实现</td><td>调用号不存在（架构表用错）、内核未编这个调用、unidbg 还没实现</td><td>先核对 ARM64 的号，再看模拟器日志里有没有“not supported”</td></tr>
<tr><td>-1</td><td>EPERM</td><td>不允许</td><td>seccomp 拦截、缺少 CAP_SYS_PTRACE 之类的权限</td><td>看 <code>/proc/[pid]/status</code> 的 Seccomp 字段，检查 SELinux 是否同时拒</td></tr>
<tr><td>-13</td><td>EACCES</td><td>权限不够</td><td>SELinux 拒绝、文件权限位不对</td><td>dmesg / logcat 里的 avc denied，或 <code>ls -lZ</code> 看标签</td></tr>
<tr><td>-2</td><td>ENOENT</td><td>路径不存在</td><td>文件没挂进来、虚拟文件没现编</td><td>在真机同路径对照一次</td></tr>
<tr><td>-22</td><td>EINVAL</td><td>参数非法</td><td>flags 组合不对、长度不合法</td><td>逐参数和 man 手册对照</td></tr>
<tr><td>-14</td><td>EFAULT</td><td>指针非法</td><td>传给内核的地址没映射或没权限</td><td>模拟器里最常见的“真机好好的，模拟器就 EFAULT”</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把内核想成银行柜台：<b>ENOSYS</b> 是“我们银行没这项业务”，<b>EPERM</b> 是“这项业务不给你办”，<b>EACCES</b> 是“你这张卡取不了这个户头的钱”。三种“不行”对应的修法完全不同——别一看到失败就去加 root。</p>
</div></aside>
"""

R01 = r"""
<h2 id="sec-4">R01.4 lunch 的三个变体：user / userdebug / eng</h2>
<p><code>lunch</code> 选的不只是“哪台设备”，还有“编成什么用途”。变体决定 <code>ro.build.type</code> 和一批调试开关，也决定了编出来的系统能不能 <code>adb root</code>、能不能被调试。</p>
<div class="tbl"><table>
<thead><tr><th>变体</th><th>ro.build.type</th><th>ro.debuggable</th><th>adb root</th><th>典型用途</th></tr></thead><tbody>
<tr><td><code>user</code></td><td>user</td><td>0</td><td>不行</td><td>发布版本：最严格，关闭调试接口，带 release-keys</td></tr>
<tr><td><code>userdebug</code></td><td>userdebug</td><td>1</td><td>可以</td><td>日常调试 ROM 的首选：保留调试能力，接近正式版行为</td></tr>
<tr><td><code>eng</code></td><td>eng</td><td>1</td><td>可以</td><td>开发早期：带额外调试工具、debug 编译选项，性能略差</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">确认当前系统是什么变体</div>
<pre><code>adb shell getprop ro.build.type        # user / userdebug / eng
adb shell getprop ro.debuggable        # 1 表示可调试
adb shell getprop ro.build.tags        # release-keys / test-keys
adb root                               # 仅 userdebug / eng 可用
adb remount</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>不少检测会读 <code>ro.debuggable</code>、<code>ro.build.tags</code>、<code>ro.secure</code> 这几个属性。自编的 userdebug + test-keys 系统在真机检测面前天然是“可疑设备”，调试时心里要有数。</div></aside>

<h2 id="sec-5">R01.5 产物去哪了：out/ 目录速览</h2>
<p>构建完成后所有东西都在 <code>out/</code> 下。镜像文件在 <code>out/target/product/&lt;device&gt;/</code>，同一目录下还有一份展开的系统目录，改了什么一看便知。</p>
<div class="tbl"><table>
<thead><tr><th>路径</th><th>内容</th></tr></thead><tbody>
<tr><td><code>out/target/product/&lt;device&gt;/system.img</code></td><td>system 分区镜像</td></tr>
<tr><td><code>.../vendor.img</code>、<code>.../product.img</code>、<code>.../system_ext.img</code></td><td>其他分区镜像</td></tr>
<tr><td><code>.../boot.img</code>、<code>dtbo.img</code>、<code>vbmeta.img</code></td><td>内核与启动相关镜像</td></tr>
<tr><td><code>.../system/</code></td><td>展开后的 system 目录树，可直接查看、替换文件</td></tr>
<tr><td><code>.../obj/</code></td><td>中间目标文件（.o、编译产物）</td></tr>
<tr><td><code>out/soong/</code></td><td>Soong 生成的构建规则与中间产物</td></tr>
<tr><td><code>out/host/linux-x86/bin/</code></td><td>构建出来的 host 可执行程序</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">看一眼产物目录</div>
<pre><code>ls out/target/product/aosp_arm64/ | head -30
# system.img  vendor.img  boot.img  dtbo.img  vbmeta.img  system/  obj/ ...
ls out/target/product/aosp_arm64/system/ | head   # 展开的系统目录</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>改了一处源码重新编，先看 <code>out/target/product/&lt;device&gt;/system/</code> 里对应文件的时间戳变没变，就能确认“改了为什么没生效”到底是没编进去，还是刷错了镜像。</div></aside>

<h2 id="sec-6">R01.6 定位一个系统服务：从进程名走到源码目录</h2>
<p>看 logcat 看到 <code>system_server</code>、<code>vold</code>、<code>netd</code> 抛错，下一步就是找它的源码。三步：拿到进程名或可执行文件路径，按归属猜目录，最后 grep 确认。</p>
<div class="code">
<div class="code-title">从进程反查可执行文件</div>
<pre><code>adb shell ps -A | grep -E "system_server|vold|netd|logd"
adb shell readlink /proc/&lt;pid&gt;/exe
# 正在跑的服务也可以列出来
adb shell service list | head</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>进程 / 服务</th><th>可执行文件</th><th>主要源码目录</th><th>做什么</th></tr></thead><tbody>
<tr><td>system_server</td><td>app_process64 拉起</td><td><code>frameworks/base/services/</code></td><td>Java 层所有系统服务的宿主</td></tr>
<tr><td>init</td><td><code>/system/bin/init</code></td><td><code>system/core/init/</code></td><td>解析 rc 文件、拉起各服务</td></tr>
<tr><td>logd</td><td><code>/system/bin/logd</code></td><td><code>system/logging/logd/</code></td><td>日志收集与分发</td></tr>
<tr><td>vold</td><td><code>/system/bin/vold</code></td><td><code>system/vold/</code></td><td>存储卷、加解密、挂载</td></tr>
<tr><td>netd</td><td><code>/system/bin/netd</code></td><td><code>system/netd/</code></td><td>网络配置与防火墙</td></tr>
<tr><td>servicemanager</td><td><code>/system/bin/servicemanager</code></td><td><code>frameworks/native/cmds/servicemanager/</code></td><td>Binder 名字注册表</td></tr>
<tr><td>adbd</td><td><code>/system/bin/adbd</code></td><td><code>packages/modules/adb/</code></td><td>adb 守护进程</td></tr>
<tr><td>Settings</td><td>系统 APK</td><td><code>packages/apps/Settings/</code></td><td>系统设置界面</td></tr>
</tbody></table></div>
<p>服务的启动参数写在 rc 文件里：<code>/system/etc/init/</code>、<code>/vendor/etc/init/</code> 下的 <code>*.rc</code>。想看某个服务由谁拉起，直接在这些目录里 grep 服务名。</p>

<h2 id="sec-7">R01.7 增量编译与构建失败排查</h2>
<p>第二次 <code>m</code> 之所以几分钟就结束，是因为 ninja 在 <code>out/.ninja_log</code>、<code>.ninja_deps</code> 里记着每个产物的依赖和输入时间戳：只有输入变了的子图才会重编。</p>
<div class="tbl"><table>
<thead><tr><th>命令</th><th>作用</th></tr></thead><tbody>
<tr><td><code>m</code></td><td>从当前目录往上找 Android.bp，编当前模块及依赖的整包</td></tr>
<tr><td><code>mm</code> / <code>mma</code></td><td>只编当前目录模块 / 连同依赖一起编</td></tr>
<tr><td><code>mmm &lt;dir&gt;</code> / <code>mmma &lt;dir&gt;</code></td><td>编指定目录的模块（可选带依赖）</td></tr>
<tr><td><code>m bootimage</code> / <code>systemimage</code> / <code>vendorimage</code></td><td>只生成某一个镜像</td></tr>
<tr><td><code>croot</code> / <code>cgrep &lt;pat&gt;</code> / <code>godir &lt;name&gt;</code></td><td>回到源码根 / 全树搜 C 源码 / 跳到匹配的目录</td></tr>
</tbody></table></div>
<div class="tbl"><table>
<thead><tr><th>失败现象</th><th>常见原因</th><th>排查</th></tr></thead><tbody>
<tr><td>编译中途 <code>Killed</code> 或 <code>signal 9</code></td><td>内存不够，ninja 被 OOM 杀掉</td><td>调低并行度：<code>m -j4</code>，或加 swap</td></tr>
<tr><td><code>No space left on device</code></td><td>磁盘不足</td><td>AOSP 全编建议预留 400GB 以上空间</td></tr>
<tr><td>Java 编译报版本错误</td><td>JDK 版本与目标版本不匹配</td><td>按目标 Android 版本的文档换 JDK</td></tr>
<tr><td>ninja 报一堆错但只看到最后一条</td><td>真正的根因在第一条 error</td><td>往上翻找第一条 <code>error:</code>，后面的多是连锁反应</td></tr>
<tr><td>切了 lunch 后莫名其妙的找不到符号</td><td>复用了上一个产品的 out/</td><td><code>make clobber</code> 或删掉 out/ 重新编</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>改了公共头文件（比如 <code>system/core/include/</code> 下的），依赖它的成百上千个模块都会重编，增量编译也救不了。改公共头之前先心里有数。</div></aside>
"""

apply("ar05-syscall.html", '<h2 id="sec-4">AR05.4 本章自测</h2>', '<h2 id="sec-8">AR05.8 本章自测</h2>', AR05)
apply("r01-aosp.html", '<h2 id="sec-4">R01.4 本章自测</h2>', '<h2 id="sec-8">R01.8 本章自测</h2>', R01)
