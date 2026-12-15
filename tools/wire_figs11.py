import io, sys
sys.path.insert(0, "tools")
import booklib as B

jobs = [
    ("ch/ar07-read.html", '<h2 id="deep-1">', "f_ar13_readasm.png", "AR07-1", "读一个陌生函数：先找边界与调用，再找循环与分支，最后核对细节"),
    ("ch/ar08-tools.html", '<h2 id="deep-1">', "f_ar14_toolchain.png", "AR08-1", "静态看结构、动态看数值：两者互相指路的闭环"),
    ("ch/d02-vmp.html", '<h2 id="sec-2">', "f_d05_vmp.png", "D02-1", "VMP 还原四步：定位解释器、提取字节码、识别 handler、重建语义"),
    ("ch/r07-custom.html", '<h2 id="deep-1">', "f_r12_customrom.png", "R07-1", "定制 ROM 的四类改动：加文件、改默认值、加权限、改行为"),
    ("ch/t02-hook.html", '<h2 id="sec-2">', "f_t05_hook4.png", "T02-1", "Hook 的四层入口：Java、Native 导出、Native 内部、系统调用"),
    ("ch/a01.html", '<h2 id="deep-1">', "f_a06_triage3.png", "A01-1", "排障三层：系统层、应用层、代码层，每层只问一个是非题"),
]

for f, a, img, num, cap in jobs:
    s = io.open(f, encoding="utf-8").read()
    if img in s:
        print("skip", img); continue
    i = s.index(a)
    s = s[:i] + B.fig(img, num, cap) + "\n" + s[i:]
    io.open(f, "w", encoding="utf-8").write(s)
    print("ok", f, img)
