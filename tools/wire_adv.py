# -*- coding: utf-8 -*-
"""把新增进阶章节接入导航、部页、首页与统计。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib
from mkbook import save_index_nav, pager_rebuild

ROOT = booklib.ROOT

NEW = {
    "02-arm64.html": [
        ("ne01-elf.html", "NE01", "ELF 文件结构：段、节、符号与重定位"),
        ("ne02-linker.html", "NE02", "动态链接：linker、PLT/GOT 与 init_array"),
        ("ne03-arm32.html", "NE03", "ARM32 / Thumb 汇编快速对照"),
        ("ne04-ida-ghidra.html", "NE04", "IDA / Ghidra：so 静态分析工作流"),
        ("ne05-cpp.html", "NE05", "C++ 逆向：RTTI、虚表与结构体恢复"),
        ("ne06-native-hook.html", "NE06", "Native Hook 进阶：inline、PLT/GOT 与 DBI"),
        ("ne07-so-pack.html", "NE07", "so 加固、ELF 混淆与内存 dump 修复"),
        ("ne08-native-debug.html", "NE08", "Native 调试与反调试：gdb/lldb、断点与信号"),
    ],
    "03-apk.html": [
        ("rt01-art.html", "RT01", "ART 总览：dex2oat、AOT/JIT 与解释器"),
        ("rt02-art-isa.html", "RT02", "ART 指令、Quick 代码与桥接"),
        ("rt03-art-object.html", "RT03", "ART 对象布局、句柄与 GC"),
        ("rt04-classload.html", "RT04", "类加载、ClassLoader 与 DEX 打开"),
        ("rt05-dispatch.html", "RT05", "方法调用、虚表与 Hook 点"),
        ("rt06-jni.html", "RT06", "JNI 机制与 JNIEnv 调用"),
        ("rt07-jvmti.html", "RT07", "JVMTI、调试接口与内存遍历"),
        ("rt08-dex-rebuild.html", "RT08", "ART 内存 DEX 重建与回填"),
        ("rt09-systemserver.html", "RT09", "Framework 启动：SystemServer 与系统服务"),
        ("rt10-framework.html", "RT10", "Binder 框架、AMS/PMS 与组件启动"),
    ],
    "10-shell.html": [
        ("sh01-360.html", "SH01", "360 加固：整体加密、壳加载与脱壳路径"),
        ("sh02-bangcle.html", "SH02", "梆梆加固：类抽取与运行时回填"),
        ("sh03-vendors.html", "SH03", "爱加密、腾讯乐固与网易易盾路线对比"),
        ("sh04-app-hijack.html", "SH04", "壳的 Application 替换与初始化还原"),
        ("sh05-anti-unpack.html", "SH05", "反脱壳与反 dump：检测面、守护与应对"),
        ("sh06-auto.html", "SH06", "壳的自动化识别、批量处理与评估"),
    ],
    "14-evasion.html": [
        ("ev07-root-hide.html", "EV07", "Root 隐藏：Magisk、Zygisk、KernelSU 与 SUSFS"),
        ("ev08-integrity.html", "EV08", "Play Integrity、Key Attestation 与设备完整性"),
        ("ev09-anti-debug.html", "EV09", "反调试系统化：检测、时序与多进程"),
        ("ev10-anti-hook.html", "EV10", "反 Hook 与内存完整性检测"),
        ("ev11-noroot.html", "EV11", "无 Root 与云手机环境：Gadget、容器与虚拟化"),
        ("ev12-quality.html", "EV12", "隐藏工程的质量：兼容性、回归与失效分析"),
    ],
    "17-security.html": [
        ("ms06-vuln.html", "MS06", "Android 漏洞全景：组件、Native 与利用链"),
    ],
}

PART_META = {
    "02-arm64.html": {
        "title": "第二部 · ARM64、ELF 与 Native 逆向",
        "badge": "ARM64",
        "lead": "先掌握 ARM64 指令与汇编阅读，再把 ELF 结构、动态链接、ARM32/Thumb 与 IDA/Ghidra 工具链接上——分析任意 so 的基础。",
        "desc": "ARM64 汇编打底，补上 ELF、动态链接、ARM32/Thumb、IDA/Ghidra、C++ 与 Native Hook。",
    },
    "03-apk.html": {
        "title": "第三部 · APK、Java 与 Android 运行时",
        "badge": "APK",
        "lead": "从 APK 结构、smali、签名与重打包，到 Java Hook，再深入 ART 对象、类加载、方法分派、JNI 与 Framework 启动链——把 Java 层与运行时打通。",
        "desc": "APK 解包/签名/重打包之后，深入 ART 对象、类加载、JNI、SystemServer 与 Framework 启动链。",
    },
    "10-shell.html": {
        "title": "第十部 · 企业壳、脱壳与反脱壳",
        "badge": "壳",
        "lead": "从 DexProtect、Promon 到 360、梆梆、爱加密、乐固、易盾等主流方案，再到 Application 接管、反脱壳与自动化识别——覆盖企业壳对抗的完整链路。",
        "desc": "DexProtect/Promon 与主流壳图鉴，加 360/梆梆/爱加密/乐固/易盾拆解与反脱壳实战。",
    },
    "14-evasion.html": {
        "title": "第十四部 · 检测对抗与隐藏工程",
        "badge": "EV",
        "lead": "从检测面、模拟器与 Frida 魔改，到内核侧信道、Root 隐藏、设备完整性、反调试与反 Hook——系统化建设隐藏工程。",
        "desc": "检测面对抗之后，补 Root 隐藏、设备完整性、反调试、反 Hook、无 Root 与回归工程。",
    },
    "17-security.html": {
        "title": "第十七部 · 安全评估、漏洞与合规",
        "badge": "SEC",
        "lead": "恶意样本、隐私合规、移动取证、MASTG 评估、应用漏洞测试，以及 Android 组件/Native 漏洞全景与披露流程。",
        "desc": "恶意样本、隐私合规、取证、MASTG、漏洞测试，加 Android 组件/Native 漏洞全景。",
    },
}

parts = booklib.read_nav_parts()
for p in parts:
    fn = p["href"].split("/")[-1]
    if fn in PART_META:
        p["title"] = PART_META[fn]["title"]
        existing = {it[0].split("/")[-1] for it in p["items"]}
        for (chfile, num, title) in NEW[fn]:
            if chfile not in existing:
                p["items"].append(("./ch/" + chfile, num, title))

save_index_nav(parts)
booklib.rebuild_nav(parts)
pager_rebuild()

# 重写 5 个部页
for p in parts:
    fn = p["href"].split("/")[-1]
    if fn not in PART_META:
        continue
    meta = PART_META[fn]
    path = os.path.join(ROOT, "part", fn)
    old = open(path, encoding="utf-8").read()
    head = old[:old.index('<main class="content">')]
    head = re.sub(r'<title>.*?</title>', '<title>%s</title>' % meta["title"], head, count=1)
    mcol = re.search(r'background:(#[0-9a-fA-F]+)', old)
    color = mcol.group(1) if mcol else "#2563eb"
    cards = []
    for (ih, num, title) in p["items"]:
        cs = open(os.path.join(ROOT, "ch", os.path.basename(ih)), encoding="utf-8").read()
        mm = re.search(r'<p class="ch-en">(.*?)</p>', cs, re.S)
        tagline = mm.group(1).strip() if mm else ""
        cards.append('<a class="card" href="../ch/%s"><span class="k" style="background:%s">%s</span>'
                     '<h3>%s</h3><p>%s</p></a>' % (os.path.basename(ih), color, num, title, tagline))
    art = ('<article><div class="ch-head"><span class="ch-no">%s</span><h1>%s</h1>'
           '<p class="ch-en">共 %d 讲</p></div><p class="lead">%s</p>'
           '<div class="cards">%s</div></article>\n' % (meta["badge"], meta["title"], len(p["items"]), meta["lead"], "".join(cards)))
    out = head + '<main class="content">\n' + art + '\n</main>\n<script src="../app.js"></script>\n</body>\n</html>\n'
    open(path, "w", encoding="utf-8").write(out)
    print("rewrote part/" + fn, len(p["items"]))

# 更新首页卡片与统计
idx_path = os.path.join(ROOT, "index.html")
idx = open(idx_path, encoding="utf-8").read()
for fn, meta in PART_META.items():
    # find card by href
    pat = re.compile(r'<a class="card" href="\./part/%s">.*?</a>' % re.escape(fn), re.S)
    m = pat.search(idx)
    if m:
        oldcard = m.group(0)
        badge = re.search(r'<span class="k" style="background:(#[0-9a-fA-F]+)">([^<]+)</span>', oldcard)
        color, btxt = (badge.group(1), badge.group(2)) if badge else ("#2563eb", meta["badge"])
        cnt = 0
        for p in parts:
            if p["href"].endswith(fn):
                cnt = len(p["items"])
        newcard = ('<a class="card" href="./part/%s"><span class="k" style="background:%s">%s</span>'
                   '<h3>%s</h3><p>%d 讲 · %s</p></a>' % (fn, color, btxt, meta["title"], cnt, meta["desc"]))
        idx = idx[:m.start()] + newcard + idx[m.end():]
    else:
        print("CARD NOT FOUND", fn)

idx = re.sub(r'<div class="stat"><b>147</b><span>讲正文</span></div>',
             '<div class="stat"><b>178</b><span>讲正文</span></div>', idx)
idx = re.sub(r'<div class="stat"><b>153</b><span>幅流程图</span></div>',
             '<div class="stat"><b>184</b><span>幅流程图</span></div>', idx)
idx = idx.replace('153 幅流程图', '184 幅流程图')
open(idx_path, "w", encoding="utf-8").write(idx)
print("index updated")