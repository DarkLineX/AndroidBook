# -*- coding: utf-8 -*-
"""第四批：向剩余章节追加“深入”小节 + 动图播放器。"""
import json, os, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM_INDEX = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))

ADDITIONS = {
    "ch/16.html": (
        "深入：一个 hook 脚本的最小骨架",
        """
<p>不管脚本多复杂，骨架都是这五步：<code>Java.perform</code> 等运行时 → <code>Java.use</code> 拿类 → <code>overload</code> 取方法 → <code>implementation</code> 替换 → 调用原方法并返回。先跑通骨架，再往里填业务逻辑，比一上来堆满代码更容易定位问题。</p>
<div class="code"><pre><code>Java.perform(function () {
  var Cls = Java.use("com.example.Target");
  Cls.check.implementation = function (a, b) {
    console.log("arg:", a, b);
    var r = this.check(a, b);   // 调用原逻辑
    return true;                // 修改返回值
  };
});</code></pre><button class="copy">复制</button></div>
<aside class="note"><span class="note-tag">要点</span><div>在 <code>implementation</code> 里调用 <code>this.check(...)</code> 要小心：不传对参数签名会递归到自身。用 <code>overload</code> 明确签名，或先保存原始实现再调用。</div></aside>
""",
        "a_hookscript",
    ),
    "ch/d03.html": (
        "深入：高级检测的三层节奏",
        """
<p>Promon 这类方案不会只调用一个 API。它把检测拆成三层：<strong>环境层</strong>看设备是否被 root、被注入、被调试；<strong>时机层</strong>在关键调用前后各采一次状态做对比；<strong>行为层</strong>观察时序抖动、调用频率、异常调用栈。</p>
<p>对抗时先看懂这条判定链，再逐层处理：只改环境层，时机层一对比就露馅；只改时机层，行为层又能看出异常。逐层对齐才是正解。</p>
<div class="tbl"><table>
<thead><tr><th>层</th><th>看什么</th><th>对抗切入点</th></tr></thead><tbody>
<tr><td>环境层</td><td>root、注入、调试器</td><td>让多条信号一致</td></tr>
<tr><td>时机层</td><td>调用前后状态差异</td><td>保证状态在关键窗口内一致</td></tr>
<tr><td>行为层</td><td>时序、频率、异常栈</td><td>避免特征性的时序抖动</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>检测方的层越多，越不能“只堵一处”。先画出它的判定链，再决定从哪层下手，效率比逐条试 API 高得多。</div></aside>
""",
        "a_promon",
    ),
    "ch/f08-glib.html": (
        "深入：线程名为什么是检测点",
        """
<p>Frida 创建的线程默认带有 <code>gum-js-loop</code>、<code>gmain</code> 这类特征名。检测方只要枚举 <code>/proc/self/task/*/comm</code>，就能把这些名字与已知特征列表比对，一抓一个准。</p>
<p>线程名本身是弱信号，但枚举成本极低。改名的收益很直接：把特征线程名写成普通名字，就能让这条信号失效。</p>
<div class="tbl"><table>
<thead><tr><th>步骤</th><th>操作</th><th>验证方式</th></tr></thead><tbody>
<tr><td>枚举</td><td>读 /proc/self/task/*/comm</td><td>列出全部线程名</td></tr>
<tr><td>匹配</td><td>与特征列表比对</td><td>确认命中项</td></tr>
<tr><td>改名</td><td>写 comm 覆盖原值</td><td>再次枚举确认</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>改名是“减少信号”，不是“消灭信号”。线程名之外，maps、TracerPid 等线索也要一并处理，否则检测方换一条线索照样能发现。</div></aside>
""",
        "a_glibc_thread",
    ),
    "ch/f09-relocation.html": (
        "深入：重定位的五个动作",
        """
<p>自定义 linker 的核心工作就是重定位：读 ELF 建立映射 → 递归加载依赖 → 查符号 → 算运行时地址（基址 + 偏移）→ 写回 GOT 或重定位表。</p>
<p>把这几步拆开看，每一步都有对应的数据结构：程序头、依赖表、符号表、重定位表。理解了这些结构，linker 就不再神秘。</p>
<div class="tbl"><table>
<thead><tr><th>动作</th><th>涉及结构</th><th>常见问题</th></tr></thead><tbody>
<tr><td>加载映射</td><td>ELF 头、程序头</td><td>段权限不对</td></tr>
<tr><td>解析依赖</td><td>依赖表</td><td>循环依赖</td></tr>
<tr><td>查符号</td><td>符号表</td><td>符号未定义</td></tr>
<tr><td>算地址</td><td>基址 + 偏移</td><td>基址算错</td></tr>
<tr><td>回填</td><td>GOT / 重定位表</td><td>页保护未改可写</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>回填 GOT 前要确认目标页可写，否则会触发段错误。很多“linker 崩溃”的根因就是忘了改页保护。</div></aside>
""",
        "a_relocation",
    ),
    "ch/f10-bionic.html": (
        "深入：结构体偏移怎么跨版本适配",
        """
<p>bionic 的线程结构体在不同 Android 版本里字段布局会变，写死偏移很容易在升级后失效。稳妥的做法是<strong>用特征字段反推偏移</strong>：先拿到线程指针，在结构体内找 tid、栈地址这类可辨识的值，反推出字段位置，再与 <code>/proc/self/task</code> 的数据对照校验。</p>
<div class="tbl"><table>
<thead><tr><th>步骤</th><th>做什么</th><th>校验点</th></tr></thead><tbody>
<tr><td>取指针</td><td>pthread_self</td><td>地址非空</td></tr>
<tr><td>找特征</td><td>扫描 tid、栈地址</td><td>值合理</td></tr>
<tr><td>反推偏移</td><td>定位字段位置</td><td>与 /proc 对照</td></tr>
<tr><td>使用</td><td>读写目标字段</td><td>结果一致</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>特征扫描比硬编码偏移多花一点启动时间，但换版本时不用重新找偏移。工程上这笔账通常划算。</div></aside>
""",
        "a_bionic_thread",
    ),
    "ch/f11-maps.html": (
        "深入：maps 隐藏要处理哪些项",
        """
<p>隐藏 maps 不是改一行字符串。陌生 so、带特征的路径、可执行的匿名映射段，都是检测方会重点看的地方。处理时既要让可疑项消失，也要让剩下的内容<strong>逻辑自洽</strong>——地址范围、权限、偏移之间不能互相矛盾。</p>
<div class="tbl"><table>
<thead><tr><th>项</th><th>为什么可疑</th><th>处理思路</th></tr></thead><tbody>
<tr><td>陌生 so</td><td>不在系统白名单</td><td>改名或合并进合理映射</td></tr>
<tr><td>特征路径</td><td>路径里带工具名</td><td>抹掉路径来源</td></tr>
<tr><td>匿名可执行段</td><td>来源不明的可执行内存</td><td>让其来源可解释</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>验证时要换多种读取方式：<code>/proc/self/maps</code>、<code>dl_iterate_phdr</code>、系统调用直读。只处理一种读取路径，另一种照样暴露。</div></aside>
""",
        "a_maps_hide",
    ),
    "ch/l05-native.html": (
        "深入：从数据流改源头，而不是事后打补丁",
        """
<p>设备标识、路径标识这类字符串，往往在多个地方被生成、透传、消费。逐个去改“结果”，很容易漏掉某条路径。更稳的做法是顺着数据流找到<strong>源头函数</strong>，在那里统一做泛化，再验证所有消费方读到的结果一致。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>做什么</th><th>风险</th></tr></thead><tbody>
<tr><td>定位源头</td><td>找生成标识的函数</td><td>找错函数</td></tr>
<tr><td>梳理消费方</td><td>谁读、谁比对</td><td>漏掉缓存副本</td></tr>
<tr><td>改造生成</td><td>统一泛化逻辑</td><td>格式不合法</td></tr>
<tr><td>回归</td><td>重跑检测用例</td><td>遗漏边界</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>泛化后的值要满足下游对格式的要求（长度、字符集、校验位），否则会引入新的异常，反而暴露问题。</div></aside>
""",
        "a_string_generalize",
    ),
    "ch/l07-generated.html": (
        "深入：先分清接口变更还是行为变更",
        """
<p>Android 版本升级后出问题，第一步是分类：是<strong>接口不存在了</strong>（符号、导出没了），还是<strong>行为变了</strong>（返回值、调用时序不同）。两者修法完全不同：前者要加兼容分支，后者要重新对齐逻辑。</p>
<div class="tbl"><table>
<thead><tr><th>现象</th><th>根因</th><th>修法</th></tr></thead><tbody>
<tr><td>符号找不到</td><td>接口变更</td><td>按版本选不同符号</td></tr>
<tr><td>返回值不同</td><td>行为变更</td><td>对齐新语义</td></tr>
<tr><td>时序不同</td><td>行为变更</td><td>调整等待时机</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>先把问题稳定复现，再动代码。没有稳定复现就改，改完也无法确认是否真的修好。</div></aside>
""",
        "a_jvmti",
    ),
    "ch/l09-classloader.html": (
        "深入：差分与侧信道——看“之后有什么不同”",
        """
<p>侧信道不直接问“你做了什么”，而是看间接痕迹：时序、内存、调用频率。结构差分则是在操作前后各采一次结构快照，逐字段比较，找出异常变化。</p>
<p>这类检测的难点在<strong>基线</strong>：基线本身要稳定，否则正常波动会被误判。检测方通常会对同一状态多次采样取中位数，再设一个合理的阈值。</p>
<div class="tbl"><table>
<thead><tr><th>方法</th><th>看什么</th><th>误报来源</th></tr></thead><tbody>
<tr><td>结构差分</td><td>两次快照的字段差异</td><td>基线不稳定</td></tr>
<tr><td>时序侧信道</td><td>调用耗时变化</td><td>系统负载波动</td></tr>
<tr><td>内存侧信道</td><td>分配与访问模式</td><td>GC 干扰</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>对抗侧信道的关键是“让差异回到正常波动范围内”，而不是让差异完全为零——零差异本身也可能不自然。</div></aside>
""",
        "a_sidechannel",
    ),
    "ch/l10-hook.html": (
        "深入：验证矩阵怎么搭",
        """
<p>每条结论都要配一个最小可复现用例，而且<strong>正反两面都要跑</strong>：正例确认生效，反例确认不误触发。最后把输出、日志与差异存档，作为证据。</p>
<div class="tbl"><table>
<thead><tr><th>用例类型</th><th>目的</th><th>通过标准</th></tr></thead><tbody>
<tr><td>正例</td><td>确认功能生效</td><td>预期结果出现</td></tr>
<tr><td>反例</td><td>确认无误触发</td><td>不应变化的地方没变</td></tr>
<tr><td>回归</td><td>确认没改坏旧行为</td><td>旧用例全部通过</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>“跑一遍没报错”不等于验证通过。要有明确的预期值，并能把实际输出与预期逐条对照。</div></aside>
""",
        "a_verify_matrix",
    ),
    "ch/l08-moving.html": (
        "深入：把版本差异收敛到最薄的一层",
        """
<p>跨版本适配最怕“到处 if”。更清晰的结构是分三层：<strong>接口层</strong>保持跨版本不变，<strong>行为层</strong>封装具体实现，<strong>策略层</strong>只做版本判断与选择。这样新增一个版本，只需要在策略层加一个分支。</p>
<div class="tbl"><table>
<thead><tr><th>层</th><th>职责</th><th>版本相关</th></tr></thead><tbody>
<tr><td>接口层</td><td>对外暴露稳定接口</td><td>否</td></tr>
<tr><td>行为层</td><td>具体实现细节</td><td>部分</td></tr>
<tr><td>策略层</td><td>版本判断与选择</td><td>是</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>判断版本的代码集中在策略层，回归时也只需在各版本上跑同一套用例，验证成本可控。</div></aside>
""",
        "a_layer_adapt",
    ),
    "ch/m02-maps.html": (
        "深入：从内核看一个进程的地址空间",
        """
<p>内核视角下，进程的内存不是一张平坦的表。入口是 <code>task_struct</code>，顺着 <code>mm_struct</code> 拿到内存描述符，再遍历 <strong>VMA 树</strong>，得到全部虚拟内存区域及其权限、偏移、文件映射。</p>
<p>用户态读到的 <code>maps</code>，其实就是这棵 VMA 树的一种文本投影。理解了 VMA，再看 maps 里的每一行，就知道它对应内核里的哪个结构。</p>
<div class="tbl"><table>
<thead><tr><th>层级</th><th>结构</th><th>看什么</th></tr></thead><tbody>
<tr><td>进程</td><td>task_struct</td><td>入口</td></tr>
<tr><td>内存</td><td>mm_struct</td><td>地址空间</td></tr>
<tr><td>区域</td><td>VMA 树</td><td>权限、偏移、文件</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>内核模块做观测时，遍历 VMA 树是拿地址空间信息的标准方式；与用户态 maps 对照，可以验证读到的是否一致。</div></aside>
""",
        "a_maps_observe",
    ),
    "ch/p02.html": (
        "深入：先建 IR，再在 IR 上化简",
        """
<p>反混淆不是背规则。更通用的流程是：从字节码或汇编取出指令序列 → 提升成统一的中间表示 IR → 在 IR 上建立表达式、还原数据流 → 做常量折叠与代数化简 → 输出可读语义。</p>
<p>这条路的好处是规则可以复用：不管源语言是什么，到了 IR 上都是同一套化简操作。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>产出</th><th>价值</th></tr></thead><tbody>
<tr><td>取指令</td><td>指令序列</td><td>统一输入</td></tr>
<tr><td>提升 IR</td><td>中间表示</td><td>跨语言复用</td></tr>
<tr><td>建表达式</td><td>数据流图</td><td>看清依赖</td></tr>
<tr><td>化简</td><td>可读语义</td><td>降低理解成本</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>化简要可验证：每次化简前后语义等价，否则会把原本正确的逻辑改错。</div></aside>
""",
        "a_obfuscate",
    ),
    "ch/t01.html": (
        "深入：自己当检测方，才知道边界在哪",
        """
<p>在自写靶场 App 里加一道检测，先确认它能正确触发，再分析它依据了哪些信号，然后<strong>只针对这条依据</strong>做处理。最后换一条信号重新验证——如果换信号就失效，说明刚才的绕过只覆盖了这一条。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>动作</th><th>要回答的问题</th></tr></thead><tbody>
<tr><td>写检测</td><td>加一条检测逻辑</td><td>它到底在判断什么</td></tr>
<tr><td>分析</td><td>拆信号与权重</td><td>哪条最关键</td></tr>
<tr><td>绕过</td><td>针对依据处理</td><td>是否真的让判定失效</td></tr>
<tr><td>复盘</td><td>换信号再验证</td><td>是否还有遗漏</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>训练营的价值在“自己出题自己解”：你知道检测方的思路，才会对绕过是否完整有判断。</div></aside>
""",
        "a_training1",
    ),
    "ch/t02-hook.html": (
        "深入：挖算法的核心是建立输入输出对应",
        """
<p>面对陌生 App 里的算法，先定位处理输入的函数入口，再收集多组输入输出样本做对照，反推中间每一步的变换，用脚本实现并比对结果。最后用新输入验证预测值与实测值一致——这一步通过，才算真正还原。</p>
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>做什么</th><th>产出</th></tr></thead><tbody>
<tr><td>定位入口</td><td>找处理输入的函数</td><td>hook 点</td></tr>
<tr><td>抓样本</td><td>多组输入输出</td><td>对照数据</td></tr>
<tr><td>还原</td><td>反推变换步骤</td><td>算法描述</td></tr>
<tr><td>验证</td><td>新输入比对</td><td>预测 = 实测</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>样本要覆盖边界：空输入、超长输入、特殊字符。只测“正常值”，很容易得出一个看似正确、实则不完整的算法。</div></aside>
""",
        "a_training2",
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
