# -*- coding: utf-8 -*-
"""第十二批：把寻址模式 / 栈回溯 / NEON 通道 / Soong 流水线接进对应章节。"""
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B
from convert_anim_to_flow import flow_html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pair(key, path, num, cap, alt):
    return B.fig(path, num, cap, alt) + "\n" + flow_html(key) + "\n" + B.anim_block(key)


SEC_AR02 = """
<h2 id="sec-3b">AR02.3b 反推数据结构：从一条 ldr 读出字段类型</h2>
<p>反汇编里没有类型，只有<strong>地址怎么算</strong>。同一句 <code>ldr</code>，偏移是常量还是寄存器、移位几位、按字节还是按字读，合起来就把字段的类型、大小和数组长度交代清楚了。</p>
""" + pair("a_ar_loadstore", "f_ar15_addr.png", "AR02-2",
           "寻址模式三要素：基址、变址、偏移，合起来决定访问的是数组还是字段",
           "寻址模式与数据结构反推") + """
<div class="tbl"><table>
<thead><tr><th>汇编写法</th><th>地址怎么算</th><th>对应的 C 结构</th></tr></thead><tbody>
<tr><td><code>ldr w0, [x1, #16]</code></td><td>基址 + 常量偏移</td><td>结构体字段：<code>*(int*)(x1 + 16)</code></td></tr>
<tr><td><code>ldr w0, [x1, x2, lsl #2]</code></td><td>基址 + 下标 × 4</td><td>int 数组：<code>x1[x2]</code></td></tr>
<tr><td><code>ldrb w0, [x1, x2, uxtw]</code></td><td>基址 + 无符号扩展下标</td><td>字节数组：<code>unsigned char</code> 下标</td></tr>
<tr><td><code>ldr q0, [x1], #16</code></td><td>先读，指针再加 16</td><td>按 16 字节块遍历缓冲区</td></tr>
<tr><td><code>stp x29, x30, [sp, #-32]!</code></td><td>先减 sp，再写两寄存器</td><td>函数序言：分配栈帧并保存 fp/lr</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>移位量就是<strong>元素大小</strong>：<code>lsl #2</code> 是 4 字节（int / 指针数组看 #3）、<code>lsl #3</code> 是 8 字节。看到 <code>uxtw</code> / <code>sxtw</code> 说明下标来自 32 位寄存器，需要扩展成 64 位地址。</div></aside>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把「基址 + 偏移」想成「哪栋楼 + 第几层」。偏移是写死的数字，说明楼层固定——那就是结构体字段；偏移是别人算出来的，说明每层都要走一遍——那就是数组。</p>
</div></aside>
"""

SEC_AR04 = """
<h2 id="sec-2b">AR04.2b 实战：顺着 x29 链把调用栈走回去</h2>
<p>崩溃日志只给一组寄存器时，调用栈就是靠 x29 这条链<strong>手工走出来</strong>的：每帧固定占 16 字节，前 8 字节存上一帧的 x29，后 8 字节存本函数的返回地址。</p>
""" + pair("a_ar_unwind", "f_ar16_unwind.png", "AR04-3",
           "x29 链回溯：读 [x29] 换帧、读 [x29+8] 取返回地址，直到 0 为止",
           "栈回溯与 x29 链") + """
<div class="tbl"><table>
<thead><tr><th>步骤</th><th>读什么</th><th>得到什么</th></tr></thead><tbody>
<tr><td>1</td><td><code>[x29]</code></td><td>上一帧的帧指针（链表的 next）</td></tr>
<tr><td>2</td><td><code>[x29 + 8]</code></td><td>本函数的返回地址（调用者的下一条指令）</td></tr>
<tr><td>3</td><td>把 x29 换成第 1 步读出的值</td><td>进入上一层，重复 1–2</td></tr>
<tr><td>4</td><td>直到 <code>[x29]</code> 为 0</td><td>到达调用链顶端</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>很多库用 <code>-fomit-frame-pointer</code> 编译，压根没有 x29 链。这时帧指针寄存器被当成普通寄存器用，硬走链会读到垃圾地址；正确做法是查 <code>.eh_frame</code> / <code>.ARM.exidx</code> 的 unwind 表，或者用 libunwindframe 一类工具。</div></aside>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>每个栈帧都在自己开头留了一张「上一站在哪」的便条。<code>x29</code> 是指向便条的指针，便条上写着上一张便条在哪、以及回去该走哪条路。顺着便条一路看，就走回了 <code>main</code>。</p>
</div></aside>
"""

SEC_AR06 = """
<h2 id="sec-2b">AR06.2b 通道数就是信息：从元素宽度反推数据语义</h2>
<p>NEON 的 128 位寄存器没有「类型」，只有<strong>你怎么切它</strong>。切法（<code>.16b</code> / <code>.8h</code> / <code>.4s</code> / <code>.2d</code>）直接暴露了数据是什么：字节流、16 位采样还是 32 位整数。</p>
""" + pair("a_ar_neon", "f_ar17_neon.png", "AR06-2",
           "同一条 128 位寄存器，四种切法对应四类数据",
           "NEON 通道划分与数据语义") + """
<div class="tbl"><table>
<thead><tr><th>写法</th><th>通道数</th><th>每个通道</th><th>典型数据</th></tr></thead><tbody>
<tr><td><code>v0.16b</code></td><td>16</td><td>8 位</td><td>字节流、S 盒查表、位运算</td></tr>
<tr><td><code>v0.8h</code></td><td>8</td><td>16 位</td><td>音频采样、半字哈希</td></tr>
<tr><td><code>v0.4s</code></td><td>4</td><td>32 位</td><td>整型数组批量运算</td></tr>
<tr><td><code>v0.2d</code></td><td>2</td><td>64 位</td><td>双精度浮点、64 位累加</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>判算法先看三件事：<strong>寄存器是不是 v0–v31</strong>、<strong>元素宽度多小</strong>、<strong>访存是不是一次 16 字节</strong>。三个都中，基本可以断定它在批量处理一整块数据——哈希、加密轮函数或图像滤镜。</div></aside>
<div class="code">
<div class="code-title">同一段数据的两种切法</div>
<pre><code>ld1  {v0.16b}, [x0]        ; 一次搬 16 字节，按字节切
ld1  {v0.4s},  [x0]        ; 同样 16 字节，按 4 个 32 位整数切

eor  v1.16b, v1.16b, v0.16b ; 16 路并行异或
add  v2.4s,  v2.4s,  v0.4s  ; 4 路并行加法</code></pre>
<button class="copy" type="button">复制</button>
</div>
"""

SEC_R03 = """
<h2 id="sec-3b">R03.3b 一条 Android.bp 是怎么变成构建命令的</h2>
<p><code>Android.bp</code> 是<strong>声明式</strong>的：你只写「要什么」，怎么编、装哪里由 Soong 决定。它先扫出模块声明，再按依赖排出顺序，最后拼成真正的 clang 命令行交给 Ninja。</p>
""" + pair("a_r_soong", "f_r10_soong.png", "R03-2",
           "Soong 五步：解析 bp、生成模块、排依赖、拼命令、装进分区",
           "Soong 构建流水线") + """
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>它做了什么</th><th>出问题时看哪里</th></tr></thead><tbody>
<tr><td>解析 Android.bp</td><td>扫描所有目录的 bp，解析成模块对象</td><td>Soong 直接报错，带文件名与行号</td></tr>
<tr><td>生成模块</td><td>每种模块类型由对应工厂创建构建动作</td><td>模块类型写错：属性不认识</td></tr>
<tr><td>排依赖</td><td>按 <code>deps</code> 排出有向无环图</td><td>循环依赖、缺依赖</td></tr>
<tr><td>拼编译命令</td><td>源文件、头文件路径、宏拼成 clang / javac</td><td>编译期报错，落在具体源文件</td></tr>
<tr><td>装进分区</td><td>按 install 规则落进 system / vendor</td><td>产物找不到：<code>m &lt;模块名&gt;</code> 单独编</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>排查构建问题先<strong>分清层次</strong>：bп 写错是 Soong 的报错；依赖图没问题但编译命令失败，要去 Ninja 或编译器输出里找；编译成功但镜像里没有，是 install 规则的问题。</div></aside>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把 Soong 想成装修队：<code>Android.bp</code> 是你写的需求单（「这里要一个书架」），Soong 负责翻译成施工单（用什么板子、几颗钉子），Ninja 才是真正抡锤子的。需求单写错，翻译就报错；施工单没问题但装歪了，那是安装环节的事。</p>
</div></aside>
"""


TARGETS = [
    ("ar02-loadstore.html", '<h2 id="sec-4">', SEC_AR02),
    ("ar04-branch.html", '<h2 id="sec-3">', SEC_AR04),
    ("ar06-neon.html", '<h2 id="sec-3">', SEC_AR06),
    ("r03-soong.html", '<h2 id="sec-5">', SEC_R03),
]


def main():
    for fn, anchor, block in TARGETS:
        p = os.path.join(ROOT, "ch", fn)
        s = io.open(p, encoding="utf-8").read()
        if "sec-3b" in s and block is SEC_AR02:
            print("skip (already wired)", fn)
            continue
        n = s.count(anchor)
        if n != 1:
            raise SystemExit("anchor count %d in %s: %s" % (n, fn, anchor))
        i = s.index(anchor)
        s = s[:i] + block.strip() + "\n\n" + s[i:]
        io.open(p, "w", encoding="utf-8").write(s)
        print("wired", fn, len(s))


if __name__ == "__main__":
    main()
