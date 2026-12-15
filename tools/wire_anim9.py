# -*- coding: utf-8 -*-
"""给薄弱章节补动图与讲解段落。"""
import io, sys
sys.path.insert(0, "tools")
import booklib as B

JOBS = [
    # file, anchor(unique), anim key, extra html (inserted after anim)
    ("ch/kr07-privesc.html",
     "</tbody></table></div>\n\n<h2 id=\"sec-2\">KR07.2",
     "a_kr_privesc",
     "<h2 id=\"sec-anim\">KR07.1.1 一次提权的完整时序</h2>\n"
     "<p>把上表压成一条时间线，就是下面五拍。注意每一拍都有对应的<strong>验证动作</strong>："
     "拿到写原语要确认能不能写、定位 cred 要确认偏移对不对、选落点要确认改完系统还活、"
     "写入后要回读、最后要在用户态用 <code>id</code> 验证。</p>\n"
     "<p>新手最容易跳过的就是“回读”和“收尾”两步：写完不读，写偏了也不知道；"
     "改完不恢复，下一次调度可能直接 panic。</p>\n"),
    ("ch/r06-partitions.html",
     "<h2 id=\"sec-3\">R06.3",
     "a_r_super",
     "<p>动态分区的关键在<strong>元数据</strong>：每个子分区的大小与偏移都写在 <code>super.img</code> 头部。"
     "所以改分区大小不是改一个数字，而是重算整张表再重打包。</p>\n"
     "<aside class=\"note\"><span class=\"note-tag\">要点</span><div>"
     "刷 <code>super</code> 之前先确认元数据里的分区尺寸之和不超过 super 总大小，否则设备会直接起不来。</div></aside>\n"),
    ("ch/r08-selinux.html",
     "<h2 id=\"sec-3\">R08.3",
     "a_r_sepolicy",
     "<p>把这条链路记住：<strong>文件有标签、进程有域、访问查规则</strong>。"
     "所以一条 <code>avc: denied</code> 只说明“规则表里没找到这一条”，"
     "它既可能是文件没打标签，也可能是进程跑在错误的域里，还可能是规则写漏了。"
     "看日志里的 <code>scontext</code> 与 <code>tcontext</code>，就能判断该补哪一头。</p>\n"),
    ("ch/kr10-module.html",
     "<h2 id=\"sec-3\">KR10.3",
     "a_kr_ko_load",
     "<p>理解了这五步，就能看懂两类常见失败：<strong>签名不过</strong>（第一步就被拦下）和"
     "<strong>符号找不到</strong>（第二步解析未定义符号时失败）。"
     "前者看 <code>dmesg</code> 里的签名提示，后者看 <code>modinfo</code> 与 "
     "<code>/proc/kallsyms</code> 里有没有它需要的符号。</p>\n"),
    ("ch/kr09-debug.html",
     "<h2 id=\"sec-5\">KR09.5",
     "a_kr_panic",
     "<p>崩溃定位是一条固定路线：<strong>打印现场 → 翻译地址 → 对照反汇编 → 回看源码 → 复现验证</strong>。"
     "没有带符号的 <code>vmlinux</code>，打印出来的地址只是一串数字；"
     "没有可复现的用例，改完也不知道是不是真的修好了。</p>\n"),
    ("ch/r10-porting.html",
     "<h2 id=\"sec-5\">R10.5",
     "a_r_porting",
     "<p>把六个阶段排成一条线，就能看出为什么“整包编完再试”是最慢的做法："
     "每一步都有自己的验收点，设备树认不认板子、vendor 库缺不缺、内核符号对不对、"
     "vbmeta 签没签、SELinux 拦不拦——任何一步没过，后面都白做。</p>\n"),
]

for f, anchor, key, extra in JOBS:
    s = io.open(f, encoding="utf-8").read()
    if ('data-key="%s"' % key) in s:
        print("skip", key)
        continue
    i = s.index(anchor)
    block = B.anim_block(key) + extra
    s = s[:i] + block + s[i:]
    io.open(f, "w", encoding="utf-8").write(s)
    print("inserted", key, "->", f)
