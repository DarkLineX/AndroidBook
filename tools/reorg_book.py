# -*- coding: utf-8 -*-
"""重新整理全书：去重、按学习顺序重排、把实战训练营放到最后。"""
import os, re, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib, mkbook

ROOT = booklib.ROOT

# ── 1. 读取现有导航，建立 章节文件 -> (编号, 标题) 映射 ──────────────
old_parts = booklib.read_nav_parts()
CH = {}
for p in old_parts:
    for (href, num, title) in p["items"]:
        CH[os.path.basename(href)] = (num, title)
# 兜底：若某章不在当前导航（例如上一轮遗漏的 ROM 部），从章节页标题提取
for f in glob.glob(os.path.join(ROOT, "ch", "*.html")):
    b = os.path.basename(f)
    if b in CH:
        continue
    s0 = open(f, encoding="utf-8").read()
    m = re.search(r'<title>([^<]+)</title>', s0)
    m2 = re.search(r'<span class="ch-no">([^<]+)</span><h1>([^<]+)</h1>', s0)
    if m2:
        CH[b] = (m2.group(1).strip(), m2.group(2).strip())
    elif m:
        parts_t = m.group(1).strip().split(" ", 1)
        CH[b] = (parts_t[0], parts_t[1] if len(parts_t) > 1 else parts_t[0])

# ── 2. 去重：删除与其他章节高度重复的 4 讲 ───────────────────────
REMOVE_CH = ["p08-ai-vmp.html", "ev02-signature.html", "np06-captcha-fp.html", "tk02-runtime.html"]
for f in REMOVE_CH:
    p = os.path.join(ROOT, "ch", f)
    if os.path.exists(p):
        os.remove(p)
        print("removed duplicate chapter:", f)

# EV06 标题调整 + 去掉与 TK03 重复的保活正文
EV06_TITLE = "内核态检测与侧信道"
ev6 = os.path.join(ROOT, "ch", "ev06-kernel.html")
s = open(ev6, encoding="utf-8").read()
s = s.replace("EV06 内核态检测、侧信道与保活机制", "EV06 " + EV06_TITLE)
s = s.replace("<h1>内核态检测、侧信道与保活机制</h1>", "<h1>%s</h1>" % EV06_TITLE)
s = s.replace("进程保活与墓碑机制也是系统层的博弈：Android 为了省电杀后台，App 为了活着找各种办法。",
              "保活与墓碑属于系统机制，放到第十七部展开；本章聚焦内核态检测与侧信道。")
i = s.find('<h2 id="sec-5">EV06.5 保活与墓碑机制</h2>')
j = s.find('<h2 id="sec-6">', i)
if i > 0 and j > i:
    new_sec = ('<h2 id="sec-5">EV06.5 保活与墓碑：交给系统机制篇</h2>\n'
               '<p>保活手段、进程优先级与 Cached app freezer 的完整机制放在 <a href="tk03-keepalive.html">TK03 · 保活、进程优先级与墓碑机制</a>；'
               '本节只保留内核检测视角：被冻结的进程不占用 CPU、无法执行代码，冻结状态可从 <code>/proc/&lt;pid&gt;/cgroup</code> 观察，'
               '分析保活时要把系统限制、冻结状态与真实进程存活区分开。</p>\n')
    s = s[:i] + new_sec + s[j:]
s = s.replace("<li>常见的 App 保活手段有哪些？现代系统如何限制？</li>",
              "<li>被冻结的进程与仍可运行的进程，在可观测状态上有什么不同？</li>")
open(ev6, "w", encoding="utf-8").write(s)
CH["ev06-kernel.html"] = (CH["ev06-kernel.html"][0], EV06_TITLE)

# ── 3. 新的部结构（循序渐进，训练营放最后）────────────────────────
def items(*fs):
    out = []
    for f in fs:
        num, title = CH[f]
        out.append((f, num, title))
    return out

PARTS = [
    {
        "file": "01-basics.html", "badge": "入门", "color": "#2563eb",
        "title": "第一部 · 入门与 Android 系统基础",
        "lead": "先建立全景图：工具链与发展脉络，再到手机启动、App 启动、linker、DEX、Binder、ptrace 与 Zygisk——后面所有内容都挂在这条运行链上。",
        "items": items("tk01-tools.html", "tk06-history.html", "15-scrcpy.html", "02-abl.html",
                       "05-zygote.html", "06-open.html", "14-dex.html", "13-binder.html",
                       "07-ptrace.html", "08-fork.html"),
    },
    {
        "file": "02-arm64.html", "badge": "ARM64", "color": "#0ea5e9",
        "title": "第二部 · ARM64 汇编基础",
        "lead": "看懂 so 之前先看懂指令：寄存器、寻址、条件码、栈帧、系统调用与 NEON，最后落到读汇编与动态验证。",
        "items": items("ar01-regs.html", "ar02-loadstore.html", "ar03-alu.html", "ar04-branch.html",
                       "ar05-syscall.html", "ar06-neon.html", "ar07-read.html", "ar08-tools.html"),
    },
    {
        "file": "03-apk.html", "badge": "APK", "color": "#2563eb",
        "title": "第三部 · APK 工程与 Java 层",
        "lead": "从解包、Manifest 与资源表、smali 补丁、签名重签到回编译，再把 Java Hook 原理接上：这是分析 APK 的基本功。",
        "items": items("ab01-structure.html", "ab02-manifest-arsc.html", "ab03-smali.html",
                       "ab04-sign.html", "ab05-integrity.html", "ab06-repack.html", "12-java.html"),
    },
    {
        "file": "04-root.html", "badge": "ROOT", "color": "#7c3aed",
        "title": "第四部 · Root、TEE 与 Hook 基础",
        "lead": "APatch、TEE 硬件证明与 Keybox、Hook 原理、注入检测与 root 检测：先理解信任链与检测链，再谈对抗。",
        "items": items("01-patch.html", "03-tee.html", "03b-keybox.html", "09-frida.html",
                       "11.html", "04.html"),
    },
    {
        "file": "05-frida.html", "badge": "FRIDA", "color": "#2563eb",
        "title": "第五部 · Frida 与动态调试",
        "lead": "从源码看 Frida 如何启动、注入、跑脚本、处理 SELinux 与 linker，最后用一讲基础 hook 脚本把检测与算法分析串起来。",
        "items": items("10-frida.html", "f01-server.html", "f02-gumjs.html", "f03-java.html",
                       "f04-webservice.html", "f05-patch.html", "f06-pthread.html", "f07-follow.html",
                       "f08-glib.html", "f09-relocation.html", "f10-bionic.html", "f11-maps.html", "16.html"),
    },
    {
        "file": "06-lsposed.html", "badge": "LSPosed", "color": "#7c3aed",
        "title": "第六部 · LSPosed 运行时工程",
        "lead": "LSPlant 如何改 ArtMethod、模块回调与去优化、ClassLoader 与 DEX 生命周期、版本适配与侧信道验证矩阵。",
        "items": items("l01-zygisk.html", "l02-artmethod.html", "l03-hookitem.html", "l04-sharedmemory.html",
                       "l05-native.html", "l06-bridge.html", "l07-generated.html", "l08-moving.html",
                       "l09-classloader.html", "l10-hook.html"),
    },
    {
        "file": "07-kernel.html", "badge": "内核", "color": "#2563eb",
        "title": "第七部 · 内核基础",
        "lead": "进程调度、内存管理、异常与信号、VFS、内核追踪、BTF、KASLR、SELinux——做 KPM 与内核逆向之前的地基。",
        "items": items("k01-fork.html", "k02-vma.html", "k03-vector.html", "k04-file.html",
                       "k05-printk.html", "k06-image.html", "k07-kallsyms.html", "k08-domain.html"),
    },
    {
        "file": "08-kernel-eng.html", "badge": "KPM/KR", "color": "#7c3aed",
        "title": "第八部 · 内核工程与漏洞利用",
        "lead": "KPM 模块生命周期、只读观测面、Text Shadow、单步与硬件断点，再到内核镜像、SLUB、UAF、提权与加固。",
        "items": items("m01-kpm.html", "m02-maps.html", "m03-trampoline.html", "m04-cpu.html",
                       "m05-inherit.html", "m06-inode.html", "m07-oem.html",
                       "kr01-image.html", "kr02-symbols.html", "kr03-memory.html", "kr04-heap.html",
                       "kr05-vuln.html", "kr06-exploit.html", "kr07-privesc.html", "kr08-hardening.html",
                       "kr09-debug.html", "kr10-module.html"),
    },
    {
        "file": "09-rom.html", "badge": "ROM", "color": "#0ea5e9",
        "title": "第九部 · ROM 编译与定制",
        "lead": "从 AOSP 构建、设备树、Soong、内核与 GKI，到 AVB、分区、SELinux、OTA 与移植：把一台设备从头编成能开机的定制系统。",
        "items": items("r01-aosp.html", "r02-device.html", "r03-soong.html", "r04-kernel.html",
                       "r05-avb.html", "r06-partitions.html", "r07-custom.html", "r08-selinux.html",
                       "r09-ota.html", "r10-porting.html"),
    },
    {
        "file": "10-shell.html", "badge": "壳", "color": "#dc2626",
        "title": "第十部 · 企业壳与脱壳",
        "lead": "从 DexProtect、Promon 到主流壳图鉴、主动调用脱壳、自定义 linker 与 eBPF 观测：把企业壳拆成可执行的步骤。",
        "items": items("d01.html", "d02-vmp.html", "d03.html", "d04-families.html",
                       "d05-active-unpack.html", "d06-custom-linker.html", "d07-ebpf-dex.html"),
    },
    {
        "file": "11-obfuscate.html", "badge": "VMP", "color": "#7c3aed",
        "title": "第十一部 · 混淆与 VMP",
        "lead": "编译原理与 IR 是底层工具：识别 OLLVM、去平坦化、清间接跳转与字符串混淆，最后进入 VMP handler 表与字节码还原。",
        "items": items("p01-cfg.html", "p02.html", "p03-ollvm.html", "p04-deflat.html",
                       "p05-indirect.html", "p06-string-obf.html", "p07-vmp.html"),
    },
    {
        "file": "12-unidbg.html", "badge": "模拟", "color": "#0ea5e9",
        "title": "第十二部 · 模拟执行：Unicorn 与 unidbg",
        "lead": "把 so 搬进沙盒：Unicorn 与 unidbg 基础、补环境、加载调用、算法还原与真机互验，逐条指令当显微镜用。",
        "items": items("u01-unicorn.html", "u02-env.html", "u03-call.html", "u04-pure.html",
                       "u05-risk.html", "u06-verify.html"),
    },
    {
        "file": "13-network.html", "badge": "NET", "color": "#059669",
        "title": "第十三部 · 抓包、协议与风控对抗",
        "lead": "从代理与证书到 pinning、网卡层抓包、HTTP/2 与 protobuf、自定义 TCP，再到请求重放与签名复现。",
        "items": items("np01-capture.html", "np02-pinning.html", "np03-kernel-capture.html",
                       "np04-protocol.html", "np05-replay.html"),
    },
    {
        "file": "14-evasion.html", "badge": "EV", "color": "#dc2626",
        "title": "第十四部 · 检测对抗与隐藏工程",
        "lead": "检测面地图、模拟器与多开环境、Frida 魔改与 Gadget、ART 内存特征与内核侧信道——知道壳在查什么，再选成本最低的隐藏方案。",
        "items": items("ev01-surface.html", "ev03-env.html", "ev04-frida-hide.html",
                       "ev05-art-detect.html", "ev06-kernel.html"),
    },
    {
        "file": "15-game.html", "badge": "GAME", "color": "#d97706",
        "title": "第十五部 · 游戏与跨平台逆向",
        "lead": "Unity IL2CPP、Lua 脚本、Flutter、React Native 与 WebView：当业务离开 Java 与常规 native 之后，该从哪里下手。",
        "items": items("gc01-il2cpp.html", "gc02-dump.html", "gc03-lua.html",
                       "gc04-unity-protect.html", "gc05-crossplat.html"),
    },
    {
        "file": "16-ai.html", "badge": "AI", "color": "#7c3aed",
        "title": "第十六部 · AI 辅助逆向",
        "lead": "MCP 工具链、LLM 静态分析与去混淆、AI 还原 VMP 与签名算法、自动化采集与验证流水线。",
        "items": items("ai01-mcp.html", "ai02-llm-static.html", "ai03-ai-vmp.html", "ai04-pipeline.html"),
    },
    {
        "file": "17-security.html", "badge": "SEC", "color": "#059669",
        "title": "第十七部 · 安全评估、恶意样本与合规",
        "lead": "恶意样本分析、隐私合规、移动取证、MASTG 评估与应用漏洞测试：把逆向能力用在防御、评估与合规场景。",
        "items": items("ms01-malware.html", "ms02-privacy.html", "ms03-forensics.html",
                       "ms04-mastg.html", "ms05-vuln.html"),
    },
    {
        "file": "18-toolkit.html", "badge": "TK", "color": "#2563eb",
        "title": "第十八部 · 系统机制与题库",
        "lead": "保活与墓碑、多开与虚拟化、CTF 题型与刷题路线：补上系统机制与练习路径，然后进入实战训练营。",
        "items": items("tk03-keepalive.html", "tk04-virtual.html", "tk05-ctf.html"),
    },
    {
        "file": "19-practice.html", "badge": "实战", "color": "#dc2626",
        "title": "第十九部 · 实战训练营",
        "lead": "六组带交付物的训练任务：检测绕过、算法提取、隐藏循环、抓包签名、Unity IL2CPP、Flutter——把前面学到的东西全部用一遍。",
        "items": items("t01.html", "t02-hook.html", "t03.html", "t04-proto.html", "t05-unity.html", "t06-flutter.html"),
    },
]

PART_DESC = {
    "01-basics.html": "工具链、发展史、自动化，加上启动链、linker、DEX、Binder、ptrace 与 Zygisk。",
    "02-arm64.html": "寄存器、寻址、条件码、栈帧、系统调用与 NEON，最后落到读汇编。",
    "03-apk.html": "解包、Manifest 与资源表、smali、签名重签、完整性校验、回编译与 Java Hook。",
    "04-root.html": "APatch、TEE 与 Keybox、Hook 原理、注入检测与 root 检测。",
    "05-frida.html": "源码启动、注入、IPC、SELinux、Stalker、自定义 linker 与 hook 脚本。",
    "06-lsposed.html": "LSPlant、回调链、ClassLoader、DEX 生命周期、版本适配与验证矩阵。",
    "07-kernel.html": "调度、内存、异常、VFS、追踪、BTF、KASLR 与 SELinux。",
    "08-kernel-eng.html": "KPM 模块、Text Shadow、单步与硬件断点，以及内核堆、UAF、提权与加固。",
    "09-rom.html": "AOSP 构建、设备树、Soong、GKI、AVB、分区、SELinux、OTA 与移植。",
    "10-shell.html": "DexProtect、Promon、壳图鉴、主动调用脱壳、自定义 linker 与 eBPF 观测。",
    "11-obfuscate.html": "OLLVM 识别、去平坦化、间接跳转与字符串混淆、VMP handler 与字节码还原。",
    "12-unidbg.html": "Unicorn 与 unidbg、补环境、加载调用 so、算法还原与真机互验。",
    "13-network.html": "证书与代理、pinning、网卡抓包、HTTP/2 与 protobuf、自定义 TCP、请求重放。",
    "14-evasion.html": "检测面、模拟器与多开、Frida 魔改、ART 内存特征与内核侧信道。",
    "15-game.html": "IL2CPP、Lua、热更保护、Flutter、React Native 与 WebView。",
    "16-ai.html": "MCP、LLM 静态分析、AI 还原 VMP 与签名算法、自动化验证流水线。",
    "17-security.html": "恶意样本、隐私合规、移动取证、MASTG 评估与应用漏洞测试。",
    "18-toolkit.html": "保活与墓碑、多开与虚拟化、CTF 题型与刷题路线。",
    "19-practice.html": "六组带交付物的训练：检测、算法、隐藏循环、抓包签名、Unity 与 Flutter。",
}

# ── 4. 生成 18 个部页 ──────────────────────────────────────────────
tpl = open(os.path.join(ROOT, "part", "99-appendix.html"), encoding="utf-8").read()
head = tpl[:tpl.index('<main class="content">')]
for meta in PARTS:
    h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % meta["title"], head, count=1, flags=re.S)
    cards = []
    for (file, num, title) in meta["items"]:
        cs = open(os.path.join(ROOT, "ch", file), encoding="utf-8").read()
        mm = re.search(r'<p class="ch-en">(.*?)</p>', cs, re.S)
        tagline = mm.group(1).strip() if mm else ""
        cards.append('<a class="card" href="../ch/%s"><span class="k" style="background:%s">%s</span>'
                     '<h3>%s</h3><p>%s</p></a>' % (file, meta["color"], num, title, tagline))
    body = ('<main class="content">\n<article><div class="ch-head"><span class="ch-no">%s</span>'
            '<h1>%s</h1><p class="ch-en">共 %d 讲</p></div><p class="lead">%s</p>'
            '<div class="cards">%s</div></article>\n\n</main>\n<script src="../app.js"></script>\n</body>\n</html>\n'
            % (meta["badge"], meta["title"], len(meta["items"]), meta["lead"], "".join(cards)))
    open(os.path.join(ROOT, "part", meta["file"]), "w", encoding="utf-8").write(h + body)
    print("wrote part/" + meta["file"], len(meta["items"]))

# 删除旧部页（保留新部页与附录）
keep = {m["file"] for m in PARTS} | {"99-appendix.html"}
for f in glob.glob(os.path.join(ROOT, "part", "*.html")):
    if os.path.basename(f) not in keep:
        os.remove(f)
        print("removed old part page:", os.path.basename(f))

# ── 5. 更新 index：统计、正文数字、卡片、读法 ──────────────────────
ip = os.path.join(ROOT, "index.html")
s = open(ip, encoding="utf-8").read()
# 统计实际章节与流程图
ch_files = [f for f in glob.glob(os.path.join(ROOT, "ch", "*.html"))]
total_ch = len(ch_files)
flows = sum(len(re.findall(r'<figure class="flow"', open(f, encoding="utf-8").read())) for f in ch_files)
total_parts = len(PARTS) + 1  # 含附录
s = re.sub(r'<div class="stat"><b>\d+</b><span>讲正文</span></div>',
           '<div class="stat"><b>%d</b><span>讲正文</span></div>' % total_ch, s)
s = re.sub(r'<div class="stat"><b>\d+</b><span>个部分</span></div>',
           '<div class="stat"><b>%d</b><span>个部分</span></div>' % total_parts, s)
s = re.sub(r'<div class="stat"><b>\d+</b><span>幅流程图</span></div>',
           '<div class="stat"><b>%d</b><span>幅流程图</span></div>' % flows, s)
s = re.sub(r'另外画了 <b>\d+ 幅流程图</b>', '另外画了 <b>%d 幅流程图</b>' % flows, s)
s = re.sub(r'\d+ 幅流程图把“谁先谁后”摆出来', '%d 幅流程图把“谁先谁后”摆出来' % flows, s)
s = s.replace('<p class="sub">从 APK 工程、抓包协议到内核与运行时的一条百科全书式教程</p>',
              '<p class="sub">从入门到实战，按学习顺序重排的 Android 逆向全书</p>')
s = s.replace('这不是一本“技巧合集”，而是一本<b>按能力阶梯组织</b>的工程手册。全书围绕三条主线展开：',
              '这不是一本“技巧合集”，而是按“基础 → 工具 → 深入 → 实战”重新编排的工程手册，重复内容已合并。全书围绕三条主线展开：')
# 替换卡片
start = s.index('<div class="cards">')
end = s.index('</div>\n<h2>怎么读</h2>', start)
idx_cards = []
for meta in PARTS:
    desc = PART_DESC.get(meta["file"], meta["lead"])
    idx_cards.append('<a class="card" href="./part/%s"><span class="k" style="background:%s">%s</span>'
                     '<h3>%s</h3><p>%d 讲 · %s</p></a>'
                     % (meta["file"], meta["color"], meta["badge"], meta["title"], len(meta["items"]), desc))
s = s[:start] + '<div class="cards">' + "".join(idx_cards) + s[end:]
open(ip, "w", encoding="utf-8").write(s)
print("index updated: chapters=%d parts=%d flows=%d" % (total_ch, total_parts, flows))

# ── 6. 更新导航与分页 ─────────────────────────────────────────────
appendix = None
for p in old_parts:
    if os.path.basename(p["href"]) == "99-appendix.html":
        appendix = p
new_parts = []
for meta in PARTS:
    nav_items = [("./ch/" + f, num, title) for (f, num, title) in meta["items"]]
    new_parts.append({"href": "./part/" + meta["file"], "title": meta["title"], "items": nav_items})
if appendix:
    new_parts.append({"href": "./part/99-appendix.html", "title": appendix["title"], "items": appendix["items"]})
mkbook.save_index_nav(new_parts)
booklib.rebuild_nav(new_parts)
mkbook.pager_rebuild()
print("DONE")