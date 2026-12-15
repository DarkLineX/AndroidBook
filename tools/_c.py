import io
for f in ("index.html","README.md"):
    s=io.open(f,encoding="utf-8").read()
    s=s.replace("<b>101</b><span>幅原理图</span>","<b>104</b><span>幅原理图</span>")
    s=s.replace("<b>97</b><span>幅流程图</span>","<b>100</b><span>幅流程图</span>")
    s=s.replace("<b>119</b><span>组动图演示</span>","<b>123</b><span>组动图演示</span>")
    s=s.replace("97 幅流程图","100 幅流程图")
    s=s.replace("101 幅原理图","104 幅原理图")
    s=s.replace("119 组可播放动图演示","123 组可播放动图演示")
    io.open(f,"w",encoding="utf-8").write(s)
print("stats updated")
