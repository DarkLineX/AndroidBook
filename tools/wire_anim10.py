import io,sys
sys.path.insert(0,"tools")
import booklib as B

def ins(path, anchor, key, before=True):
    s=io.open(path,encoding="utf-8").read()
    if 'data-key="%s"'%key in s:
        print("skip",key); return
    blk=B.anim_block(key)
    if before:
        i=s.index(anchor)
        s=s[:i]+blk+"\n"+s[i:]
    else:
        i=s.index(anchor)+len(anchor)
        s=s[:i]+"\n"+blk+s[i:]
    io.open(path,"w",encoding="utf-8").write(s)
    print("ok",path,key)

ins("ch/ar03-alu.html",'<h2 id="sec-2">',"a_ar_nzcv")
ins("ch/ar07-read.html",'<h2 id="sec-2">',"a_ar_recover")
ins("ch/ar08-tools.html",'<h2 id="sec-2">',"a_ar_verify")
ins("ch/r06-partitions.html",'<h2 id="sec-4">',"a_r_ab_slot")
ins("ch/kr04-heap.html",'<h2 id="sec-2">',"a_kr_slub")
ins("ch/r07-custom.html",'<h2 id="sec-2">R07.2 替换一个系统 APK</h2>',"a_r_apk_replace",before=False)
