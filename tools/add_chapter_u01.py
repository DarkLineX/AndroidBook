# -*- coding: utf-8 -*-
"""新增第九部：模拟执行 —— Unicorn 与 unidbg（U01），并接入全书导航与分页。"""
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM_INDEX = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))

PART_NAV = '<a class="part" href="../part/09-unidbg.html">第九部 · 模拟执行：Unicorn 与 unidbg</a>\n'
PART_ITEM = '<a class="item" href="../ch/u01-unicorn.html"><span class="num">U01</span>Unicorn 与 unidbg：把 so 放进沙盒里跑</a>\n'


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


def code_block(title, code):
    esc = html.escape(code)
    t = '<div class="code-title">%s</div>\n' % html.escape(title) if title else ''
    return ('<div class="code">\n%s<pre><code>%s</code></pre>\n'
            '<button class="copy" type="button">复制</button>\n</div>\n' % (t, esc))


ARTICLE = '''
<article class="chapter">
<div class="ch-head"><span class="ch-no">U01</span><h1>Unicorn 与 unidbg：把 so 放进沙盒里跑</h1><p class="ch-en">不用手机、不用注入，也能让 native 代码把结果算出来</p></div>
<p class="lead">Unicorn 只模拟 CPU；unidbg 在它上面补出 Android 运行时。两者叠在一起，就成了一个“可以单步、可以回放、没有反调试”的 so 执行环境。</p>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>真机上分析 so 有两个麻烦：一是慢，每次改脚本都要重启 App；二是环境里到处是检测，你一挂 Frida 它就开始演戏。</p>
<p>模拟执行换了个思路：<strong>干脆不跑在手机上</strong>。把 so 文件拷到电脑上，让 Unicorn 这个“CPU 模拟器”一条条执行它的指令，内存、寄存器全由我们摆布。它不知道自己在模拟器里，因为没有“外面”。</p>
<p>但 CPU 之外还有一大堆东西：打开文件、读系统属性、调 JNI、加载别的 so……这些 Unicorn 一概不管，于是 unidbg 这个 Java 框架把它们一件件补上。这就是这一章的两块内容。</p>
</div></aside>

<h2 id="sec-1">U01.1 为什么需要模拟执行</h2>
<p>先想清楚它解决什么问题，再学怎么用。把“真机 hook”和“模拟执行”摆在一起看：</p>
<div class="tbl"><table>
<thead><tr><th>维度</th><th>真机 + Frida</th><th>Unicorn / unidbg</th></tr></thead><tbody>
<tr><td>运行位置</td><td>手机里，跟着 App 进程</td><td>电脑上，单独跑 so</td></tr>
<tr><td>启动速度</td><td>秒级，还要过一遍反调试</td><td>毫秒级，可批量跑几百个输入</td></tr>
<tr><td>反调试 / 反注入</td><td>会检测、会演戏</td><td>没有外层进程，检测不到</td></tr>
<tr><td>可观测性</td><td>只能下钩子看进出</td><td>每条指令、每次内存读写都能停</td></tr>
<tr><td>系统行为</td><td>系统直接提供</td><td>要自己补（syscall、属性、JNI）</td></tr>
<tr><td>适用场景</td><td>快速定位、动态改逻辑</td><td>抽算法、批量签名、脱壳后验证</td></tr>
</tbody></table></div>
<p>一句话：<strong>真机用来“发现”，模拟器用来“复现和量产”</strong>。你在真机上定位到某个导出函数是签名函数，接下来要拿它算一万个签名、或者想逐条看它的指令，就该把它搬进模拟器。</p>
<figure>
<img src="../assets/f_u01_arch.png" alt="图 U01-1" width="1080">
<figcaption><b>图 U01-1</b><span>Unicorn 与 unidbg 的分层：下层只模拟 CPU，上层补 Android 运行时</span></figcaption>
</figure>
<aside class="note"><span class="note-tag">要点</span><div>不要把 unidbg 当成“Unicorn 的封装库”来理解。它是<strong>一个模拟器框架</strong>：真正难的不是让指令跑起来，而是让“系统调用返回合理的结果”。</div></aside>

<h2 id="sec-2">U01.2 Unicorn 是什么：一个纯 CPU 模拟器</h2>
<p>Unicorn 从 QEMU 的 TCG（Tiny Code Generator）里抽出来，只保留“把目标架构的指令翻译成宿主指令并执行”这一件事。它不认识文件系统、不认识进程、不认识 syscall——它只认识<strong>指令、寄存器、内存</strong>。</p>
<p>它的 API 小得惊人，核心就五六个：</p>
<div class="tbl"><table>
<thead><tr><th>API</th><th>作用</th><th>常见坑</th></tr></thead><tbody>
<tr><td><code>Uc(UC_ARCH_ARM64, UC_MODE_ARM)</code></td><td>创建 ARM64 模拟器</td><td>架构常量写错，创建即失败</td></tr>
<tr><td><code>mem_map(addr, size, perm)</code></td><td>映射一段内存，指定读写执行权限</td><td>地址未按页对齐</td></tr>
<tr><td><code>mem_write / mem_read</code></td><td>读写内存，放代码与数据</td><td>写到了未映射的页</td></tr>
<tr><td><code>reg_write / reg_read</code></td><td>读写 x0–x30、SP、PC、NZCV</td><td>传参顺序搞反</td></tr>
<tr><td><code>emu_start(begin, until)</code></td><td>从 begin 执行到 until 停住</td><td>until 设 0 会一直跑到非法地址</td></tr>
<tr><td><code>hook_add(UC_HOOK_CODE, cb)</code></td><td>每条指令前回调</td><td>回调里做了重活，慢十倍</td></tr>
</tbody></table></div>
<p>下面是一个最小的可运行例子：把一段手写的 ARM64 机器码放进内存，调它算 <code>add(3, 4)</code>。</p>
''' + code_block("Unicorn 最小示例：执行一段 ARM64 代码", '''from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_PC
from unicorn import UC_HOOK_CODE

mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
BASE = 0x1000000
mu.mem_map(BASE, 0x1000)

# add x0, x0, x1 ; ret   （AArch64 机器码：0x8B010000, 0xD65F03C0）
code = bytes.fromhex("0000018B C0035FD6".replace(" ", ""))
mu.mem_write(BASE, code)

mu.reg_write(UC_ARM64_REG_X0, 3)
mu.reg_write(UC_ARM64_REG_X1, 4)

# 每条指令打印一次 PC，观察执行过程
def on_code(uc, address, size, user_data):
    print("PC = 0x%x" % address)
mu.hook_add(UC_HOOK_CODE, on_code)

mu.emu_start(BASE, BASE + len(code))
print("x0 =", mu.reg_read(UC_ARM64_REG_X0))   # 7
''') + anim_block("a_unicorn_loop") + '''
<p>这段代码暴露了 Unicorn 的本质：<strong>它只做“取指—译码—执行—推进 PC”</strong>。一旦代码里出现 <code>svc #0</code>（系统调用）、或者跳到没有映射的地址，Unicorn 不会帮你处理，只会抛异常或停下。真实 so 里的每一条系统调用，都要外面有人接住。</p>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>可以把 Unicorn 想成一台没有操作系统的裸机 CPU：通电、给内存、给寄存器，它就老老实实跑指令。</p>
<p>但 so 不是纯计算——它会去打开 <code>/proc/self/maps</code>、会读系统属性、会调 libc 的 <code>strlen</code>。这些在真机上由系统提供，在裸 CPU 上没人管。所以下一步就是：<strong>把这些“没人管的事”补上</strong>。</p>
</div></aside>

<h2 id="sec-3">U01.3 unidbg 是什么：给 Unicorn 补一个 Android</h2>
<p>unidbg 是一个 Java 框架（作者 1vanKuang 等，开源在 GitHub），它做两件事：<strong>用 Unicorn 当 CPU</strong>，然后<strong>在它上面模拟一整套 Android 运行时</strong>：</p>
<ul>
<li><code>AndroidEmulator</code>：模拟器入口，负责加载 ELF、管理内存、维护模块列表；</li>
<li><code>DalvikVM</code>：模拟 Java 层，提供 JNIEnv 表、反射、异常；</li>
<li><code>SyscallHandler</code>：拦截系统调用，把文件、内存、时间等请求转发出去；</li>
<li>内置的 libc / liblog / libc++ 等实现：遇到导入符号时自动解析并提供一个“够用”的模拟实现。</li>
</ul>
<figure>
<img src="../assets/f_u02_flow.png" alt="图 U01-2" width="1080">
<figcaption><b>图 U01-2</b><span>unidbg 调一次 so 函数的六个阶段</span></figcaption>
</figure>
<p>一次完整的调用长这样：加载 ELF → 映射各段 → 解析依赖与导入符号并重定位 → 设置栈与参数 → <code>emu_start</code> 执行 → 读返回值。每一步都对应 unidbg 里的一段代码，也对应一个可能的失败点。</p>
''' + code_block("unidbg 最小示例：加载 so 并调用导出函数", '''// Java：加载 so，调用导出函数 add(int, int)
AndroidEmulator emulator = new AndroidEmulator();
emulator.loadLibrary("native-lib", true);   // 第二个参数：是否模拟 JNI

Module module = emulator.getLibrary();
// 找到导出符号 add，拿到它在模拟内存里的地址
long addAddr = module.findSymbolByName("add").getAddress();

// 准备参数：x0 = 3, x1 = 4
Number[] args = new Number[]{3, 4};
Number ret = module.callFunction(emulator, addAddr, args);
System.out.println("ret = " + ret.intValue());   // 7
''') + anim_block("a_unidbg_call") + '''
<div class="tbl"><table>
<thead><tr><th>unidbg 组件</th><th>负责什么</th><th>对应真机上的谁</th></tr></thead><tbody>
<tr><td>AndroidEmulator</td><td>加载 so、映射内存、管理模块与栈</td><td>linker + 进程地址空间</td></tr>
<tr><td>DalvikVM</td><td>JNIEnv、FindClass、反射、异常</td><td>ART</td></tr>
<tr><td>SyscallHandler</td><td>openat / read / write / stat / mmap</td><td>内核 syscall 层</td></tr>
<tr><td>AbstractJni</td><td>模拟 Java 对象与字段读写</td><td>JNI 桥</td></tr>
<tr><td>IOResolver</td><td>把 so 里的路径映射到本地文件</td><td>文件系统</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>unidbg 不是“跑真机镜像”，它没有内核，也没有真正的 ART。它提供的是一套<strong>接口级模拟</strong>：只要你的 so 调用到的 API 都被它模拟了，就能跑；调用到没模拟的，就会报错或跑飞。</div></aside>

<h2 id="sec-4">U01.4 补环境：缺什么就补什么</h2>
<p>这是用 unidbg 最花时间、也最像逆向的部分。so 里常见的“环境请求”就那么几类：</p>
<div class="tbl"><table>
<thead><tr><th>请求</th><th>在真机上是谁做的</th><th>在 unidbg 里怎么补</th></tr></thead><tbody>
<tr><td><code>JNI_OnLoad</code> / <code>RegisterNatives</code></td><td>ART 调用 so 的初始化函数</td><td>重写 <code>AbstractJni</code>，提供 FindClass / GetMethodID</td></tr>
<tr><td><code>openat</code> / <code>read</code></td><td>内核转发到文件系统</td><td>重写 <code>IOResolver</code> 或 <code>SyscallHandler</code></td></tr>
<tr><td>系统属性 <code>__system_property_get</code></td><td>属性服务</td><td>在 <code>AbstractJni</code> 或符号 hook 里直接返回</td></tr>
<tr><td><code>/proc/self/maps</code>、<code>cpuinfo</code></td><td>procfs</td><td>返回一份准备好的虚拟文件内容</td></tr>
<tr><td><code>dlopen</code> / <code>dlsym</code></td><td>linker</td><td>unidbg 自带实现，缺依赖时补 so 文件</td></tr>
<tr><td><code>pthread_create</code>、信号</td><td>libc + 内核</td><td>多数情况下用同步桩替代即可</td></tr>
</tbody></table></div>
''' + code_block("补一个系统属性：直接让 __system_property_get 返回固定值", '''// 在 emulator 上挂一个符号 hook，拦截属性读取
emulator.getSyscallHandler().addIOResolver(...);   // 路径映射

// 更直接：在模块加载后，替换 __system_property_get 的实现
Symbol sym = emulator.getLibrary().findSymbolByName("__system_property_get");
emulator.getMemory().hook(sym.getAddress(), (emu, args) -> {
    // 参数：x0 = 属性名指针，x1 = 输出缓冲区
    String name = emu.readCString(args[0]);
    if ("ro.product.model".equals(name)) {
        emu.writeCString(args[1], "Pixel 6");
        return 13L;   // 返回写入长度
    }
    return 0L;
});
''') + anim_block("a_unidbg_env") + '''
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>补环境不是“把整个 Android 重写一遍”，而是<strong>只补它问你的那几句</strong>。跑起来报什么错，就去补什么；补完再跑，直到它不再问。</p>
<p>所以正确的节奏是：先让它跑，拿到第一个错误，查这个错误来自哪个调用，补上，再跑。一次补一个，别一次写五百行。</p>
</div></aside>

<h2 id="sec-5">U01.5 排错：PC 跑飞了先看哪里</h2>
<p>unidbg 的报错信息往往很简短，但位置很准。按“停在哪 → 为什么停”的顺序查，比乱改快得多。</p>
<div class="tbl"><table>
<thead><tr><th>症状</th><th>最可能的原因</th><th>处理</th></tr></thead><tbody>
<tr><td><code>Invalid memory read at 0x0</code></td><td>导入符号没解析，GOT 项为 0</td><td>看 <code>module.getNeedRelocate()</code>，补依赖 so 或实现符号</td></tr>
<tr><td><code>Unsupported syscall</code></td><td>syscall 号没有对应的 handler</td><td>继承 <code>SyscallHandler</code>，重写 <code>syscall()</code></td></tr>
<tr><td>PC 停在 <code>svc #0</code></td><td>系统调用被拦但没处理完</td><td>检查返回值与 errno 是否合理</td></tr>
<tr><td>空指针 / <code>env</code> 为 0</td><td>JNIEnv 没传进去</td><td>确认 <code>callFunction</code> 的参数表带了 env 与 jclass</td></tr>
<tr><td>死循环、一直不结束</td><td>Hook 回调没返回，或 <code>until</code> 地址设错</td><td>设一个“哨兵地址”作为 LR，让它返回时停住</td></tr>
<tr><td>结果不对但能跑完</td><td>补的环境返回值太“假”</td><td>逐项对照真机上的返回值</td></tr>
</tbody></table></div>
''' + anim_block("a_unidbg_debug") + '''
<aside class="note"><span class="note-tag">要点</span><div>排错时最有用的一句话是<strong>“它要什么，我就给什么”</strong>。不要猜它内部在干什么，先看它调了哪个 API、传了什么参数、期望什么返回值——这三件事在 Hook 里都能直接打印出来。</div></aside>

<h2 id="sec-6">U01.6 高级用法：把模拟器当显微镜</h2>
<p>模拟器最大的好处是<strong>可以停在任何一条指令上</strong>。几个常用套路：</p>
<ul>
<li><strong>指令级 trace</strong>：挂 <code>UC_HOOK_CODE</code>，把 PC 与寄存器写进日志，再按调用图归并；</li>
<li><strong>内存访问监控</strong>：挂 <code>UC_HOOK_MEM_READ</code> / <code>WRITE</code>，看算法读写了哪些表；</li>
<li><strong>算法脱壳</strong>：把解密后的字节直接 <code>mem_read</code> 出来，不必等真机 dump；</li>
<li><strong>批量跑样本</strong>：写个循环喂 10 万个输入，比在手机上跑快两个数量级；</li>
<li><strong>与 Frida 配合</strong>：真机上先用 Frida 找到函数地址与调用时机，再把这个函数搬到 unidbg 里单独跑。</li>
</ul>
''' + code_block("用 Hook 打印每条指令，定位算法入口", '''from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import UC_ARM64_REG_PC, UC_ARM64_REG_X0

def on_code(uc, address, size, user_data):
    pc = uc.reg_read(UC_ARM64_REG_PC)
    x0 = uc.reg_read(UC_ARM64_REG_X0)
    print("0x%x  x0=0x%x" % (pc, x0))

uc.hook_add(UC_HOOK_CODE, on_code)
''') + '''
<div class="tbl"><table>
<thead><tr><th>Hook 类型</th><th>触发时机</th><th>典型用途</th></tr></thead><tbody>
<tr><td><code>UC_HOOK_CODE</code></td><td>每条指令执行前</td><td>指令 trace、找循环与分支</td></tr>
<tr><td><code>UC_HOOK_MEM_READ</code></td><td>读内存时</td><td>找 S 盒、查表、密钥</td></tr>
<tr><td><code>UC_HOOK_MEM_WRITE</code></td><td>写内存时</td><td>找输出缓冲区、解密结果</td></tr>
<tr><td><code>UC_HOOK_INTR</code></td><td>发生中断或异常</td><td>拦截 svc、处理非法指令</td></tr>
</tbody></table></div>

<h2 id="sec-7">U01.7 把它放进你的逆向流程</h2>
<p>模拟执行不是替代品，它是流程里的一环。一个顺手的组合：</p>
<ol>
<li><strong>真机定位</strong>：Frida 挂上关键函数，确认“哪个 so、哪个导出函数、什么参数、什么返回值”；</li>
<li><strong>搬进模拟器</strong>：把 so 拷出来，用 unidbg 加载，调同一个函数，对比结果；</li>
<li><strong>补环境</strong>：对着报错一个个补，直到结果与真机一致；</li>
<li><strong>抽算法</strong>：用 trace 与内存 Hook 看清中间表与循环，重写成自己的实现；</li>
<li><strong>回归验证</strong>：用真机抓的 100 组输入输出，验证你的复现实现；</li>
<li><strong>回真机</strong>：把验证过的结论做成 hook 或补丁，回到真机上再测一次。</li>
</ol>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>模拟器的价值不在“省事”，在<strong>“可控”</strong>。真机上你只能看它愿意给你看的；模拟器里你可以停在任意一条指令、改任意一个寄存器、把任意一段内存读出来。</p>
<p>但也要记住它的边界：<strong>能跑 ≠ 结果对</strong>。补出来的环境如果返回值是编的，算出来的结果也是编的。所以每一步都要拿真机的输出做对照。</p>
</div></aside>

<h2 id="sec-8">U01.8 本章自测</h2>
<ul>
<li>Unicorn 和 unidbg 各自负责什么？各举一个例子。</li>
<li><code>UC_HOOK_CODE</code> 在什么时机被调用？回调里适合做重活吗？</li>
<li>PC 停在 0 或非法地址，最常见的原因是什么？</li>
<li>为什么“能跑通”不等于“结果正确”？怎么验证？</li>
<li>写一个最小的 Unicorn 脚本，执行一条 <code>add x0, x0, x1</code>。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>学 unidbg 最快的路径不是读源码，而是<strong>拿一个最简单的 so 跑通，再逐步加复杂度</strong>：纯计算函数 → 调 libc → 读文件 → 调 JNI → 遇到反调试。每一步失败的原因都很具体，修一次就多懂一块。</div></aside>
</article>
'''


def build_part():
    src = open(os.path.join(ROOT, "ch", "t03.html"), encoding="utf-8").read()
    head = src[:src.index('<article')]
    # 插入新分部导航
    head = head.replace('<a class="part" href="../part/99-appendix.html">',
                        PART_NAV + '<a class="part" href="../part/99-appendix.html">')
    body = '''<article><div class="ch-head"><span class="ch-no">模拟</span><h1>第九部 · 模拟执行：Unicorn 与 unidbg</h1><p class="ch-en">共 1 讲</p></div><p class="lead">把 so 从手机里搬出来，放进一个可以单步、可以回放、没有反调试的沙盒里跑。</p><div class="cards"><a class="card" href="../ch/u01-unicorn.html"><span class="k" style="background:#2563eb">U01</span><h3>Unicorn 与 unidbg：把 so 放进沙盒里跑</h3><p>CPU 模拟器 + Android 运行时，补环境、排错与高级用法</p></a></div></article>

</main>
<script src="../app.js"></script>
</body>
</html>
'''
    open(os.path.join(ROOT, "part", "09-unidbg.html"), "w", encoding="utf-8").write(head + body)
    print("wrote part/09-unidbg.html")


def build_chapter():
    src = open(os.path.join(ROOT, "ch", "t03.html"), encoding="utf-8").read()
    head = src[:src.index('<article')]
    head = head.replace(' class="item active" href="../ch/t03.html"', ' class="item" href="../ch/t03.html"')
    head = head.replace('<a class="part" href="../part/99-appendix.html">',
                        PART_NAV + '<a class="part" href="../part/99-appendix.html">')
    head = head.replace('<a class="item" href="../ch/a01.html">',
                        PART_ITEM + '<a class="item" href="../ch/a01.html">')
    pager = ('<div class="pager"><a href="t03.html"><span class="dir">上一讲</span>T03 训练营三：做一次完整的“隐藏 → 检测 → 改进”循环</a>'
             '<a href="a01.html" style="text-align:right"><span class="dir">下一讲</span>A01 附录 A · 全书速查表</a></div>')
    tail = '''
</main>
<script src="../app.js"></script>
</body>
</html>
'''
    open(os.path.join(ROOT, "ch", "u01-unicorn.html"), "w", encoding="utf-8").write(head + ARTICLE + pager + tail)
    print("wrote ch/u01-unicorn.html")


def patch_nav():
    targets = [os.path.join(ROOT, "ch", f) for f in os.listdir(os.path.join(ROOT, "ch")) if f.endswith(".html")]
    targets += [os.path.join(ROOT, "part", f) for f in os.listdir(os.path.join(ROOT, "part")) if f.endswith(".html")]
    targets.append(os.path.join(ROOT, "index.html"))
    changed = 0
    for p in targets:
        if p.endswith("09-unidbg.html") or p.endswith("u01-unicorn.html"):
            continue
        s = open(p, encoding="utf-8").read()
        if "09-unidbg.html" in s:
            continue
        prefix = "./" if p.endswith("index.html") else "../"
        anchor = '<a class="part" href="%spart/99-appendix.html">' % prefix
        if anchor not in s:
            print("no anchor:", p)
            continue
        nav = ('<a class="part" href="%spart/09-unidbg.html">第九部 · 模拟执行：Unicorn 与 unidbg</a>\n'
               '<a class="item" href="%sch/u01-unicorn.html"><span class="num">U01</span>Unicorn 与 unidbg：把 so 放进沙盒里跑</a>\n'
               % (prefix, prefix))
        s = s.replace(anchor, nav + anchor)
        open(p, "w", encoding="utf-8").write(s)
        changed += 1
    print("nav patched:", changed)


def patch_pagers():
    # t03 下一页改为 u01；a01 上一页改为 u01
    p = os.path.join(ROOT, "ch", "t03.html")
    s = open(p, encoding="utf-8").read()
    s = s.replace('<a href="a01.html" style="text-align:right"><span class="dir">下一讲</span>A01 附录 A · 全书速查表</a>',
                  '<a href="u01-unicorn.html" style="text-align:right"><span class="dir">下一讲</span>U01 Unicorn 与 unidbg：把 so 放进沙盒里跑</a>')
    open(p, "w", encoding="utf-8").write(s)
    p = os.path.join(ROOT, "ch", "a01.html")
    s = open(p, encoding="utf-8").read()
    s = s.replace('<a href="t03.html"><span class="dir">上一讲</span>T03 训练营三：做一次完整的“隐藏 → 检测 → 改进”循环</a>',
                  '<a href="u01-unicorn.html"><span class="dir">上一讲</span>U01 Unicorn 与 unidbg：把 so 放进沙盒里跑</a>')
    open(p, "w", encoding="utf-8").write(s)
    print("pagers patched")


if __name__ == "__main__":
    build_part()
    build_chapter()
    patch_nav()
    patch_pagers()
