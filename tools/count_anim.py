import glob, re
for f in sorted(glob.glob('ch/*.html')):
    s = open(f, encoding='utf-8').read()
    n = len(re.findall(r'<figure class="anim"', s))
    if n:
        print(f, n, len(s))
