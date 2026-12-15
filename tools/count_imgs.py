import glob, re, os
refs = {}
for f in glob.glob('ch/*.html') + glob.glob('part/*.html') + ['index.html']:
    s = open(f, encoding='utf-8').read()
    for m in re.findall(r'<img[^>]+src="([^"]+)"', s):
        if 'anim/' in m:
            continue
        refs.setdefault(m, 0)
        refs[m] += 1
print('static img refs:', len(refs))
for k in sorted(refs):
    print(k, refs[k])
