# -*- coding: utf-8 -*-
"""插入第十部/第十一部：重建导航、修正 pager、更新首页与 README 统计。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B

ROOT = B.ROOT

def read(fn):
    return open(os.path.join(ROOT, fn), encoding="utf-8").read()

def write(fn, s):
    open(os.path.join(ROOT, fn), "w", encoding="utf-8").write(s)

def order_from(script):
    s = read("tools/" + script)
    i = s.index("ORDER = [")
    j = s.index("]\n", i)
    block = s[i:j]
    return re.findall(r'\("([^"]+)",\s*"([^"]+)",\s*"([^"]+)"\)', block)

def chapter_title(fn):
    s = read("ch/" + fn)
    m = re.search(r'<h1>(.*?)</h1>', s, re.S)
    return m.group(1).strip()

def main():
    parts = B.read_nav_parts()
    kr = [(fn, no, chapter_title(fn)) for fn, no, _ in order_from("add_chapter_kr.py")]
    rom = [(fn, no, chapter_title(fn)) for fn, no, _ in order_from("add_chapter_rom.py")]
    new_parts = [
        {"href": "./part/10-kernel-re.html", "title": "第十部 · 内核逆向与漏洞利用",
         "items": [("./ch/" + fn, no, t) for fn, no, t in kr]},
        {"href": "./part/11-rom.html", "title": "第十一部 · ROM 编译与定制",
         "items": [("./ch/" + fn, no, t) for fn, no, t in rom]},
    ]
    # 插到附录之前
    idx = next(i for i, p in enumerate(parts) if "99-appendix" in p["href"])
    parts[idx:idx] = new_parts
    B.rebuild_nav(parts)

    # pager 衔接
    def set_pager(fn, prev=None, nxt=None):
        p = os.path.join(ROOT, "ch", fn)
        s = open(p, encoding="utf-8").read()
        m = re.search(r'<div class="pager">(.*?)</div>', s, re.S)
        if not m:
            print("no pager", fn); return
        cur = m.group(1)
        if prev is not None:
            cur = re.sub(r'<a href="[^"]+"( style="text-align:right")?><span class="dir">上一讲</span>.*?</a>',
                         '<a href="%s"><span class="dir">上一讲</span>%s</a>' % prev, cur, count=1)
        if nxt is not None:
            cur = re.sub(r'<a href="[^"]+"( style="text-align:right")?><span class="dir">下一讲</span>.*?</a>',
                         '<a href="%s" style="text-align:right"><span class="dir">下一讲</span>%s</a>' % nxt, cur, count=1)
        s = s[:m.start(1)] + cur + s[m.end(1):]
        open(p, "w", encoding="utf-8").write(s)
        print("pager", fn, prev[1] if prev else "-", "->", nxt[1] if nxt else "-")

    kr1 = ("kr01-image.html", "KR01 " + chapter_title("kr01-image.html"))
    kr10 = ("kr10-module.html", "KR10 " + chapter_title("kr10-module.html"))
    r1 = ("r01-aosp.html", "R01 " + chapter_title("r01-aosp.html"))
    r10 = ("r10-porting.html", "R10 " + chapter_title("r10-porting.html"))
    a01 = ("a01.html", "A01 附录 A")
    set_pager("u01-unicorn.html", nxt=kr1)
    set_pager("kr01-image.html", prev=("u01-unicorn.html", "U01 Unicorn 与 unidbg：把 so 放进沙盒里跑"))
    set_pager("r10-porting.html", nxt=a01)
    set_pager("a01.html", prev=r10)

    # 首页统计与分部卡片
    s = read("index.html")
    s = s.replace("<b>66</b><span>讲正文", "<b>86</b><span>讲正文")
    s = s.replace("<b>9</b><span>个部分", "<b>11</b><span>个部分")
    s = s.replace("<b>65</b><span>幅原理图", "<b>77</b><span>幅原理图")
    s = s.replace("<b>67</b><span>组动图演示", "<b>87</b><span>组动图演示")
    s = s.replace("<b>67 组逐帧动图</b>", "<b>87 组逐帧动图</b>")
    s = s.replace("另外做了 <b>67 组", "另外做了 <b>87 组")
    s = s.replace("Unicorn 执行循环、unidbg 补环境与排错……",
                  "Unicorn 执行循环、unidbg 补环境与排错、内核镜像拆解、SLUB 与 UAF、"
                  "AVB 签名链、动态分区、SELinux 判定、OTA 回滚、AOSP 构建流水线……")
    print("stats replaced:", "<b>86</b>" in s)
    if "part/10-kernel-re.html" not in s.split("<nav")[0]:
        # 在 cards 区域追加两个分部卡片
        add = ('\n<a class="card" href="./part/10-kernel-re.html"><span class="k" style="background:#7c3aed">KR</span>'
               '<h3>第十部 · 内核逆向与漏洞利用</h3><p>从 boot.img 解包到内核堆与提权：ARM64 内核逆向、符号与 KASLR、SLUB、UAF、msg_msg 与 pipe_buffer、'
               'PAC/BTI/CFI 与 seccomp、QEMU/ftrace/kprobe 调试、内核模块。</p></a>\n'
               '<a class="card" href="./part/11-rom.html"><span class="k" style="background:#2563eb">ROM</span>'
               '<h3>第十一部 · ROM 编译与定制</h3><p>从 AOSP 构建、设备树、内核与 GKI，到 AVB、分区、SELinux 与 OTA：'
               '把一台设备从头编成能开机的定制系统。</p></a>\n')
        m = re.search(r'(<div class="cards">.*?)(</div>)', s, re.S)
        if m:
            s = s[:m.end(1)] + add + s[m.end(1):]
            print("cards added")
        else:
            print("cards container not found")
    # 顶部新增说明
    s = s.replace("（V2）", "（V3）")
    write("index.html", s)

    # README
    r = read("README.md")
    r = r.replace("66 讲正文", "86 讲正文").replace("65 幅图", "77 幅图").replace("67 组动图", "87 组动图")
    write("README.md", r)
    print("done")

if __name__ == "__main__":
    main()
