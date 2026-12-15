# -*- coding: utf-8 -*-
import re, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
s = open("index.html", encoding="utf-8").read()
# 每部的区块
blocks = re.split(r'(<h2[^>]*>)', s)
for m in re.finditer(r'<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|</section>|</main>|$)', s, re.S):
    head = re.sub(r'<[^>]+>', '', m.group(1)).strip()
    body = m.group(2)
    links = re.findall(r'href="(ch/[^"]+)"', body)
    print("##", head)
    for l in links:
        print("   ", l)
