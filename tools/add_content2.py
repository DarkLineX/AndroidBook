# -*- coding: utf-8 -*-
"""第二批：向 8 个章节追加“深入”小节 + 新动图播放器。"""
import json, os, re, html, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM_INDEX = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))

ADDITIONS = {
    "ch/03-tee.html": (
        "深入：一次 Key Attestation 的完整验证链",
        """
<p>Key Attestation 要回答的问题只有一个：<strong>“这把密钥，是不是真的长在一台未被篡改的设备上？”</strong> 它的做法是把设备状态编码进证书，再用一条可信的证书链把这个声明签出来。</p>
<p>验证方拿到证书链后，从 Google 根证书开始逐级验签，确认中间证书确实由厂商签发，再检查叶子证书里的 challenge、设备锁定状态与指纹信息是否与预期一致。任何一级对不上，整条链就失去意义。</p>
<div class="tbl"><table>
<thead><tr><th>层级</th><th>谁持有私钥</th><th>验证方关心什么</th></tr></thead><tbody>
<tr><td>Google 根</td><td>Google</td><td>是否来自可信根</td></tr>
<tr><td>厂商 Attestation Key</td><td>OEM / TEE 厂商</td><td>是否被吊销、是否覆盖该机型</td></tr>
<tr><td>设备叶子证书</td><td>设备 TEE</td><td>challenge 是否匹配、状态位是否可信</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>验证方真正信任的不是“证书看起来对”，而是<strong>根证书 + 逐级验签 + challenge 绑定</strong>三件事同时成立。缺了 challenge，旧证书可以被重放。</div></aside>
""",
        "a_tee",
    ),
    "ch/k04-file.html": (
        "深入：一次 open 的路径查找过程",
        """
<p>用户态调用 <code>open("/data/local/tmp/x")</code>，内核要做的第一件事是<strong>把路径字符串变成一个 inode</strong>。这个过程叫路径解析：从根目录出发，按 <code>/</code> 拆出每个分量，逐级查 dentry。</p>
<p>每一级都先查 <strong>dentry cache</strong>。命中就直接拿到下一级的 dentry，不必访问文件系统；未命中才去调用具体文件系统的查找方法，并把结果放回缓存。走到最后一级，dentry 指向 inode，内核据此创建 <code>struct file</code> 并分配 fd。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>做什么</th><th>代价</th></tr></thead><tbody>
<tr><td>逐级下钻</td><td>按 / 拆分路径分量</td><td>路径越深越慢</td></tr>
<tr><td>查 dentry 缓存</td><td>命中复用，未命中查文件系统</td><td>冷路径要走磁盘</td></tr>
<tr><td>取 inode</td><td>dentry → inode</td><td>可能触发读盘</td></tr>
<tr><td>创建 file</td><td>分配 fd 并返回</td><td>受 fd 上限约束</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>为什么删掉文件后空间没释放？因为进程还拿着 <code>struct file</code>，inode 引用计数没归零。路径解析和引用计数是两套东西：路径没了，inode 还在。</div></aside>
""",
        "a_vfs",
    ),
    "ch/k05-printk.html": (
        "深入：kprobe 与 ftrace 的探针机制",
        """
<p>内核里想“在某个函数上打个点”，有两条常见路径。<strong>ftrace</strong> 依赖编译期在函数入口预留的调用点，开销小，但只能覆盖被插桩的函数；<strong>kprobe</strong> 则能在运行时对任意函数下探针，代价是要临时改写指令。</p>
<p>kprobe 的做法是：保存目标地址处的原指令，写入一条断点指令。CPU 执行到这里触发异常，处理器找到对应的 kprobe，调用注册的 <code>pre_handler</code>；之后单步执行原指令，再恢复现场，函数继续正常跑。</p>
<div class="tbl"><table>
<thead><tr><th>方式</th><th>原理</th><th>适用</th></tr></thead><tbody>
<tr><td>ftrace</td><td>编译期调用点 + 运行时开关</td><td>函数级追踪，开销低</td></tr>
<tr><td>kprobe</td><td>运行时写入断点指令</td><td>任意函数、可读寄存器</td></tr>
<tr><td>tracepoint</td><td>内核预置的静态事件点</td><td>稳定、语义明确</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>kprobe 的回调运行在被打断的上下文里，不能睡眠、不能做耗时操作。回调里只做“记录与判断”，真正的处理放到别处。</div></aside>
""",
        "a_ftrace",
    ),
    "ch/l02-artmethod.html": (
        "深入：LSPlant 的 trampoline 与调用原方法",
        """
<p>替换 <code>entry_point</code> 只是第一步。hook 实现里常常需要“先调原方法，再处理返回值”，这就要求我们能找回原来的入口。LSPlant 的做法是：<strong>保存原入口指针</strong>，并生成一小段 trampoline 桩代码作为中转。</p>
<p>调用发生时，控制流进入 hook 实现；需要调原方法时，经 trampoline 跳回保存的原入口。trampoline 的意义在于把“调用原方法”这件事变成一个稳定的可调用目标，而不必在 hook 代码里直接持有裸地址。</p>
<div class="tbl"><table>
<thead><tr><th>步骤</th><th>动作</th><th>目的</th></tr></thead><tbody>
<tr><td>保存原入口</td><td>记下 entry_point 原值</td><td>以后还能调原方法</td></tr>
<tr><td>分配 trampoline</td><td>生成可执行桩代码</td><td>提供稳定的回调入口</td></tr>
<tr><td>替换入口</td><td>entry_point 指向 hook</td><td>接管调用</td></tr>
<tr><td>回调原入口</td><td>跳回保存的地址</td><td>执行原始逻辑</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>trampoline 需要可执行内存。Android 上 W^X 策略严格，分配时要走框架提供的可执行内存接口，否则会直接触发 SELinux 拒绝。</div></aside>
""",
        "a_trampoline",
    ),
    "ch/m04-cpu.html": (
        "深入：单步追踪的代价与适用场景",
        """
<p>单步追踪的原理很直接：在目标线程的 PSTATE 里置位单步标志，CPU 每执行完一条指令就陷入一次调试异常。处理器读 PC 与寄存器，记录轨迹，再放行下一条。</p>
<p>代价也很直接：<strong>每条指令都要陷入一次</strong>。一段几百条指令的函数，就会产生几百次异常；高频函数上根本跑不动。所以单步适合“短路径、看得细”的场景：确认某几条指令的实际执行顺序，或者验证一个分支到底走没走。</p>
<div class="tbl"><table>
<thead><tr><th>场景</th><th>是否适合单步</th><th>原因</th></tr></thead><tbody>
<tr><td>验证几条指令的执行顺序</td><td>适合</td><td>路径短，异常次数可控</td></tr>
<tr><td>追踪一个高频函数</td><td>不适合</td><td>异常开销压垮性能</td></tr>
<tr><td>定位分支走向</td><td>适合</td><td>只需看 PC 序列</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>单步期间目标线程处于被调试状态，其他线程可能继续运行。要得到干净的轨迹，得先确认其他线程不会干扰目标状态，否则读到的 PC 序列会夹杂噪声。</div></aside>
""",
        "a_singlestep",
    ),
    "ch/m07-oem.html": (
        "深入：Chrome 多开的三层隔离",
        """
<p>让多个 Chrome 实例同时跑、互不干扰，靠的不是“改个包名”这么简单。真正的隔离发生在三层：<strong>Android user profile</strong>、<strong>应用数据目录</strong>、<strong>进程与调试端口</strong>。</p>
<p>每个实例跑在独立的 user 下，CE/DE 存储天然分开；主进程带着自己的 profile 参数启动，派生的渲染进程继承同一上下文；CDP 调试端口各用各的，避免互相抢占。三层里任何一层没分开，都会出现“串号”或“端口冲突”。</p>
<div class="tbl"><table>
<thead><tr><th>隔离层</th><th>做法</th><th>没分开的后果</th></tr></thead><tbody>
<tr><td>User profile</td><td>每个实例独立 Android user</td><td>数据互相可见</td></tr>
<tr><td>数据目录</td><td>独立 CE/DE 存储</td><td>Cookie、缓存串在一起</td></tr>
<tr><td>进程与端口</td><td>独立主进程、独立 CDP 端口</td><td>调试端口冲突</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>多开之后排查问题，先确认“当前这个实例到底跑在哪个 user 下”。很多“配置不生效”的怪现象，其实是改到了另一个实例的目录。</div></aside>
""",
        "a_chrome",
    ),
    "ch/f02-gumjs.html": (
        "深入：GumJS 的事件循环与 setImmediate",
        """
<p>Frida 的 GumJS 脚本跑在一个独立的 JS 线程上，用 QuickJS 或 V8 执行。脚本里的 <code>setImmediate</code> 并不会立刻执行回调，而是把回调<strong>放进待执行队列</strong>，等当前这段同步代码跑完、事件循环回到调度点时再取出来执行。</p>
<p>这解释了一个常见困惑：为什么在 hook 回调里调 <code>setImmediate</code>，回调总是在“下一拍”才跑。因为 hook 回调本身就在 JS 线程上执行，它没让出之前，事件循环没有机会取下一个任务。</p>
<div class="tbl"><table>
<thead><tr><th>写法</th><th>执行时机</th><th>注意</th></tr></thead><tbody>
<tr><td>直接调用</td><td>立刻，在当前调用栈内</td><td>可能重入、可能阻塞 hook</td></tr>
<tr><td>setImmediate</td><td>当前脚本让出后</td><td>不是“立刻”，是“下一拍”</td></tr>
<tr><td>setTimeout</td><td>指定延时后</td><td>受事件循环负载影响</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>hook 回调里做重活会拖慢目标线程，甚至引发 ANR。把耗时逻辑丢给 <code>setImmediate</code> 或独立线程，是保证目标流畅的常用手法。</div></aside>
""",
        "a_gumjs",
    ),
    "ch/l03-hookitem.html": (
        "深入：为什么 hook 之后必须 deopt",
        """
<p>ART 会把热点方法 JIT 编译成机器码，调用点里可能已经<strong>内联了旧的入口地址</strong>。这时你改了 <code>ArtMethod</code> 的 <code>entry_point</code>，但已编译的调用点并不会自动跟着变——它还是跳向旧代码。</p>
<p>所以修改入口之后要触发 <strong>deopt（去优化）</strong>：标记这个方法需要回退，ART 丢弃已编译的机器码，让它回到解释执行。下一次调用经解释器重新解析入口，才会走进新的 hook 实现。</p>
<div class="tbl"><table>
<thead><tr><th>现象</th><th>原因</th><th>处理</th></tr></thead><tbody>
<tr><td>hook 已装但没生效</td><td>调用点内联了旧入口</td><td>触发 deopt</td></tr>
<tr><td>部分调用走了 hook</td><td>有的调用点已编译、有的没</td><td>确认 deopt 覆盖到</td></tr>
<tr><td>首次调用正常、后续失效</td><td>方法又被 JIT 编译</td><td>禁用编译或重复 deopt</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>“hook 没生效”不一定是 hook 写错了，先确认<strong>目标方法是不是已经被 JIT 编译过</strong>。在 hook 前后对比一下 <code>entry_point</code> 的实际值与调用走向，比反复改代码更快定位。</div></aside>
""",
        "a_deopt",
    ),
}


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


def apply():
    changed = []
    for rel, (title, body, key) in ADDITIONS.items():
        path = os.path.join(ROOT, rel)
        s = open(path, encoding="utf-8").read()
        if key in s:
            print("skip (already has", key, "):", rel)
            continue
        idx = s.rfind("</article>")
        if idx < 0:
            print("no </article>:", rel)
            continue
        block = '\n<h2>%s</h2>\n%s\n%s\n' % (title, body.strip(), anim_block(key))
        s = s[:idx] + block + s[idx:]
        open(path, "w", encoding="utf-8").write(s)
        changed.append(rel)
    print("changed:", len(changed))
    for c in changed:
        print(" -", c)


if __name__ == "__main__":
    apply()
