import io, sys
sys.path.insert(0, "tools")
import booklib as B

def ins(path, anchor, key, before=True):
    s = io.open(path, encoding="utf-8").read()
    if 'data-key="%s"' % key in s:
        print("skip", key); return
    blk = B.anim_block(key)
    if before:
        i = s.index(anchor)
        s = s[:i] + blk + "\n" + s[i:]
    else:
        i = s.index(anchor) + len(anchor)
        s = s[:i] + "\n" + blk + s[i:]
    io.open(path, "w", encoding="utf-8").write(s)
    print("ok", path, key)

ins("ch/ar07-read.html", '<h2 id="sec-3">', "a_ar_readasm")
ins("ch/ar08-tools.html", '<h2 id="sec-3">', "a_ar_toolchain")
ins("ch/d02-vmp.html", '<h2 id="sec-3">', "a_d_vmp")
ins("ch/r07-custom.html", '<h2 id="sec-3">', "a_r_customrom")
ins("ch/t02-hook.html", '<h2 id="sec-3">', "a_t_hook4")
ins("ch/a01.html", '<h2 id="sec-2">', "a_a_triage")
