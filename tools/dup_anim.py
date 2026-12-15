import glob, re, collections
keys = collections.Counter()
for f in sorted(glob.glob('ch/*.html')):
    s = open(f, encoding='utf-8').read()
    for k in re.findall(r'data-key="([^"]+)"', s):
        keys[k] += 1
for k, c in keys.most_common():
    print(k, c)
print('total figures:', sum(keys.values()), 'unique keys:', len(keys))
