import glob, re
have = set()
for f in glob.glob('ch/*.html'):
    s = open(f, encoding='utf-8').read()
    if '<figure class="anim"' in s:
        have.add(f.replace('\\', '/'))
allf = sorted(f.replace('\\', '/') for f in glob.glob('ch/*.html'))
missing = [f for f in allf if f not in have]
print(len(missing), 'chapters without anim:')
for f in missing:
    s = open(f, encoding='utf-8').read()
    m = re.search(r'<h1>(.*?)</h1>', s)
    print(' ', f, '|', re.sub(r'<[^>]+>', '', m.group(1)) if m else '')
