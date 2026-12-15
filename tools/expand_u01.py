# -*- coding: utf-8 -*-
"""第六批扩写：往 U01 章节插入新小节与插图/动图，并更新首页与 README 统计。"""
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, "ch", "u01-unicorn.html")
ANIM_INDEX = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))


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


def fig(path, num, alt, caption):
    return ('<figure>\n<img src="../assets/%s" alt="图 %s" width="1080">\n'
            '<figcaption><b>图 %s</b><span>%s</span></figcaption>\n</figure>\n' % (path, alt, num, caption))


NEW_SECTION_1 = '''
<h2 id="sec-2b">U01.2b ARM64 调用约定：调 so 函数前要摆对什么</h2>
<p>在写 unidbg 脚本之前，先把「一次函数调用」在寄存器层面拆开。ARM64 的约定非常规整，记住五条就够用：</p>
<div class="tbl"><table>
<thead><tr><th>规则</th><th>说明</th><th>在 unidbg 里对应</th></tr></thead><tbody>
<tr><td>参数 1–8</td><td>整型与指针依次放 <code>x0</code>–<code>x7</code></td><td><code>callFunction</code> 的 args 数组</td></tr>
<tr><td>第 9 个起</td><td>通过栈传递，SP 要预留空间</td><td>超过 8 个参数要手动写栈</td></tr>
<tr><td>间接返回值</td><td>返回大结构体时，<code>x8</code> 存缓冲区地址</td><td>先 <code>malloc</code> 一块内存传进去</td></tr>
<tr><td>返回地址</td><td><code>bl</code> 把下一条指令地址写进 <code>LR</code>（<code>x30</code>）</td><td>unidbg 把 LR 设为哨兵地址</td></tr>
<tr><td>返回值</td><td>整型/指针放 <code>x0</code>，浮点放 <code>v0</code></td><td>读 <code>x0</code> 或返回 <code>Double</code></td></tr>
</tbody></table></div>
''' + anim_block("a_arm64_call") + '''
<p>调用约定搞错，症状往往很迷惑：函数「跑完了」但结果是个大数、或者直接崩在取地址上。遇到这种情况，先检查参数是不是按顺序放进了 x0–x7，返回值是不是从 x0 读的。</p>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把寄存器想成一排「交接窗口」：调用方把参数放到 1 到 8 号窗口，把「办完事回来找我」的地址写进 LR，然后喊一声「开始」。被调用方从窗口拿参数，办完事把结果放回 1 号窗口，跳回 LR 指的地方。</p>
<p>窗口摆错、或者忘了写回程地址，对方就会拿着错的东西干活，或者办完事找不到回来的路——这就是「跑飞」。</p>
</div></aside>

<h2 id="sec-2c">U01.2c 内存映射与权限：Unicorn 的地基</h2>
<p>Unicorn 里所有「地址」都要先 <code>mem_map</code> 才有意义。映射时三件事必须给对：<strong>地址按页对齐、长度按页对齐、权限位</strong>。权限是「读、写、执行」的按位组合，缺一个就会在访问时抛异常。</p>
''' + code_block("映射内存并写入数据，再读回来", '''from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_PROT_ALL
from unicorn import UC_HOOK_MEM_INVALID

mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
BASE = 0x2000000
mu.mem_map(BASE, 0x1000, UC_PROT_ALL)     # 4KB 一页，读写执行

mu.mem_write(BASE, b"hello")
print(mu.mem_read(BASE, 5))               # b'hello'

# 访问未映射地址时的回调：能在这里看到「它想访问哪」
def on_invalid(uc, access, address, size, value, user_data):
    print("非法访问: access=%d addr=0x%x size=%d" % (access, address, size))
    return False                          # 返回 False 表示不修正，继续报错
mu.hook_add(UC_HOOK_MEM_INVALID, on_invalid)
''') + anim_block("a_unicorn_mem") + '''
<aside class="note"><span class="note-tag">要点</span><div>排查「非法内存访问」时，先看<strong>地址是不是 0</strong>、再看<strong>是不是刚好差一点</strong>。地址为 0 多半是符号没解析；差一点多半是越界或者栈没留够空间。</div></aside>

<h2 id="sec-3b">U01.3b 组件协作：一次调用到底经过谁</h2>
<p>把 unidbg 拆成五个角色，排错时就能快速定位「哪一层没接住」：</p>
''' + fig("f_u03_components.png", "U01-3", "unidbg 内部组件协作", "一次 callFunction 从你的代码出发，经过模拟器入口与三大组件，最终落到 Unicorn 与目标 so") + '''
<div class="tbl"><table>
<thead><tr><th>组件</th><th>你会在什么时候碰到它</th></tr></thead><tbody>
<tr><td>AndroidEmulator</td><td>创建模拟器、加载 so、设置栈与内存布局</td></tr>
<tr><td>Memory / Module</td><td>找导出符号、读内存、看模块列表</td></tr>
<tr><td>DalvikVM / JNIEnv</td><td>so 里调 FindClass、GetMethodID、注册 native 方法</td></tr>
<tr><td>SyscallHandler</td><td>报 Unsupported syscall，或文件读不到</td></tr>
<tr><td>IOResolver</td><td>设备路径需要映射到本地文件时</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把 unidbg 想成一个「代办窗口」：<strong>AndroidEmulator 是前台</strong>，负责接待你；<strong>Memory、DalvikVM、SyscallHandler 是后面的三个办事员</strong>；<strong>Unicorn 是楼下那台只会按指令干活的机器</strong>。</p>
<p>so 提一个要求，前台转给对应办事员；办事员能办就办，办不了就报错给你。所以看到报错时，先判断「是哪个办事员说办不了」，再决定补哪一层。</p>
</div></aside>

<h2 id="sec-3c">U01.3c 模拟 JNI：Java 调用是怎么被接住的</h2>
<p>so 里如果调了 <code>FindClass</code>、<code>GetMethodID</code>，说明它在跟 Java 层打交道。unidbg 不会真的启动一个 JVM，它按 <code>JNIEnv</code> 的函数表<strong>逐项应答</strong>：</p>
''' + code_block("重写 AbstractJni：告诉 unidbg 类和方法长什么样", '''public class MyJni extends AbstractJni {
    @Override
    public DvmClass callFindClass(Emulator<?> emulator, String className) {
        // 只需要回应 so 真正会问的那几个类
        if ("com/example/app/Sign".equals(className)) {
            return DvmClass.newInstance(emulator, className);
        }
        return super.callFindClass(emulator, className);
    }

    @Override
    public DvmObject<?> callStaticObjectMethod(BaseVM vm, DvmClass dvmClass,
                                               String signature, VarArg varArg) {
        if ("com/example/app/Sign->getSalt()Ljava/lang/String;".equals(signature)) {
            return new StringObject(vm, "fixed-salt");
        }
        return super.callStaticObjectMethod(vm, dvmClass, signature, varArg);
    }
}
''') + anim_block("a_unidbg_jni") + '''
<aside class="note"><span class="note-tag">要点</span><div>JNI 补环境的关键是<strong>只补它问的那几个签名</strong>。先用 Hook 打印所有 JNI 调用的签名，再去逐个回应，比一开始就写一个大而全的 JNI 实现高效得多。</div></aside>

<h2 id="sec-4b">U01.4b syscall：一次 openat 的旅程</h2>
<p>文件读不到、属性拿不到，最后都会落到 syscall。ARM64 上系统调用号放 <code>x8</code>，参数在 <code>x0</code>–<code>x5</code>，用 <code>svc #0</code> 陷入。</p>
''' + code_block("重写 SyscallHandler：接管 openat 与 read", '''public class MySyscall extends SyscallHandler {
    @Override
    public boolean handleSyscall(Emulator<?> emulator, int NR, Object[] args) {
        if (NR == ARM64Syscall.__NR_openat) {
            // args[0]=dirfd, args[1]=pathname, args[2]=flags ...
            String path = emulator.readCString(args[1]);
            if (path.startsWith("/proc/")) {
                // 返回一份准备好的虚拟内容，或转发到本地文件
                return false;   // false 表示继续交给默认处理
            }
        }
        return super.handleSyscall(emulator, NR, args);
    }
}
''') + anim_block("a_unidbg_syscall") + '''
<div class="tbl"><table>
<thead><tr><th>现象</th><th>说明</th><th>处理方向</th></tr></thead><tbody>
<tr><td><code>Unsupported syscall</code></td><td>这个调用号没有 handler</td><td>补 <code>handleSyscall</code> 分支</td></tr>
<tr><td>返回 <code>-ENOENT</code></td><td>路径没映射到本地文件</td><td>在 <code>IOResolver</code> 里加映射</td></tr>
<tr><td>读到空内容</td><td>文件存在但内容为空</td><td>给一份与真机一致的虚拟内容</td></tr>
<tr><td>errno 不对</td><td>错误码与真机不一致</td><td>按真机返回值修正</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>syscall 就是 so 对操作系统说的「暗号」。真机上有内核听懂这些暗号；模拟器里没有内核，所以每句暗号都得有人替它答。</p>
<p>答错比不答更麻烦：不答会直接报错，答错会让程序拿着错数据继续跑，最后算出一个看起来正常但其实不对的结果。</p>
</div></aside>

<h2 id="sec-4c">U01.4c 补环境决策树：先问哪一句</h2>
<p>补环境最怕「一次改十处」。正确的做法是：把报错翻译成「它在要什么」，再决定补哪一层。下面这张图是排查顺序：</p>
''' + fig("f_u04_env_tree.png", "U01-4", "补环境决策树", "从报错类型出发，判断该补 JNI、syscall、符号还是环境值") + '''
<aside class="note"><span class="note-tag">要点</span><div>每补一处，就重跑一次，确认这个错误消失了、且没有引入新错误。<strong>一次只改一处</strong>，是补环境唯一靠谱的节奏。</div></aside>

<h2 id="sec-5b">U01.5b 回归验证：怎么证明模拟器算得对</h2>
<p>模拟器能跑通，只说明「指令没崩」；要证明「结果对」，必须拿真机的输入输出做对照。</p>
''' + code_block("批量回归：把真机样本喂给模拟器逐条比对", '''import csv

rows = list(csv.DictReader(open("samples.csv", encoding="utf-8")))
ok = fail = 0
for r in rows:
    inp, expect = r["input"], r["expect"]
    got = call_sign(emulator, module, inp)       # 你封装好的调用
    if got == expect:
        ok += 1
    else:
        fail += 1
        print("MISMATCH input=%s expect=%s got=%s" % (inp, expect, got))
print("通过 %d / %d" % (ok, ok + fail))
''') + anim_block("a_unidbg_regress") + '''
<div class="tbl"><table>
<thead><tr><th>不一致的类型</th><th>可能原因</th><th>怎么查</th></tr></thead><tbody>
<tr><td>全都对不上</td><td>参数顺序或返回值读错</td><td>先核对调用约定</td></tr>
<tr><td>部分对不上</td><td>某个环境值（时间、随机、属性）不一致</td><td>把这些值固定成真机上的值</td></tr>
<tr><td>长度对但内容错</td><td>编码或填充方式不同</td><td>打印中间结果逐段比对</td></tr>
<tr><td>偶尔崩</td><td>内存越界或栈不够</td><td>加大栈空间，检查缓冲区长度</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>回归验证就像考试对答案：真机是标准答案，模拟器是你的答卷。只有逐题对过，才知道自己是真的会了，还是碰巧蒙对。</p>
<p>更重要的是：<strong>样本要覆盖边界</strong>——空输入、超长输入、特殊字符。只测「正常情况」，等于没测。</p>
</div></aside>

<h2 id="sec-7b">U01.7b 两条腿走路：真机定位 + 模拟器复现</h2>
<p>把前面的内容串成一条工作流：</p>
''' + fig("f_u05_workflow.png", "U01-5", "真机与模拟器协作流程", "真机负责找到关键函数与基准样本，模拟器负责看懂、批量与验证") + '''
<aside class="note"><span class="note-tag">要点</span><div>顺序不能反：<strong>先有真机基准，再谈模拟器复现</strong>。没有基准的「跑通」，只是自说自话。</div></aside>
'''


def insert_before(s, anchor, text):
    if anchor not in s:
        raise SystemExit("anchor not found: " + anchor)
    return s.replace(anchor, text + anchor, 1)


def main():
    s = open(CH, encoding="utf-8").read()
    if 'id="sec-2b"' in s:
        print("already expanded")
        return
    # 2b/2c 插在 sec-3 之前
    s = insert_before(s, '<h2 id="sec-3">', NEW_SECTION_1.split('<h2 id="sec-3b">')[0])
    rest = '<h2 id="sec-3b">' + NEW_SECTION_1.split('<h2 id="sec-3b">')[1]
    # 3b/3c 插在 sec-4 之前
    part_3 = rest.split('<h2 id="sec-4b">')[0]
    s = insert_before(s, '<h2 id="sec-4">', part_3)
    # 4b/4c 插在 sec-5 之前
    rest2 = '<h2 id="sec-4b">' + rest.split('<h2 id="sec-4b">')[1]
    part_4 = rest2.split('<h2 id="sec-5b">')[0]
    s = insert_before(s, '<h2 id="sec-5">', part_4)
    # 5b 插在 sec-6 之前
    rest3 = '<h2 id="sec-5b">' + rest2.split('<h2 id="sec-5b">')[1]
    part_5 = rest3.split('<h2 id="sec-7b">')[0]
    s = insert_before(s, '<h2 id="sec-6">', part_5)
    # 7b 插在 sec-8 之前
    part_7 = '<h2 id="sec-7b">' + rest3.split('<h2 id="sec-7b">')[1]
    s = insert_before(s, '<h2 id="sec-8">', part_7)
    open(CH, "w", encoding="utf-8").write(s)
    print("u01 expanded, len", len(s))

    # 统计
    anim = json.load(open(os.path.join(ROOT, "assets", "anim", "index.json"), encoding="utf-8"))
    n_anim = len(anim)
    n_frames = sum(v["n"] for v in anim.values())
    import glob
    figs = [p for p in glob.glob(os.path.join(ROOT, "assets", "*.png")) if not os.path.basename(p) == "cover.png"]
    n_fig = len(figs)
    print("anim groups", n_anim, "frames", n_frames, "figs", n_fig)

    # 首页统计
    p = os.path.join(ROOT, "index.html")
    t = open(p, encoding="utf-8").read()
    t = re.sub(r'<div class="stat"><b>\d+</b><span>幅原理图</span></div>',
               '<div class="stat"><b>%d</b><span>幅原理图</span></div>' % n_fig, t)
    t = re.sub(r'<div class="stat"><b>\d+</b><span>组动图演示</span></div>',
               '<div class="stat"><b>%d</b><span>组动图演示</span></div>' % n_anim, t)
    t = re.sub(r'另外做了 <b>\d+ 组逐帧动图</b>', '另外做了 <b>%d 组逐帧动图</b>' % n_anim, t)
    t = re.sub(r'62 组逐帧演示', '%d 组逐帧演示' % n_anim, t)
    open(p, "w", encoding="utf-8").write(t)

    # README
    p = os.path.join(ROOT, "README.md")
    t = open(p, encoding="utf-8").read()
    t = re.sub(r'\d+ 组逐帧动图（共 \d+ 帧）', '%d 组逐帧动图（共 %d 帧）' % (n_anim, n_frames), t)
    t = re.sub(r'\d+ 幅原理图（1080px 宽，扁平风格）\+ \d+ 组动图演示',
               '%d 幅原理图（1080px 宽，扁平风格）+ %d 组动图演示' % (n_fig, n_anim), t)
    open(p, "w", encoding="utf-8").write(t)
    print("index/README stats updated")


if __name__ == "__main__":
    main()
