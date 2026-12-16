# -*- coding: utf-8 -*-
"""总装：生成 56 个新章节、7 个新部页、扩写旧部页、更新 index 与全站导航/分页。"""
import os, re, sys, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib
import mkbook

ROOT = booklib.ROOT
TOOLS = os.path.dirname(os.path.abspath(__file__))

# 1. 运行全部内容模块（重复导入幂等，重新写出章节）
for mod in ("new_d_p", "new_t_u", "new_13_15", "new_16_17", "new_18_19"):
    m = importlib.import_module(mod)
    importlib.reload(m)

REG = {r["file"]: r for r in mkbook.REGISTRY}
print("registry chapters:", len(REG))

COLOR = "#2563eb"

# 需要扩写的旧部：每个部追加的章节及卡片描述
EXT = {
    "06-shell.html": {
        "lead": "从 DexProtect、Promon 到主流壳图鉴、主动调用脱壳、自定义 linker 与 eBPF 观测：把企业壳实战补齐成完整链路。",
        "items": [
            ("d04-families.html", "从文件名到检测面，先认出它，再决定怎么拆"),
            ("d05-active-unpack.html", "遍历类并主动调用，逼函数体回到内存"),
            ("d06-custom-linker.html", "不走系统 linker 的 so，怎么从内存里重建"),
            ("d07-ebpf-dex.html", "把观测点放进内核，看 DEX 从哪来、写到哪去"),
        ],
    },
    "07-plan.html": {
        "lead": "编译原理 → 混淆识别 → 平坦化、间接跳转、字符串混淆消除 → VMP handler 还原与 AI 辅助。",
        "items": [
            ("p03-ollvm.html", "OLLVM 各个 pass 的特征与识别"),
            ("p04-deflat.html", "符号执行与微码两条路线去平坦化"),
            ("p05-indirect.html", "间接跳转、调用与字符串解密还原"),
            ("p06-string-obf.html", "Java 字符串、反射与动态加载混淆"),
            ("p07-vmp.html", "handler 表、字节码结构与还原"),
            ("p08-ai-vmp.html", "模型做语义标注，验证器做裁判"),
        ],
    },
    "08-training.html": {
        "lead": "六组带交付物的训练任务：检测绕过、算法提取、隐藏循环、抓包签名、Unity IL2CPP、Flutter。",
        "items": [
            ("t04-proto.html", "从抓包到签名算法复现的完整交付"),
            ("t05-unity.html", "从 metadata 到 Frida hook 改角色属性"),
            ("t06-flutter.html", "libapp.so 里的 Dart 逻辑怎么逆向"),
        ],
    },
    "09-unidbg.html": {
        "lead": "从 Unicorn 与 unidbg 基础，到补环境、加载 so、算法还原、风控 SDK 模拟与真机互验。",
        "items": [
            ("u02-env.html", "JNI、syscall、属性与文件的补环境"),
            ("u03-call.html", "加载 so、调用导出函数与 JNI_OnLoad"),
            ("u04-pure.html", "从 trace 到纯算法移植"),
            ("u05-risk.html", "风控 SDK 与签名参数模拟"),
            ("u06-verify.html", "模拟执行与真机结果互验"),
        ],
    },
}

NEW_PARTS = [
    {
        "file": "13-apk.html", "badge": "APK", "color": COLOR,
        "title": "第十三部 · APK 工程与重打包基础",
        "lead": "把 APK 拆开、读懂 Manifest 与资源表、改对 smali、重签并重新打包——所有 Android 逆向都绕不开的基础工程课。",
        "items": [
            ("ab01-structure.html", "APK / AAB / APKS 的结构与解包"),
            ("ab02-manifest-arsc.html", "二进制 Manifest 与 resources.arsc 深入"),
            ("ab03-smali.html", "smali 与 Dalvik 指令补丁模式"),
            ("ab04-sign.html", "APK 签名方案 v1–v4 与重签名"),
            ("ab05-integrity.html", "签名校验与完整性校验"),
            ("ab06-repack.html", "重打包、插桩与二次开发"),
        ],
    },
    {
        "file": "14-net.html", "badge": "NET", "color": COLOR,
        "title": "第十四部 · 抓包、协议与风控对抗",
        "lead": "从代理证书到网卡抓包，从 HTTP/2、protobuf 到请求重放与设备指纹：把流量变成结构化的协议知识。",
        "items": [
            ("np01-capture.html", "抓包环境与证书体系"),
            ("np02-pinning.html", "SSL Pinning 与双向认证"),
            ("np03-kernel-capture.html", "网卡层与内核层抓包"),
            ("np04-protocol.html", "HTTP/2、protobuf 与自定义 TCP 协议"),
            ("np05-replay.html", "请求重放与伪造"),
            ("np06-captcha-fp.html", "验证码、滑块与设备指纹"),
        ],
    },
    {
        "file": "15-game.html", "badge": "GAME", "color": COLOR,
        "title": "第十五部 · 游戏与跨平台逆向",
        "lead": "Unity IL2CPP、Lua 脚本、Flutter、React Native 与 WebView：当业务离开 Java 与常规 native 之后，该从哪里下手。",
        "items": [
            ("gc01-il2cpp.html", "Unity 与 IL2CPP 的结构"),
            ("gc02-dump.html", "Il2CppDumper 与 Frida 动态 dump"),
            ("gc03-lua.html", "Lua 引擎与脚本 dump / hook"),
            ("gc04-unity-protect.html", "Unity 加固、热更 DLL 与反作弊"),
            ("gc05-crossplat.html", "Flutter、React Native 与 WebView 跨平台逆向"),
        ],
    },
    {
        "file": "16-evade.html", "badge": "EV", "color": COLOR,
        "title": "第十六部 · 检测对抗与隐藏工程",
        "lead": "从检测面地图到 ART 内存结构、内核侧信道与 Frida 魔改：理解壳在查什么，再选择成本最低的隐藏方案。",
        "items": [
            ("ev01-surface.html", "检测面全景与对抗方法论"),
            ("ev02-signature.html", "签名与完整性校验对抗"),
            ("ev03-env.html", "模拟器、多开、云手机与虚拟定位"),
            ("ev04-frida-hide.html", "Frida 魔改、Gadget 与无 Root 持久化"),
            ("ev05-art-detect.html", "ART 内存特征与 LSPosed / 分身检测"),
            ("ev06-kernel.html", "内核态检测、侧信道与保活机制"),
        ],
    },
    {
        "file": "17-ai.html", "badge": "AI", "color": COLOR,
        "title": "第十七部 · AI 辅助逆向",
        "lead": "用 MCP 把反汇编器、调试器与模拟器接到模型上，让 LLM 做语义标注与脚本草稿，用实验保证每个结论可验证。",
        "items": [
            ("ai01-mcp.html", "AI 辅助逆向工作流与 MCP 工具链"),
            ("ai02-llm-static.html", "LLM 辅助静态分析与去混淆"),
            ("ai03-ai-vmp.html", "AI 还原 VMP 与签名算法：辅助而非替代"),
            ("ai04-pipeline.html", "自动采集、分析与验证流水线"),
        ],
    },
    {
        "file": "18-sec.html", "badge": "SEC", "color": COLOR,
        "title": "第十八部 · 安全评估、恶意样本与合规",
        "lead": "恶意样本分析、隐私合规、移动取证、MASTG 评估与应用漏洞测试：把逆向能力用在防御、评估与合规场景。",
        "items": [
            ("ms01-malware.html", "Android 恶意样本分析框架"),
            ("ms02-privacy.html", "隐私合规与 SDK 行为分析"),
            ("ms03-forensics.html", "Android 移动取证基础"),
            ("ms04-mastg.html", "OWASP MASTG / MASVS 移动应用安全测试"),
            ("ms05-vuln.html", "Android 应用漏洞、静态污点与 Fuzz"),
        ],
    },
    {
        "file": "19-toolkit.html", "badge": "TK", "color": COLOR,
        "title": "第十九部 · 工具链、系统机制与题库",
        "lead": "工具链地图、Android 运行时补全、保活与多开机制、CTF 题库与加固发展史：把零散知识收束成体系。",
        "items": [
            ("tk01-tools.html", "Android 逆向工具链地图"),
            ("tk02-runtime.html", "Android 运行时机制补全"),
            ("tk03-keepalive.html", "保活、进程优先级与墓碑机制"),
            ("tk04-virtual.html", "多开、容器与虚拟化"),
            ("tk05-ctf.html", "安卓 CTF 与训练题库"),
            ("tk06-history.html", "Android 加固与逆向对抗发展史"),
        ],
    },
]


NEW_DESC = {
    "ab01-structure.html": "目录结构、aapt2 体检、多 dex、资源表与 split APK 快速上手",
    "ab02-manifest-arsc.html": "AXML chunk、资源 ID 与回编译后的 ID 漂移排查",
    "ab03-smali.html": "寄存器规则、常用指令与四种最常见补丁",
    "ab04-sign.html": "v1/v2/v3/v4 覆盖范围、zipalign 与 apksigner 正确顺序",
    "ab05-integrity.html": "Java/native 校验、DEX/SO 自校验的定位与最小绕过",
    "ab06-repack.html": "apktool 工作流、smali 插桩与从 0 构建 APK",
    "np01-capture.html": "代理、证书信任规则与系统 CA 安装",
    "np02-pinning.html": "常见实现位置、Java/native 层定位与最小绕过",
    "np03-kernel-capture.html": "tcpdump、TLS 密钥日志、uprobe 与 eBPF 过滤",
    "np04-protocol.html": "分帧、解头、TLV 解析与协议文档输出",
    "np05-replay.html": "请求结构、签名复现、会话管理与限速重试",
    "np06-captcha-fp.html": "风控参数、设备指纹构成与一致性测试矩阵",
    "gc01-il2cpp.html": "转换链、metadata 版本与运行时对象模型",
    "gc02-dump.html": "静态 dump、RVA 挂钩与 il2cpp API",
    "gc03-lua.html": "定位加载入口、dump 字节码与 hook Lua 函数",
    "gc04-unity-protect.html": "分层拆保护：壳、metadata、热更与运行时检测",
    "gc05-crossplat.html": "识别框架、定位载体文件与分析入口",
    "ev01-surface.html": "痕迹、行为、一致性三类检测与定位流程",
    "ev02-signature.html": "多校验点、延迟触发与完整业务流程回归",
    "ev03-env.html": "环境特征、一致性检查与真机化思路",
    "ev04-frida-hide.html": "默认痕迹、编译改造、注入方式与 trace 定位",
    "ev05-art-detect.html": "ArtMethod 入口、ClassLoader 与结构差分",
    "ev06-kernel.html": "挂载/符号检测、时间侧信道与后台进程管理",
    "ai01-mcp.html": "MCP 工具、权限边界与观察—假设—实验闭环",
    "ai02-llm-static.html": "输入组织、提示模板、批量分析与交叉验证",
    "ai03-ai-vmp.html": "handler 标注、语义表与差分验证",
    "ai04-pipeline.html": "五环节流水线、置信度记录与团队知识库",
    "ms01-malware.html": "隔离登记、静态体检、动态行为与 IOC 报告",
    "ms02-privacy.html": "敏感 API hook、SDK 归属与同意前采集检查",
    "ms03-forensics.html": "证据链、分区、逻辑/物理提取与时间线",
    "ms04-mastg.html": "控制项、测试流程、抗逆向评估与报告",
    "ms05-vuln.html": "导出组件、WebView、污点候选与动态验证",
    "tk01-tools.html": "静态、动态、抓包、脱壳、模拟执行与选型",
    "tk02-runtime.html": "AMS、PMS、ART、ClassLoader 与 Binder",
    "tk03-keepalive.html": "oom_adj、后台限制、Cached app freezer 与分析",
    "tk04-virtual.html": "系统多用户、VirtualApp 原理与分身检测",
    "tk05-ctf.html": "题型、解题流程、自建靶场与刷题路线",
    "tk06-history.html": "从整体加密到 VMP/RASP、服务端与 AI 对抗",
}


def card_html(href, no, title, desc, color=COLOR):
    return ('<a class="card" href="%s"><span class="k" style="background:%s">%s</span>'
            '<h3>%s</h3><p>%s</p></a>' % (href, color, no, title, desc))


def make_new_part(meta):
    tpl = open(os.path.join(ROOT, "part", "09-unidbg.html"), encoding="utf-8").read()
    head = tpl[:tpl.index('<main class="content">')]
    head = re.sub(r'<title>.*?</title>', '<title>%s</title>' % meta["title"], head, count=1, flags=re.S)
    cards = []
    for (file, desc) in meta["items"]:
        r = REG[file]
        desc = NEW_DESC.get(file, desc)
        cards.append(card_html("../ch/" + file, r["no"], r["title"], desc))
    body = ('<main class="content">\n<article><div class="ch-head"><span class="ch-no">%s</span>'
            '<h1>%s</h1><p class="ch-en">共 %d 讲</p></div><p class="lead">%s</p>'
            '<div class="cards">%s</div></article>\n\n</main>\n<script src="../app.js"></script>\n</body>\n</html>\n'
            % (meta["badge"], meta["title"], len(meta["items"]), meta["lead"], "".join(cards)))
    open(os.path.join(ROOT, "part", meta["file"]), "w", encoding="utf-8").write(head + body)
    print("wrote part/" + meta["file"])


for meta in NEW_PARTS:
    make_new_part(meta)

# 2. 扩写旧部页
for pfile, info in EXT.items():
    p = os.path.join(ROOT, "part", pfile)
    s = open(p, encoding="utf-8").read()
    cards = []
    for (file, desc) in info["items"]:
        r = REG[file]
        cards.append(card_html("../ch/" + file, r["no"], r["title"], desc))
    ci = s.index('<div class="cards">')
    ei = s.index('</div></article>', ci)
    s = s[:ei] + "".join(cards) + s[ei:]
    s = re.sub(r'<p class="lead">.*?</p>', '<p class="lead">%s</p>' % info["lead"], s, count=1, flags=re.S)
    old_n = len(info["items"])
    # 统计该部总章节数：原有卡片数 + 新增数
    total_cards = s[ci:].count('<a class="card"')
    s = re.sub(r'共 \d+ 讲', '共 %d 讲' % total_cards, s, count=1)
    open(p, "w", encoding="utf-8").write(s)
    print("updated part/" + pfile, "cards:", total_cards)

# 3. 更新 index.html：统计、副标题、卡片
ip = os.path.join(ROOT, "index.html")
s = open(ip, encoding="utf-8").read()
s = s.replace('<b>95</b><span>讲正文</span>', '<b>151</b><span>讲正文</span>')
s = s.replace('<b>13</b><span>个部分</span>', '<b>20</b><span>个部分</span>')
s = s.replace('<b>107</b><span>幅流程图</span>', '<b>163</b><span>幅流程图</span>')
s = s.replace('107 幅流程图', '163 幅流程图')
s = s.replace('<p class="sub">从 boot.img patch 到 KPM 内核工程的一本条理化教程</p>',
              '<p class="sub">从 APK 工程、抓包协议到内核与运行时的一条百科全书式教程</p>')

# 插入新部卡片到 index 的 .cards 末尾（在“怎么读”之前）
idx_cards = []
for meta in NEW_PARTS:
    href = "part/" + meta["file"]
    idx_cards.append('<a class="card" href="%s"><span class="k" style="background:%s">%s</span>'
                     '<h3>%s</h3><p>%s</p></a>' % (href, meta["color"], meta["badge"], meta["title"], meta["lead"]))
marker = '</a></div>\n<h2>怎么读</h2>'
assert marker in s, "index cards end marker not found"
s = s.replace(marker, '</a>' + "".join(idx_cards) + '</div>\n<h2>怎么读</h2>', 1)
open(ip, "w", encoding="utf-8").write(s)
print("index stats & cards updated")

# 4. 更新导航：把新章节插入已有部、新部插到附录之前
parts = booklib.read_nav_parts()
by_base = {os.path.basename(p["href"]): p for p in parts}

for pfile, info in EXT.items():
    p = by_base[pfile]
    for (file, desc) in info["items"]:
        r = REG[file]
        p["items"].append(("./ch/" + file, r["no"], r["title"]))

appendix = by_base.get("99-appendix.html")
new_nav_parts = []
for meta in NEW_PARTS:
    items = []
    for (file, desc) in meta["items"]:
        r = REG[file]
        items.append(("./ch/" + file, r["no"], r["title"]))
    new_nav_parts.append({"href": "./part/" + meta["file"], "title": meta["title"], "items": items})

final_parts = []
for p in parts:
    if p is appendix:
        final_parts.extend(new_nav_parts)
    final_parts.append(p)
if appendix is None:
    final_parts.extend(new_nav_parts)

mkbook.save_index_nav(final_parts)
booklib.rebuild_nav(final_parts)
mkbook.pager_rebuild()

# 5. 简单自检
n_ch = len([f for f in os.listdir(os.path.join(ROOT, "ch")) if f.endswith(".html")])
print("total chapter pages on disk:", n_ch)
print("total parts:", len(final_parts))
print("total nav items:", sum(len(p["items"]) for p in final_parts))