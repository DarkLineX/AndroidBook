# -*- coding: utf-8 -*-
import os, re, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = {"二": "七", "三": "五", "四": "八", "五": "六", "六": "十",
       "七": "十一", "八": "十九", "九": "十二", "十": "八", "十一": "九", "十二": "二"}
PAT = re.compile(r'第(十二|十一|十|九|八|七|六|五|四|三|二)部')

def fix_body(s):
    s = PAT.sub(lambda m: "第" + MAP[m.group(1)] + "部", s)
    s = s.replace("第十七部", "第十八部")
    return s

for f in glob.glob(os.path.join(ROOT, "ch", "*.html")):
    s = open(f, encoding="utf-8").read()
    m = re.search(r'<nav class="toc">.*?</nav>', s, re.S)
    if m:
        s = s[:m.start()] + m.group(0) + fix_body(s[m.end():])
    else:
        s = fix_body(s)
    open(f, "w", encoding="utf-8").write(s)

# 16.html 的“第一部”改写为基础篇
p = os.path.join(ROOT, "ch", "16.html")
s = open(p, encoding="utf-8").read()
s = s.replace("这一章是第一部所有工具的综合练习", "这一章是基础篇（第 01–16 章）所有工具的综合练习")
s = s.replace("16.4 第一部的收束", "16.4 基础篇的收束")
s = s.replace("到这里，第一部的 16 章走完了一条完整的链路：从 boot.img 到内核启动，从 zygote 到 App 进程，从 linker 到 dex，从 hook 到检测。接下来的第二部会往下挖到内核，第三部会解剖 Frida，第四部会进入 KPM，第五部会拆 LSPosed。",
              "到这里，基础篇的 16 章走完了一条完整的链路：从 boot.img 到内核启动，从 zygote 到 App 进程，从 linker 到 dex，从 hook 到检测。接下来第六部拆 LSPosed，第七部往下挖内核，第八部进入 KPM 与内核漏洞。")
s = s.replace("到这里，第一部的十六章走完了一整圈：", "到这里，基础篇的十六章走完了一整圈：")
s = s.replace("会在第二部挖内核、第三部解剖 Frida、第四部写 KPM、第五部拆 LSPosed 时被原样复用",
              "会在第六部拆 LSPosed、第七部挖内核、第八部写 KPM 与内核漏洞、第十部拆企业壳时被原样复用")
open(p, "w", encoding="utf-8").write(s)

# a02 部分速览表
p = os.path.join(ROOT, "ch", "a02.html")
s = open(p, encoding="utf-8").read()
rows = [
    ("第一部", "入门与 Android 系统基础：工具链、启动链、DEX、Binder、ptrace 与 Zygisk"),
    ("第二部", "ARM64 汇编：寄存器、寻址、分支栈帧、系统调用与读汇编"),
    ("第三部", "APK 工程与 Java 层：解包、smali、重签名、回编译与 Java Hook"),
    ("第四部", "Root、TEE 与 Hook 基础：APatch、硬件证明、注入检测与 root 检测"),
    ("第五部", "Frida 与动态调试：源码启动、注入、IPC、Stalker、linker 与脚本实战"),
    ("第六部", "LSPosed 运行时工程：LSPlant、回调链、ClassLoader 与版本适配"),
    ("第七部", "内核基础：调度、内存、异常、VFS、追踪、BTF、KASLR 与 SELinux"),
    ("第八部", "内核工程与漏洞利用：KPM、Text Shadow、内核堆、UAF、提权与加固"),
    ("第九部", "ROM 编译与定制：AOSP、设备树、Soong、AVB、分区、SELinux 与 OTA"),
    ("第十部", "企业壳与脱壳：DexProtect、Promon、壳图鉴、主动调用脱壳与自定义 linker"),
    ("第十一部", "混淆与 VMP：OLLVM、去平坦化、间接跳转、字符串混淆与 handler 还原"),
    ("第十二部", "模拟执行：Unicorn 与 unidbg、补环境、调用 so、算法还原与真机互验"),
    ("第十三部", "抓包、协议与风控对抗：证书、pinning、网卡抓包、HTTP/2、protobuf 与重放"),
    ("第十四部", "检测对抗与隐藏工程：检测面、环境、Frida 魔改、ART 特征与内核侧信道"),
    ("第十五部", "游戏与跨平台逆向：IL2CPP、Lua、Flutter、React Native 与 WebView"),
    ("第十六部", "AI 辅助逆向：MCP 工作流、LLM 静态分析、AI 还原 VMP 与验证流水线"),
    ("第十七部", "安全评估、恶意样本与合规：样本分析、隐私、取证、MASTG 与漏洞测试"),
    ("第十八部", "系统机制与题库：保活与墓碑、多开与虚拟化、CTF 刷题路线"),
    ("第十九部", "实战训练营：检测绕过、算法提取、隐藏循环、抓包签名、Unity 与 Flutter"),
]
new_body = "\n".join("<tr><td>%s</td><td>%s</td></tr>" % r for r in rows)
s = re.sub(r'(<h2 id="sec-4">B\.4 一句话记住每个部分</h2>\s*<div class="tbl"><table>\s*<thead><tr><th>部分</th><th>一句话</th></tr></thead><tbody>\n).*?(\n</tbody></table></div>)',
           lambda m: m.group(1) + new_body + m.group(2), s, count=1, flags=re.S)
open(p, "w", encoding="utf-8").write(s)

# a04 答案分节标题
p = os.path.join(ROOT, "ch", "a04.html")
s = open(p, encoding="utf-8").read()
s = s.replace("D.1 第一部（01–16）", "D.1 Android 系统与检测基础（01–16）")
s = s.replace("D.2 第二部（K01–K08）", "D.2 第七部 · 内核基础（K01–K08）")
s = s.replace("D.3 第三部（F01–F11）", "D.3 第五部 · Frida（F01–F11）")
s = s.replace("D.4 第四部（M01–M07）", "D.4 第八部 · KPM（M01–M07）")
s = s.replace("D.5 第五部（L01–L10）", "D.5 第六部 · LSPosed（L01–L10）")
open(p, "w", encoding="utf-8").write(s)
print("refs fixed")