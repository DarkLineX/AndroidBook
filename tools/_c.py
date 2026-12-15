import io
s=io.open("ch/u01-unicorn.html",encoding="utf-8").read()
art=s[s.index('<article'):s.index('</article>')+len('</article>')]
io.open("tools/_u01_article.html","w",encoding="utf-8").write(art)
print(len(art))
