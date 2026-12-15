import io,sys
sys.path.insert(0,"tools")
import booklib as B
jobs=[
 ("ch/kr02-symbols.html",'<h2 id="sec-2">KR02.2 算偏移</h2>',"f_kr10_symaddr.png","KR02-1","一个内核地址怎么对上符号：静态偏移、运行时基址、泄露指针三步换算"),
 ("ch/kr03-memory.html",'<h2 id="sec-2">KR03.2 从“能读写”到“有用”</h2>',"f_kr11_kernrw.png","KR03-1","内核读写三条路径：用户态拷入拷出、内核映射、直接改页表"),
 ("ch/kr06-exploit.html",'<h2 id="sec-3">KR06.3 一条完整链的样子</h2>',"f_kr12_heap.png","KR06-1","堆利用的两个常客：msg_msg 读、pipe_buffer 写"),
 ("ch/r03-soong.html",'<h2 id="sec-2">R03.2 一个最小 Android.bp</h2>',"f_r10_soong.png","R03-1","Soong：一个 Android.bp 从声明到产物的五个阶段"),
 ("ch/ar03-alu.html",'<h2 id="sec-2">',"f_ar07_alu.png","AR03-1","ARM64 条件码：CMP 只更新 NZCV，真正的判断靠 B.cond 或 CSEL"),
 ("ch/p02.html",'<h2 id="sec-2">2.2 反混淆的顺序</h2>',"f_p02_obf.png","P02-1","反混淆的顺序：常量折叠、死代码消除、不透明谓词、平坦化、指令替换"),
]
for f,a,img,num,cap in jobs:
    s=io.open(f,encoding="utf-8").read()
    if img in s: print("skip",img); continue
    i=s.index(a)
    s=s[:i]+B.fig(img,num,cap)+"\n"+s[i:]
    io.open(f,"w",encoding="utf-8").write(s)
    print("ok",f,img)
