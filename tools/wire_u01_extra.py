# -*- coding: utf-8 -*-
"""把新生成的 4 幅原理图 + 5 组动图接进 U01 正文，并补写讲解段落。"""
import io, os, re, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B
from convert_anim_to_flow import flow_html

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ch", "u01-unicorn.html")
s = io.open(PATH, encoding="utf-8").read()


def insert_before(anchor, block):
    global s
    if anchor not in s:
        raise SystemExit("anchor not found: " + anchor)
    i = s.index(anchor)
    s = s[:i] + block + "\n" + s[i:]


def pair(key, path, num, cap, alt):
    """原理图 + 流程图 + 动图，一次配齐。"""
    return B.fig(path, num, cap, alt) + "\n" + flow_html(key) + "\n" + B.anim_block(key)


SEC_2D = """
<h2 id="sec-2d">U01.2d 加载一个真实 so：ELF 是怎么被搬进内存的</h2>
<p>前面的例子只有几十字节手写机器码。真实 so 是一个 ELF 文件，要经过六个阶段才变成内存里「能调的函数」：读 ELF 头、映射 PT_LOAD 段、写初值与清零、做重定位、跑初始化、找导出符号。任何一步出错，后面都会表现成同一个症状——PC 跑飞。</p>
""" + pair("a_unidbg_load", "f_u06_load.png", "U01-6",
           "加载真实 so 的六个阶段：每一阶段都有各自的典型失败方式",
           "加载真实 so 的六个阶段") + """
<div class="tbl"><table>
<thead><tr><th>阶段</th><th>它做了什么</th><th>失败了会看到什么</th></tr></thead><tbody>
<tr><td>读 ELF 头</td><td>拿到 program header：文件偏移、虚拟地址、内存大小、权限</td><td>架构不匹配，或段表损坏直接抛错</td></tr>
<tr><td>映射 PT_LOAD</td><td>逐段 <code>mem_map</code>，把文件内容写进对应虚拟地址</td><td>地址重叠、权限不足、映射失败</td></tr>
<tr><td>写初值</td><td><code>.data</code> 写初值、<code>.bss</code> 清零，尾部按 <code>p_memsz</code> 补齐</td><td>段大小算错，写到相邻段，数据被踩</td></tr>
<tr><td>重定位</td><td>解析导入符号，回填 GOT 与重定位表</td><td>符号找不到，GOT 项为 0，跳到 0 崩溃</td></tr>
<tr><td>跑初始化</td><td>执行 <code>DT_INIT</code>、<code>init_array</code> 里的构造函数</td><td>初始化里调了没模拟的 API，卡在启动阶段</td></tr>
<tr><td>找导出</td><td>从动态符号表按名字取地址，准备 <code>callFunction</code></td><td>名字对不上，或符号被隐藏</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把 ELF 加载想成「照着说明书把一箱零件装起来」：说明书是 program header，零件是各个段，螺丝是重定位。装完之后，导出的函数地址才是真的能调用的地址。</p>
<p>所以排错时先别急着看函数逻辑，先确认「箱子装对了没有」——加载阶段没坏，才谈得上算得对不对。</p>
</div></aside>
"""

SEC_4D = """
<h2 id="sec-4d">U01.4d 虚拟文件：/proc 和系统属性是怎么编出来的</h2>
<p>so 会读 <code>/proc/self/maps</code>、<code>/proc/cpuinfo</code>，会问 <code>__system_property_get("ro.product.model")</code>。unidbg 没有内核，这些内容都是<strong>按需编出来</strong>的：拦下路径、挑模板、把字符串写进 so 给的缓冲区、返回长度，并且保证各处字段互相对得上。</p>
""" + pair("a_unidbg_proc", "f_u07_proc.png", "U01-7",
           "虚拟文件的分发：so 以为在读文件，其实是 unidbg 按模板作答",
           "虚拟文件是怎么被编出来的") + """
<aside class="note"><span class="note-tag">要点</span><div>编出来的内容不必「真」，但必须<strong>自洽</strong>：maps 里的模块要与实际加载一致，属性里的机型要与 Build 字段一致，errno 要与真机同路径同错法。一处矛盾，一致性检查就会露馅。</div></aside>
"""

SEC_5C = """
<h2 id="sec-5c">U01.5c 把不确定变成确定：先找是谁在掷骰子</h2>
<p>同一输入跑两遍，结果不一样——这时先别怀疑算法，先找是谁在提供不确定的值：时间戳、随机数、系统属性、设备标识、线程调度顺序。把它们逐个固定成真机上的值，剩下的差异才是算法本身的差异。</p>
""" + pair("a_unidbg_fix", "f_u08_fix.png", "U01-8",
           "五类不确定源与固定它们的四步流程",
           "把不确定变成确定") + """
<div class="tbl"><table>
<thead><tr><th>不确定源</th><th>典型 API</th><th>怎么固定</th></tr></thead><tbody>
<tr><td>时间</td><td><code>gettimeofday</code> / <code>clock_gettime</code></td><td>Hook 后返回真机抓到的固定时间戳</td></tr>
<tr><td>随机数</td><td><code>rand</code> / <code>getrandom</code> / <code>urandom</code></td><td>固定种子，或直接返回固定字节序列</td></tr>
<tr><td>系统属性</td><td><code>__system_property_get</code></td><td>按真机值返回，保持与 Build 字段一致</td></tr>
<tr><td>设备标识</td><td>ANDROID_ID、序列号</td><td>固定成样本里那一台机器的值</td></tr>
<tr><td>线程顺序</td><td><code>pthread_create</code></td><td>多数场景下改成同步执行</td></tr>
</tbody></table></div>
"""

SEC_6B = """
<h2 id="sec-6b">U01.6b 指令 trace 流水线：从几万条指令里捞出算法</h2>
<p>「把模拟器当显微镜」不是一句比喻：挂上 CODE Hook，就能把每条执行的指令地址记下来，再按模块归并、统计热点、配合内存 Hook 找出查表点和密钥。</p>
""" + pair("a_uc_trace", "f_u09_trace.png", "U01-9",
           "指令 trace 的六个阶段：记录、归并、找热点、看内存、抽伪代码",
           "指令 trace 流水线") + """
<div class="code">
<div class="code-title">环形缓冲记录 PC，只保留最近 N 条</div>
<pre><code>from collections import deque
from unicorn import UC_HOOK_CODE

RING = deque(maxlen=200000)          # 固定容量，防止内存被日志吃光

def on_code(uc, address, size, user_data):
    RING.append(address)

uc.hook_add(UC_HOOK_CODE, on_code)
# 执行结束后按模块区间归并、统计出现次数最高的地址
</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>命中最高的地址通常就是循环体；循环里反复读写的内存就是查表点。<strong>先找循环，再找表</strong>，比逐条读汇编快得多。</div></aside>

<h2 id="sec-6c">U01.6c callFunction 的寄存器交接：x0 从哪来、到哪去</h2>
<p>调用一个导出函数，本质上就是一次人为安排的「函数调用」：把参数放进 <code>x0</code>–<code>x7</code>，把返回地址 <code>LR</code> 指向一个哨兵地址，把 <code>PC</code> 指向函数入口，然后开始执行。执行到哨兵地址时停下，读 <code>x0</code> 就是返回值。</p>
""" + B.anim_block("a_uc_calltrace") + """
<div class="tbl"><table>
<thead><tr><th>寄存器</th><th>调用前由谁设置</th><th>含义</th></tr></thead><tbody>
<tr><td>x0–x7</td><td>callFunction 按 args 顺序写入</td><td>前 8 个整型参数；x0 兼作返回值</td></tr>
<tr><td>LR (x30)</td><td>指向哨兵地址</td><td>函数 ret 时跳到这里，模拟器就此停下</td></tr>
<tr><td>PC</td><td>导出函数入口</td><td>emu_start 的起点</td></tr>
<tr><td>SP</td><td>指向分配好的栈顶</td><td>局部变量与保存的寄存器都在这</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>这就像打电话：<code>x0</code>–<code>x7</code> 是你开口说的内容，<code>LR</code> 是你留的回电号码，<code>PC</code> 是你拨的号码。任何一项写错，要么对方听错，要么电话挂不回来。</p>
</div></aside>
"""

insert_before('<h2 id="sec-3">', SEC_2D)
insert_before('<h2 id="sec-4c">', SEC_4D)
insert_before('<h2 id="sec-6">', SEC_5C)
insert_before('<h2 id="sec-7">', SEC_6B)

io.open(PATH, "w", encoding="utf-8").write(s)
print("written", len(s))
