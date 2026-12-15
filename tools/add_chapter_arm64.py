# -*- coding: utf-8 -*-
"""第十二部：ARM64 汇编（AR01–AR08）+ 分部页。"""
import os, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B

PREFIX = "../"


def A(key):
    return B.anim_block(key, PREFIX)


def flow(key, title, sub, steps):
    parts = []
    for i, s in enumerate(steps):
        if i:
            parts.append('    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>')
        parts.append('    <div class="flow-node"><span class="flow-num">%d</span><span class="flow-text">%s</span></div>'
                     % (i + 1, html.escape(s)))
    return ('<figure class="flow" data-key="%s">\n'
            '  <figcaption class="flow-head">\n'
            '    <span class="flow-badge">流程图</span>\n'
            '    <b class="flow-title">%s</b>\n'
            '    <span class="flow-sub">%s</span>\n'
            '  </figcaption>\n'
            '  <div class="flow-body">\n%s\n  </div>\n</figure>\n'
            % (key, html.escape(title), html.escape(sub), "\n".join(parts)))


CH = {}

CH["ar01-regs.html"] = dict(
    no="AR01", title="ARM64 指令集与寄存器全景",
    en="先认人再读台词：31 个通用寄存器与调用约定",
    body='''
<p class="lead">安卓手机几乎都是 ARM64（AArch64）。读 so、看 crash、写 hook、分析 VMP，最后都会落到同一件事：看懂那几行汇编。这一章先把“人”认全。</p>
''' + B.plain('''
<p>把 CPU 想成一个有 31 个抽屉的工人：<code>X0–X30</code> 是抽屉，<code>SP</code> 是栈顶，<code>PC</code> 是“现在读到哪一行”。每条指令基本就是“从抽屉拿数、算一下、放回抽屉”。</p>
<p>函数调用时有约定：前 8 个参数放 <code>X0–X7</code>，返回值放 <code>X0</code>；<code>X29</code> 记栈帧，<code>X30</code> 记“从哪来的、待会儿回哪去”。记住这几条，大部分汇编就能猜个八九不离十。</p>
''') + '''
<h2 id="sec-1">AR01.1 寄存器分工</h2>
''' + B.fig("f_ar01_regs.png", "AR01-1", "ARM64 寄存器全景：31 个通用寄存器 + SP + PC") + '''
''' + B.tbl(["寄存器", "角色", "谁负责保存"], [
    ["X0–X7", "传参 / 返回值（X0）", "调用者"],
    ["X8", "系统调用号 / 间接结果指针", "调用者"],
    ["X9–X15", "临时寄存器", "调用者"],
    ["X16–X17", "过程内调用暂存（IP0/IP1）", "调用者"],
    ["X18", "平台寄存器（Android 上常保留）", "平台"],
    ["X19–X28", "被调者保存", "被调函数"],
    ["X29", "帧指针 FP", "被调函数"],
    ["X30", "链接寄存器 LR（返回地址）", "被调函数"],
]) + '''
<p>“调用者保存”的意思是：函数 A 调用 B 之前，如果 <code>X9</code> 里还有要用的值，A 必须自己先存起来；B 可以随便改它。“被调者保存”反过来：B 要用 <code>X19</code>，就得先压栈、返回前恢复。</p>

<h2 id="sec-2">AR01.2 32 位与 64 位是同一套寄存器</h2>
''' + B.code_block("Wn 是 Xn 的低 32 位", '''; 写 W0 会把 X0 的高 32 位清零
mov  x0, #0x123456789        ; x0 = 0x0000000123456789
mov  w0, #0x10               ; x0 = 0x0000000000000010（高位没了）

; 读 Wn 只读低 32 位，不影响高 32 位
ldr  w1, [x2]                ; 读 4 字节并零扩展到 x1''') + '''
<aside class="note"><span class="note-tag">要点</span><div>在 64 位代码里看到 <code>W</code> 开头的寄存器，要立刻想到：<strong>这里只处理 32 位，而且写入会把高位清零</strong>。很多指针被截断的 bug 就出在这。</div></aside>

<h2 id="sec-3">AR01.3 调用约定：一个函数调用长什么样</h2>
''' + B.code_block("调用 add(1, 2)", '''; C: int add(int a, int b) { return a + b; }
; 调用方：
mov  w0, #1
mov  w1, #2
bl   add          ; 返回地址写进 x30，跳到 add
; 返回后结果在 w0

; 被调方：
add:
    add  w0, w0, w1
    ret''') + '''
''' + flow("ar_call_convention", "一次函数调用的寄存器流动", "参数进 X0–X7 → bl 写 X30 → 被调方保存自己用的寄存器 → 结果回 X0 → ret 跳回 X30", [
    "调用方把参数放进 X0–X7（浮点参数走 V0–V7）",
    "bl 把下一条指令地址写进 X30，然后跳转",
    "被调方在序言里保存 X29、X30 和要用的 X19–X28",
    "函数体执行，结果放进 X0",
    "尾声恢复寄存器，ret 跳回 X30",
]) + '''
<h2 id="sec-4">AR01.4 本章自测</h2>
<ul>
<li>为什么函数返回值放在 X0，而不是栈里？</li>
<li>调用者保存与被调者保存，各自解决什么问题？</li>
<li>写 <code>w0</code> 之后，<code>x0</code> 的高 32 位是什么？</li>
<li><code>X30</code> 被覆盖了会发生什么？</li>
</ul>
''')

CH["ar02-loadstore.html"] = dict(
    no="AR02", title="加载、存储与寻址模式",
    en="ARM64 是 Load/Store 架构：内存只能这样读写",
    body='''
<p class="lead">ARM64 不能直接对内存做加法，所有运算都在寄存器之间发生。内存里的东西只能通过 <code>ldr</code> / <code>str</code> 系列搬进搬出。</p>
''' + B.plain('''
<p>把它想成搬家：<code>ldr</code> 是“从地址搬进寄存器”，<code>str</code> 是“从寄存器搬到地址”。地址怎么写，决定了它搬的是哪个字段：<code>[x1]</code> 是第一个，<code>[x1,#8]</code> 是偏移 8 字节处。</p>
<p>结构体访问、数组遍历、栈操作，全都是这几种寻址模式的组合。看懂了寻址，反编译出来的 <code>obj->field</code> 就能对上号。</p>
''') + '''
<h2 id="sec-1">AR02.1 基本读写</h2>
''' + B.tbl(["指令", "宽度", "行为"], [
    ["ldrb / strb", "1 字节", "零扩展读 / 写低 8 位"],
    ["ldrh / strh", "2 字节", "零扩展读 / 写低 16 位"],
    ["ldr wN / str wN", "4 字节", "零扩展读 / 写低 32 位"],
    ["ldr xN / str xN", "8 字节", "完整 64 位"],
    ["ldrsb / ldrsh / ldrsw", "1/2/4 字节", "符号扩展读"],
]) + '''
''' + B.fig("f_ar02_loadstore.png", "AR02-1", "加载与存储：寻址模式与成对指令") + '''
<h2 id="sec-2">AR02.2 寻址模式</h2>
''' + B.code_block("四种常见寻址", '''ldr  x0, [x1]              ; 偏移 0
ldr  x0, [x1, #8]          ; 基址 + 8
ldr  x0, [x1, x2, lsl #3]  ; 基址 + x2*8（指针数组）
ldr  x0, [x1], #8          ; 后变址：先用 x1 读，再 x1 += 8
ldr  x0, [x1, #8]!         ; 前变址：先 x1 += 8，再读

; 成对读写
stp  x29, x30, [sp, #-16]! ; 压栈：sp -= 16，写入 x29/x30
ldp  x29, x30, [sp], #16   ; 出栈：读出，然后 sp += 16''') + '''
<p>反汇编里 <code>ldr x0, [x1, x2, lsl #3]</code> 这种，几乎一定是 <code>array[i]</code>：<code>x1</code> 是数组首地址，<code>x2</code> 是下标，左移 3 位就是乘 8（每个元素 8 字节）。</p>

<h2 id="sec-3">AR02.3 结构体偏移与栈</h2>
''' + flow("ar_struct_access", "读一个结构体字段", "从对象指针出发，按偏移逐层取值", [
    "x0 是对象指针，指向结构体起始地址",
    "ldr x1, [x0, #0x10] 取出偏移 0x10 处的指针字段",
    "ldr w2, [x1, #0x8] 再取这个指针指向对象的 4 字节字段",
    "str w3, [x0, #0x18] 把结果写回原对象偏移 0x18",
]) + '''
''' + B.code_block("函数序言 / 尾声", '''; 序言
stp  x29, x30, [sp, #-32]!   ; 分配 32 字节栈空间并保存 fp/lr
mov  x29, sp                 ; 建立帧指针
str  x19, [sp, #16]          ; 保存要用的被调者保存寄存器

; … 函数体 …

ldr  x19, [sp, #16]
ldp  x29, x30, [sp], #32
ret''') + '''
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>stp x29, x30, [sp, #-N]!</code> 就知道新函数开始了；看到对称的 <code>ldp … ; ret</code> 就知道函数结束了。中间那些 <code>[x29, #…]</code> 访问的都是局部变量或参数。</div></aside>

<h2 id="sec-4">AR02.4 本章自测</h2>
<ul>
<li><code>ldr</code> 和 <code>ldrb</code> 读同一个地址，结果差在哪？</li>
<li>后变址和前变址的先后顺序分别是什么？</li>
<li>怎么从汇编判断一个访问是数组还是结构体字段？</li>
<li><code>stp x29, x30, [sp, #-16]!</code> 执行后 sp 和内存分别发生了什么？</li>
</ul>
''')

CH["ar03-alu.html"] = dict(
    no="AR03", title="运算、位操作与条件码",
    en="加减乘除、移位、位域与 NZCV 标志位",
    body='''
<p class="lead">ARM64 的算术指令很规整：三地址形式 <code>add x0, x1, x2</code> 表示 <code>x0 = x1 + x2</code>。这一章把常用运算和条件码过一遍。</p>
''' + B.plain('''
<p>读算术指令就三步：看目标寄存器、看两个源操作数、看有没有带 <code>s</code> 后缀。<code>add</code> 不带 <code>s</code> 不更新标志位，<code>adds</code> / <code>subs</code> / <code>cmp</code> 会更新 <code>NZCV</code>，后面的 <code>b.cond</code> 就靠它。</p>
<p>位操作是混淆和加密代码的重灾区：<code>and</code>、<code>orr</code>、<code>eor</code>、<code>lsl</code>、<code>lsr</code>、<code>asr</code>、<code>ubfx</code>。看到一堆移位和异或，先想“它可能在拆字段或做校验”。</p>
''') + '''
<h2 id="sec-1">AR03.1 常用指令速查</h2>
''' + B.tbl(["类别", "指令", "说明"], [
    ["加减", "add / sub / adds / subs", "三地址；带 s 更新标志"],
    ["比较", "cmp / cmn / tst", "本质是做减法/与运算但不保存结果"],
    ["逻辑", "and / orr / eor / bic / mvn", "按位与、或、异或、清位、取反"],
    ["移位", "lsl / lsr / asr / ror", "逻辑左移、逻辑右移、算术右移、循环右移"],
    ["位域", "ubfx / sbfx / bfi / bfm", "取位段、插位段"],
    ["乘除", "mul / madd / udiv / sdiv", "乘、乘加、无符号/有符号除"],
    ["扩展", "uxtb / uxth / uxtw / sxtw", "零扩展或符号扩展到 64 位"],
    ["条件", "csel / cset / cinc / csinc", "按条件选择，避免分支"],
]) + '''
<h2 id="sec-2">AR03.2 条件码 NZCV</h2>
''' + B.code_block("比较与条件跳转", '''cmp  x0, x1        ; 计算 x0 - x1，更新 NZCV
b.eq label         ; 相等（Z=1）跳转
b.lt label         ; 有符号小于跳转
b.lo label         ; 无符号小于跳转

; 条件选择（不跳转）
cmp  x0, #0
cset w1, eq        ; w1 = (x0 == 0) ? 1 : 0
csel w2, w3, w4, gt ; w2 = (x0 > 0) ? w3 : w4''') + '''
''' + flow("ar_cond_flow", "if / else 编译后的控制流", "cmp 设标志 → b.cond 选分支 → 两块汇合", [
    "先执行 cmp / subs，把比较结果写进 NZCV",
    "b.cond 根据条件码跳到 then 或 else 分支",
    "执行其中一个分支的指令块",
    "两块在汇合点继续，后续代码不关心走了哪边",
]) + '''
<h2 id="sec-3">AR03.3 位操作与常见模式</h2>
''' + B.code_block("几个高频模式", '''; 取 x0 的第 8–15 位（共 8 位）
ubfx x1, x0, #8, #8

; 把 x1 的低 8 位插入 x0 的第 8–15 位
bfi  x0, x1, #8, #8

; x0 = x1 * 5
add  x0, x1, x1, lsl #2

; x0 = x1 % 8（无符号）
and  x0, x1, #7

; x0 = x1 / 2（有符号，向零取整需修正）
asr  x0, x1, #1''') + '''
<aside class="note"><span class="note-tag">要点</span><div><code>add x0, x1, x1, lsl #2</code> 这种“源操作数带移位”的写法是 ARM 的特色，等价于 <code>x0 = x1 + (x1 << 2)</code>。反混淆时常看到它被用来把乘法拆成移位加法。</div></aside>

<h2 id="sec-4">AR03.4 本章自测</h2>
<ul>
<li><code>cmp</code> 为什么不写目标寄存器？</li>
<li><code>b.lt</code> 和 <code>b.lo</code> 的区别是什么？</li>
<li><code>csel</code> 相比条件跳转有什么好处？</li>
<li>怎么用一条指令取一个 32 位数的最高字节？</li>
</ul>
''')

CH["ar04-branch.html"] = dict(
    no="AR04", title="分支、调用与栈帧",
    en="b / bl / blr / ret，以及 x29 链怎么回溯",
    body='''
<p class="lead">控制流只有几种改法：直接跳、带链接跳、跳寄存器、返回。把这几种分清楚，函数边界和调用关系就出来了。</p>
''' + B.plain('''
<p><code>bl</code> 是“打电话”：拨过去，同时记下回来该接哪一行（写进 X30）。<code>ret</code> 是“挂电话”：按 X30 回去。<code>b</code> 是“直接走过去”，不记路。跳到寄存器（<code>br xN</code> / <code>blr xN</code>）常用于函数指针、虚函数表、跳转表——也是分析时最需要盯的地方。</p>
''') + '''
<h2 id="sec-1">AR04.1 跳转指令</h2>
''' + B.fig("f_ar03_branch.png", "AR04-1", "分支与调用：b / bl / blr / ret 与条件码") + '''
''' + B.tbl(["指令", "是否写 X30", "典型用途"], [
    ["b label", "否", "循环、if 分支、尾调用"],
    ["bl func", "是", "普通函数调用"],
    ["blr xN", "是", "函数指针、虚函数、PLT"],
    ["br xN", "否", "跳转表（switch）、尾调用优化"],
    ["ret", "否", "函数返回（跳到 X30）"],
    ["cbz / cbnz", "否", "判零跳转，不依赖 NZCV"],
    ["tbz / tbnz", "否", "测某一位是否为 0 / 1"],
]) + '''
<h2 id="sec-2">AR04.2 栈帧与回溯</h2>
''' + B.fig("f_ar04_stack.png", "AR04-2", "栈帧布局：从 sp 到 x29 的一条链") + '''
''' + B.code_block("手动走一遍 x29 链", '''# 假设崩溃现场给出 x29 和 x30
frame = x29
while frame:
    print("saved x29:", read64(frame))
    print("return addr:", read64(frame + 8))
    frame = read64(frame)''') + '''
<p>栈帧里 <code>[x29]</code> 存的是上一帧的 x29，<code>[x29+8]</code> 存的是返回地址。很多设备的崩溃栈就是靠这条链一路走回去的。开了 <code>-fomit-frame-pointer</code> 的库可能没有 x29 链，这时要靠 <code>.eh_frame</code> / unwind 表。</p>

<h2 id="sec-3">AR04.3 switch 跳转表</h2>
''' + flow("ar_switch_table", "switch 被编译成跳转表", "边界检查 → 查表 → 加到基址 → 间接跳转", [
    "cmp w0, #N；b.hi default 做越界检查",
    "adrp / add 取跳转表基址",
    "ldrsw x1, [table, w0, lsl #2] 读表项（32 位相对偏移）",
    "add x1, table, x1 算出目标地址",
    "br x1 间接跳到对应的 case 块",
]) + '''
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>br xN</code> 前面紧跟一次 <code>ldr</code> 和 <code>add</code>，基本就是 switch 跳转表。静态分析时要把表里的偏移读出来，才能恢复每个 case 的去向。</div></aside>

<h2 id="sec-4">AR04.4 本章自测</h2>
<ul>
<li><code>bl</code> 和 <code>br</code> 的关键区别是什么？</li>
<li>x29 链断了还能怎么恢复调用栈？</li>
<li>怎么从汇编识别一个 switch 跳转表？</li>
<li>尾调用为什么可以省掉一次 <code>bl</code>？</li>
</ul>
''')

CH["ar05-syscall.html"] = dict(
    no="AR05", title="系统调用与异常进入",
    en="svc #0、X8 调用号，以及 EL0 到 EL1 的那一步",
    body='''
<p class="lead">App 想做文件、网络、内存映射这些事，都得通过系统调用陷入内核。ARM64 上这个入口就是一条 <code>svc</code> 指令。</p>
''' + B.plain('''
<p>系统调用就像点外卖：<code>X8</code> 写“要哪家店”（调用号），<code>X0–X5</code> 写“要什么规格”（参数），然后按铃（<code>svc #0</code>）。厨房（内核）做完把结果放回 <code>X0</code>。</p>
<p>所以分析一个 App 在干什么，最直接的办法之一就是看它调了哪些 <code>svc</code>：打开哪个文件、连哪个地址、映射哪块内存。</p>
''') + '''
<h2 id="sec-1">AR05.1 svc 的完整路径</h2>
''' + B.fig("f_ar05_syscall.png", "AR05-1", "系统调用：svc #0 是怎么进内核的") + '''
''' + flow("ar_svc_path", "一次 svc 的往返", "用户态准备 → 陷入 EL1 → 查表执行 → eret 返回", [
    "用户态把调用号放进 X8，参数放进 X0–X5",
    "执行 svc #0，触发同步异常，CPU 切到 EL1",
    "内核根据 X8 在 sys_call_table 里找到处理函数",
    "处理函数执行，结果写回 X0（负数是 -errno）",
    "eret 回到用户态下一条指令",
]) + '''
<h2 id="sec-2">AR05.2 在 Android 上观察</h2>
''' + B.code_block("用 strace 和反汇编看系统调用", '''# 设备上（需要 root 或可调试）
strace -f -p <pid>

# 反汇编里找 svc
llvm-objdump -d libfoo.so | grep -n "svc"

# bionic 的封装：最终都是把号放进 x8 再 svc
# read / openat / mmap / ptrace 等都能这样认出来''') + '''
''' + B.tbl(["系统调用号", "名称", "常见用途"], [
    ["56", "openat", "打开文件"],
    ["63", "read", "读文件 / 管道"],
    ["64", "write", "写文件 / 日志"],
    ["57", "close", "关闭 fd"],
    ["222", "mmap", "映射内存（常见于加载 so、JIT）"],
    ["226", "mprotect", "改内存权限（常见于 hook / 壳）"],
    ["117", "ptrace", "调试 / 反调试"],
    ["221", "execve", "执行新程序"],
]) + '''
<h2 id="sec-3">AR05.3 seccomp 与调用过滤</h2>
<p>Android 的 App 进程会被 seccomp 策略限制，很多调用号直接返回错误。如果某段代码反复调用某个 <code>svc</code> 却总是失败，先确认是不是被 seccomp 拦了。</p>
<aside class="note"><span class="note-tag">要点</span><div>系统调用号是<strong>架构相关</strong>的：ARM64 和 x86_64 的号不一样。看到 <code>mov x8, #0xde</code> 要按 ARM64 表查，而不是套 x86 的经验。</div></aside>

<h2 id="sec-4">AR05.4 本章自测</h2>
<ul>
<li>ARM64 用哪个寄存器传系统调用号？参数最多几个？</li>
<li><code>svc</code> 和普通函数调用在特权级上有什么区别？</li>
<li>怎么判断一段代码在调用 mmap？</li>
<li>seccomp 拦截后，用户态看到的是什么？</li>
</ul>
''')

CH["ar06-neon.html"] = dict(
    no="AR06", title="浮点、NEON 与算法识别",
    en="V0–V31、向量指令，以及怎么认出加密/哈希/校验",
    body='''
<p class="lead">浮点和向量指令是 ARM64 汇编里最容易劝退的部分，但也是最容易“看形状猜用途”的部分。</p>
''' + B.plain('''
<p>把 <code>V0–V31</code> 想成 32 个 128 位的大抽屉：既可以当 1 个 128 位整体，也可以拆成 4 个 32 位、8 个 16 位、16 个 8 位来同时算。名字里的 <code>s</code> / <code>d</code> / <code>q</code> / <code>v0.4s</code> 就是在说“这次按哪种宽度用”。</p>
<p>看到一堆 <code>ldr qN</code> 加 <code>eor</code> / <code>aes</code> / <code>sha</code> 指令，大概率是加密或哈希；看到 <code>fadd</code> / <code>fmul</code>，是浮点数学。先认类别，再抠细节。</p>
''') + '''
<h2 id="sec-1">AR06.1 向量寄存器与指令</h2>
''' + B.fig("f_ar06_neon.png", "AR06-1", "NEON / 浮点：128 位向量寄存器怎么用") + '''
''' + B.code_block("常见向量/浮点指令", '''; 浮点标量
fadd  s0, s1, s2          ; float a = b + c
fmul  d0, d1, d2          ; double a = b * c
fcmp  s0, s1
fmov  w0, s0              ; 把 float 位模式搬到通用寄存器

; NEON 向量（一次算 4 个 32 位）
add   v0.4s, v1.4s, v2.4s
ldr   q0, [x1]            ; 一次读 16 字节
eor   v0.16b, v1.16b, v2.16b  ; 16 字节异或

; 加密/哈希扩展
aese  v0.16b, v1.16b      ; AES 加密一轮
sha256h q0, q1, v2.4s     ; SHA-256 一轮''') + '''
<h2 id="sec-2">AR06.2 从形状猜算法</h2>
''' + flow("ar_algo_shape", "从指令形状猜用途", "先看数据宽度与指令类别，再定位常量与循环", [
    "大量 ldr qN + eor / add：块加密或校验",
    "出现 aese / sha256h：AES / SHA 硬件指令",
    "出现 sdiv / udiv 与取模：可能是哈希表或编码",
    "fadd / fmul / fsqrt：浮点数学或物理计算",
    "循环里对同一块数据反复异或移位：CRC 或简单混淆",
]) + '''
''' + B.tbl(["特征", "可能是什么", "下一步"], [
    ["aese / aesd / aesmc", "AES 加解密", "找密钥扩展与 IV"],
    ["sha1h / sha256h", "SHA 系列哈希", "找输入块与输出位置"],
    ["crc32cx / crc32cw", "CRC32 校验", "找多项式与初始值"],
    ["大量 eor + 移位 + 常量", "自定义校验 / 混淆", "提取常量，试写成公式"],
    ["vldr / vstr + 浮点", "数学运算", "对齐 C 代码，看参数类型"],
]) + '''
<aside class="note"><span class="note-tag">要点</span><div>浮点参数走 <code>V0–V7</code>，和整数参数 <code>X0–X7</code> 是两套寄存器。调用一个 <code>double f(double, int)</code> 时，第一个参数在 <code>D0</code>，第二个在 <code>W1</code>，别找错。</div></aside>

<h2 id="sec-3">AR06.3 本章自测</h2>
<ul>
<li><code>V0</code> 有哪几种宽度用法？</li>
<li>怎么快速判断一段汇编是不是在做 AES？</li>
<li>浮点参数和整数参数分别放在哪些寄存器？</li>
<li>看到大量 <code>eor</code> 和移位，应该先做什么？</li>
</ul>
''')

CH["ar07-read.html"] = dict(
    no="AR07", title="读汇编实战：从函数到逻辑",
    en="函数签名、结构体、循环、switch 的识别套路",
    body='''
<p class="lead">前面几章是零件，这一章讲怎么把零件拼回“人写的代码”。目标不是逐条翻译，而是快速恢复函数在干什么。</p>
''' + B.plain('''
<p>读一个陌生函数，按这个顺序走：先看它用了哪些参数和返回值（X0–X7、X0），再看它访问了哪些偏移（结构体长什么样），然后找循环（往回跳的 b.cond），最后看它调了谁（bl 的目标）。</p>
<p>不要从第一行开始逐条硬读。先画一张“数据从哪来、到哪去”的草图，再回头填细节。</p>
''') + '''
<h2 id="sec-1">AR07.1 五步读法</h2>
''' + flow("ar_read_steps", "读一个陌生函数的五步", "签名 → 结构体 → 循环 → 调用 → 语义", [
    "看入口：X0–X7 哪些被读、X0 最后写了什么 → 函数签名",
    "看访存：ldr/str 的偏移 → 结构体字段布局",
    "看回边：往回跳的 b.cond / cbz → 循环与数组遍历",
    "看 bl / blr：调用了哪些函数 → 它依赖什么",
    "合并：把每段翻译成一句话，拼出函数语义",
]) + '''
<h2 id="sec-2">AR07.2 函数签名与结构体</h2>
''' + B.code_block("从汇编反推 C 代码", '''; 假设函数开头：
;   str  x0, [x1, #8]     → 第一个参数（x0）存进第二个参数（x1）的 +8 字段
;   ldr  w2, [x0, #0x10]  → 第一个参数 +0x10 处是个 32 位字段
;   add  w0, w2, #1       → 返回值 = 该字段 + 1
;
; 反推：
;   int f(struct Obj *o, struct Ctx *c) {
;       c->field_8 = o;
;       return o->field_0x10 + 1;
;   }''') + '''
<h2 id="sec-3">AR07.3 循环与 switch</h2>
''' + B.code_block("循环的典型形状", '''loop:
    ldr   w2, [x0], #4      ; 取一个元素，指针后移 4
    cmp   w2, #0
    b.eq  done              ; 遇到 0 结束
    add   w1, w1, w2        ; 累加
    subs  w3, w3, #1        ; 计数器减 1
    b.ne  loop              ; 没到 0 继续
done:''') + '''
<p>循环的识别点很简单：<strong>有一条往回跳的分支</strong>。再看循环变量在哪、每次怎么变、结束条件是什么，就能知道它是遍历数组、求长度还是做校验。</p>
''' + B.tbl(["模式", "汇编特征", "对应源码"], [
    ["for (i=0;i<n;i++)", "计数器 +1，cmp 后 b.lt/b.ne 回跳", "最常见循环"],
    ["while (*p)", "ldr 后 cmp #0，b.eq 退出", "字符串/链表遍历"],
    ["switch", "边界检查 + 跳转表 + br", "多分支分发"],
    ["if / else", "cmp + b.cond + 两块汇合", "条件分支"],
]) + '''
<h2 id="sec-4">AR07.4 本章自测</h2>
<ul>
<li>怎么从汇编判断一个函数的参数个数？</li>
<li>怎么判断 <code>[x0, #0x10]</code> 是结构体字段而不是数组元素？</li>
<li>循环的结束条件通常体现在哪几条指令上？</li>
<li>为什么要先看 bl 的目标？</li>
</ul>
''')

CH["ar08-tools.html"] = dict(
    no="AR08", title="反汇编与动态验证",
    en="objdump / llvm-objdump / IDA / Frida，把静态结论跑一遍",
    body='''
<p class="lead">静态读出来的结论，要用动态手段验证一遍。工具不用多，几个顺手的就够。</p>
''' + B.plain('''
<p>静态反汇编告诉你“可能怎么走”，动态调试告诉你“实际怎么走”。特别是函数指针、跳转表、JNI 注册、壳的运行时解密，静态经常看不全，必须跑起来看。</p>
''') + '''
<h2 id="sec-1">AR08.1 工具链</h2>
''' + B.tbl(["工具", "用途", "常用命令"], [
    ["llvm-objdump", "反汇编 .so / .o", "llvm-objdump -d --no-show-raw-insn lib.so"],
    ["readelf", "段、符号、重定位", "readelf -sW lib.so"],
    ["nm / objdump -t", "符号表", "nm -D lib.so"],
    ["IDA / Ghidra / Binary Ninja", "图形化反编译", "导入后按 F5 看伪代码"],
    ["Frida", "运行时读寄存器 / 改指令", "Interceptor.attach + Thread.backtrace"],
    ["gdb / lldb", "单步与断点", "b *addr; si; info registers"],
]) + '''
<h2 id="sec-2">AR08.2 动态验证</h2>
''' + B.code_block("用 Frida 看一个函数的参数和返回", '''const addr = Module.findBaseAddress("libfoo.so").add(0x1234);
Interceptor.attach(addr, {
  onEnter(args) {
    console.log("x0=", args[0], "x1=", args[1]);
  },
  onLeave(retval) {
    console.log("ret=", retval);
  }
});''') + '''
''' + flow("ar_static_dynamic", "静态与动态互相印证", "静态提假设 → 动态打点 → 回到静态修正", [
    "反汇编定位候选函数与关键分支",
    "提出假设：这个函数在做什么、参数是什么",
    "Frida / gdb 在入口与分支处打点，记录真实值",
    "对照假设，修正结构体偏移或控制流判断",
    "把验证过的结论写回笔记，继续下一个函数",
]) + '''
<h2 id="sec-3">AR08.3 常见坑</h2>
<ul>
<li><strong>地址算错</strong>：文件偏移 ≠ 虚拟地址，要看段表换算。</li>
<li><strong>Thumb / ARM 模式</strong>：64 位没有 Thumb，但 32 位库里常见，别混用。</li>
<li><strong>内联与优化</strong>：<code>-O2</code> 后函数边界会消失，先看符号再看调用关系。</li>
<li><strong>PAC / BTI</strong>：新设备上 <code>bl</code> 目标可能带指针认证，反汇编显示会不一样。</li>
<li><strong>壳的运行时解密</strong>：静态看到的是加密数据，要在解密后 dump 或直接动态跟。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>不要迷信反编译器的伪代码：它有时会丢类型、错判循环。伪代码用来快速理解，最终结论回到汇编与动态验证上。</div></aside>

<h2 id="sec-4">AR08.4 本章自测</h2>
<ul>
<li>文件偏移和虚拟地址怎么换算？</li>
<li>Frida 的 <code>args</code> 对应哪些寄存器？</li>
<li>为什么 <code>-O2</code> 会让函数边界变得难认？</li>
<li>壳的代码静态看不懂时，下一步做什么？</li>
</ul>
''')

ORDER = [
    ("ar01-regs.html", "AR01", "ARM64 指令集与寄存器全景"),
    ("ar02-loadstore.html", "AR02", "加载、存储与寻址模式"),
    ("ar03-alu.html", "AR03", "运算、位操作与条件码"),
    ("ar04-branch.html", "AR04", "分支、调用与栈帧"),
    ("ar05-syscall.html", "AR05", "系统调用与异常进入"),
    ("ar06-neon.html", "AR06", "浮点、NEON 与算法识别"),
    ("ar07-read.html", "AR07", "读汇编实战：从函数到逻辑"),
    ("ar08-tools.html", "AR08", "反汇编与动态验证"),
]

SUB = {
    "ar01-regs.html": "31 个通用寄存器、调用约定与 32/64 位",
    "ar02-loadstore.html": "ldr/str、寻址模式、结构体偏移与栈帧",
    "ar03-alu.html": "算术逻辑、移位位域、NZCV 与条件选择",
    "ar04-branch.html": "b/bl/blr/ret、x29 回溯与 switch 跳转表",
    "ar05-syscall.html": "svc #0、调用号、strace 与 seccomp",
    "ar06-neon.html": "V0–V31、向量指令与加密哈希识别",
    "ar07-read.html": "签名、结构体、循环、分支的识别套路",
    "ar08-tools.html": "objdump/IDA/Frida/gdb 与常见坑",
}


def build():
    for i, (fn, no, title) in enumerate(ORDER):
        prev = None if i == 0 else (ORDER[i - 1][0], "%s %s" % (ORDER[i - 1][1], ORDER[i - 1][2]))
        nxt = None if i == len(ORDER) - 1 else (ORDER[i + 1][0], "%s %s" % (ORDER[i + 1][1], ORDER[i + 1][2]))
        c = CH[fn]
        html_text = B.chapter_shell(no, c["title"], c["en"], c["body"], prev, nxt)
        B.write_chapter(fn, html_text)
    cards = "\n".join(
        '<a class="card" href="../ch/%s"><span class="k" style="background:#2563eb">%s</span><h3>%s</h3><p>%s</p></a>'
        % (fn, no, title, SUB[fn]) for fn, no, title in ORDER)
    body = ('<article><div class="ch-head"><span class="ch-no">ARM64</span><h1>第十二部 · ARM64 汇编</h1>'
            '<p class="ch-en">共 8 讲</p></div><p class="lead">从寄存器与寻址，到分支、系统调用、NEON，'
            '再到读汇编与动态验证：把 so 反汇编从“看不懂”变成“有套路”。</p><div class="cards">%s</div></article>' % cards)
    html_text = B.chapter_shell("ARM64", "第十二部 · ARM64 汇编", "共 8 讲", body, None, None)
    open(os.path.join(B.ROOT, "part", "12-arm64.html"), "w", encoding="utf-8").write(html_text)
    print("wrote part/12-arm64.html")


if __name__ == "__main__":
    build()
