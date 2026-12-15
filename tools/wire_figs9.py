# -*- coding: utf-8 -*-
"""把第九批原理图插入对应章节。"""
import io, sys
sys.path.insert(0, "tools")
import booklib as B

JOBS = [
    ("ch/kr07-privesc.html", "<h2 id=\"sec-anim\">", "f_kr07_cred.png", "KR07-2",
     "从 current 到 cred 再到 uid=0：提权最短路径的四个环节"),
    ("ch/kr09-debug.html", "<h2 id=\"sec-2\">KR09.2", "f_kr08_debug.png", "KR09-1",
     "内核调试三件套：QEMU 造环境、ftrace 看调用、kprobe 打点"),
    ("ch/kr10-module.html", "<h2 id=\"sec-2\">KR10.2", "f_kr09_module.png", "KR10-1",
     "insmod 之后的五个步骤，以及四类常见失败分别卡在哪"),
    ("ch/r06-partitions.html", "<h2 id=\"sec-3\">R06.3", "f_r07_super.png", "R06-2",
     "静态分区与 super 动态分区的布局对比，以及元数据的位置"),
    ("ch/r08-selinux.html", "<h2 id=\"sec-2\">R08.2", "f_r08_sepolicy.png", "R08-1",
     "SELinux 的一次访问判定：三个输入汇到 allow 规则表，再分出匹配与拒绝"),
    ("ch/r09-ota.html", "<h2 id=\"sec-2\">", "f_r09_ota.png", "R09-1",
     "A/B 无缝更新的五个阶段：当前槽在跑，另一槽在后台写入"),
]

for f, anchor, img, num, cap in JOBS:
    s = io.open(f, encoding="utf-8").read()
    if img in s:
        print("skip", img)
        continue
    i = s.index(anchor)
    block = B.fig(img, num, cap) + "\n"
    s = s[:i] + block + s[i:]
    io.open(f, "w", encoding="utf-8").write(s)
    print("inserted", img, "->", f)
