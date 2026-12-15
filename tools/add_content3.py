# -*- coding: utf-8 -*-
"""第三批：向 8 个章节追加“深入”小节 + 新动图播放器。"""
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM_INDEX = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))

ADDITIONS = {
    "ch/04.html": (
        "深入：root 检测的四类线索",
        """
<p>App 判断设备是否 root，从来不是只看一个文件。它会把多条<strong>弱信号</strong>凑到一起：路径是否存在、系统属性是否异常、进程列表里有没有可疑进程、挂载表里有没有额外挂载。单独一条都可能是误报，凑齐几条就很难解释成正常设备了。</p>
<div class="tbl"><table>
<thead><tr><th>线索</th><th>具体查什么</th><th>误报来源</th></tr></thead><tbody>
<tr><td>路径</td><td>su、magisk、busybox 是否可执行</td><td>某些 ROM 自带 su 占位</td></tr>
<tr><td>属性</td><td>ro.debuggable、ro.secure</td><td>工程机本来就是这样</td></tr>
<tr><td>进程</td><td>/proc 下的已知 root 进程</td><td>同名进程可能无关</td></tr>
<tr><td>挂载</td><td>mountinfo 中的 overlay / bind</td><td>容器化环境也有</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>对抗检测的关键不是“把某一项藏掉”，而是<strong>让多条信号一致地指向“正常”</strong>。只藏路径、属性照旧，检测方换一条线索就绕回去了。</div></aside>
""",
        "a_rootdetect",
    ),
    "ch/11.html": (
        "深入：注入检测——痕迹都留在哪",
        """
<p>注入方要进入目标进程，必然会在某些地方留下痕迹：<code>maps</code> 里多出的 so、线程列表里特征明显的线程名、<code>/proc/self/status</code> 里非零的 <code>TracerPid</code>、代码段首字节被替换成断点指令。</p>
<p>检测方的思路就是把这些痕迹逐条排查。真正难缠的检测不是“找到一条就报”，而是<strong>多条交叉验证</strong>：单条命中先记为可疑，再结合其他信号确认，降低误报。</p>
<div class="tbl"><table>
<thead><tr><th>痕迹</th><th>怎么看</th><th>隐藏方怎么应对</th></tr></thead><tbody>
<tr><td>陌生 so</td><td>读 maps 比对白名单</td><td>改名、抹掉路径、自定义 linker</td></tr>
<tr><td>线程名</td><td>枚举 /proc/self/task</td><td>改线程名</td></tr>
<tr><td>TracerPid</td><td>读 status</td><td>避免长驻 ptrace</td></tr>
<tr><td>断点指令</td><td>读代码段首字节</td><td>改回原指令或改用硬件断点</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>检测与隐藏看的是同一份“进程地图”。理解了 <code>maps</code>、线程、寄存器这些结构，两边的方法其实是同一套知识的正反两面。</div></aside>
""",
        "a_injectdetect",
    ),
    "ch/f03-java.html": (
        "深入：Java.perform 的等待时机",
        """
<p><code>Java.perform(fn)</code> 的回调不会立刻执行。它要等两件事：<strong>ART 运行时就绪</strong>，以及<strong>类加载器可用</strong>。在这之前调用 <code>Java.use</code> 之类的接口，拿不到类，脚本会直接报错。</p>
<p>Frida 的做法是把回调挂到 Java 线程的待执行队列上：等 Java 线程开始处理消息、运行时已经初始化完成，再取出回调执行。这就是为什么脚本里写在 <code>Java.perform</code> 内的代码，总是“稍后才跑”。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>状态</th><th>能否操作 Java 对象</th></tr></thead><tbody>
<tr><td>脚本刚加载</td><td>native 层已初始化</td><td>不能</td></tr>
<tr><td>Java.perform 已调用</td><td>回调在队列中等待</td><td>不能</td></tr>
<tr><td>ART 就绪、类加载器可用</td><td>Java 线程开始调度</td><td>可以</td></tr>
<tr><td>回调执行</td><td>在 Java 线程上运行</td><td>可以，可挂 hook</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>在 <code>Java.perform</code> 之外调用 Java 相关接口，会得到“Java 还没就绪”一类的错误。把 Java 层的操作统一放进回调里，是最稳的写法。</div></aside>
""",
        "a_fridajava",
    ),
    "ch/f04-webservice.html": (
        "深入：Frida server 的 IPC 通道",
        """
<p>frida-server 跑在设备上，host 通过 adb 端口连过来，两边靠一条<strong>控制通道</strong>通信。host 发指令，server 在目标进程里执行，结果再沿同一条连接回传。</p>
<p>会话（session）是这条通道上的一个上下文：attach 到目标进程时创建，detach 时销毁。脚本源码通过会话下发，在目标进程的 JS 线程上编译执行；脚本里的 <code>send</code> 与 host 侧的 <code>on('message')</code> 也是走这条通道。</p>
<div class="tbl"><table>
<thead><tr><th>对象</th><th>作用</th><th>生命周期</th></tr></thead><tbody>
<tr><td>连接</td><td>host ↔ server 的传输层</td><td>整个调试期间</td></tr>
<tr><td>会话</td><td>一次 attach 的上下文</td><td>attach → detach</td></tr>
<tr><td>脚本</td><td>运行在目标进程的 JS 代码</td><td>load → unload</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>排查“脚本没反应”，先分清是哪一层出了问题：连不上是传输层，attach 失败是会话层，脚本报错才是脚本层。三层分开看，定位会快很多。</div></aside>
""",
        "a_fridaipc",
    ),
    "ch/f05-patch.html": (
        "深入：avc denied 日志怎么读",
        """
<p>SELinux 拒绝一次访问时，会在审计日志里留下一条 <code>avc: denied</code>。这条日志信息量很大：<strong>谁</strong>（scontext）、<strong>对谁</strong>（tcontext）、<strong>做什么</strong>（tclass + perm），全都写清楚了。</p>
<p>拿到日志后要判断的是：这是策略里缺一条规则，还是这次访问本来就该被拒绝？前者需要补规则或调整上下文，后者说明路径选错了，得换一条允许的路径。</p>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>含义</th><th>怎么用</th></tr></thead><tbody>
<tr><td>scontext</td><td>发起方的安全上下文</td><td>确认是哪个域</td></tr>
<tr><td>tcontext</td><td>目标的安全上下文</td><td>确认被访问的对象类型</td></tr>
<tr><td>tclass</td><td>对象类别（file、process…）</td><td>判断访问的是哪类资源</td></tr>
<tr><td>perm</td><td>被拒绝的具体权限</td><td>决定补哪条 allow 规则</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>不要看到 denied 就急着加 <code>allow</code>。先确认<strong>这次访问是不是必要的</strong>：如果是路径选错了，换路径比放宽策略更稳，也不会引入新的攻击面。</div></aside>
""",
        "a_fridaselinux",
    ),
    "ch/f06-pthread.html": (
        "深入：Interceptor 的 trampoline 机制",
        """
<p>Frida 的 <code>Interceptor.attach</code> 在内存里改指令：把目标函数入口改写为一条跳转，指向分配好的 trampoline；原来的入口指令被搬到 trampoline 里保存。</p>
<p>调用发生时，先进入 JS 侧的 <code>onEnter</code>；它返回后，经 trampoline 执行原函数代码；原函数返回时执行 <code>onLeave</code>，这时还能修改返回值。整个流程不需要重新编译目标，也不需要它的源码。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>做什么</th><th>可干预的点</th></tr></thead><tbody>
<tr><td>attach</td><td>改写入口、分配 trampoline</td><td>选择 hook 时机</td></tr>
<tr><td>onEnter</td><td>调用前执行</td><td>改参数、记录调用</td></tr>
<tr><td>原函数</td><td>经 trampoline 执行</td><td>—</td></tr>
<tr><td>onLeave</td><td>返回前执行</td><td>改返回值</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>trampoline 需要可执行内存。Android 上内存权限管得严，分配失败会表现为 attach 直接失败——先确认目标进程的内存布局与权限。</div></aside>
""",
        "a_fridahook",
    ),
    "ch/k01-fork.html": (
        "深入：fork 的写时复制",
        """
<p><code>fork</code> 创建子进程时，并不会把父进程的内存整块拷一遍。内核做的是<strong>复制页表</strong>，把父子共享的物理页标记为只读，并打上写时复制（COW）标记。这样 fork 本身很快，内存占用也不翻倍。</p>
<p>直到某一方尝试写入某一页，才会触发缺页异常；内核这时才真正复制那一页，把写操作落到新页上。所以“fork 之后子进程改了变量、父进程不受影响”，本质上是写的时候才分开的。</p>
<div class="tbl"><table>
<thead><tr><th>时刻</th><th>物理页状态</th><th>发生了什么</th></tr></thead><tbody>
<tr><td>fork 之后</td><td>父子共享、只读</td><td>只复制页表</td></tr>
<tr><td>一方写入</td><td>触发缺页</td><td>复制该页，改为可写</td></tr>
<tr><td>此后</td><td>各自独立</td><td>互不影响</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>zygote 预加载大量 framework 类后 fork 出 App，靠的就是 COW：共享的只读页不复制，只有真正被写的页才分离。这是 Android 启动速度的关键设计之一。</div></aside>
""",
        "a_fork",
    ),
    "ch/13-binder.html": (
        "深入：一次 Binder 调用的数据路径",
        """
<p>客户端调用 <code>transact</code>，最终落到一次 <code>ioctl</code>。内核按 handle 查表找到目标 <code>binder_node</code> 与对应进程，把参数数据拷贝进目标进程的 <code>mmap</code> 映射区，再唤醒目标进程里等待的 Binder 线程。</p>
<p>目标处理完把结果写回，客户端从 <code>ioctl</code> 返回继续执行。整个过程里，数据只被拷贝一次——这就是 Binder 常说的“一次拷贝”。</p>
<div class="tbl"><table>
<thead><tr><th>步骤</th><th>谁在做</th><th>关键动作</th></tr></thead><tbody>
<tr><td>transact</td><td>客户端</td><td>发起 ioctl</td></tr>
<tr><td>查节点</td><td>Binder 驱动</td><td>按 handle 找目标进程</td></tr>
<tr><td>拷贝数据</td><td>驱动</td><td>写入目标 mmap 区</td></tr>
<tr><td>唤醒线程</td><td>驱动</td><td>目标线程处理事务</td></tr>
<tr><td>返回结果</td><td>目标 → 客户端</td><td>写回并唤醒</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>Binder 事务有大小限制（通常约 1MB 的缓冲区）。传大数据时要么分片，要么改用 <code>ashmem</code>/文件描述符传递，直接塞进 transaction 会失败。</div></aside>
""",
        "a_binder_ipc",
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
