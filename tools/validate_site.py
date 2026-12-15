import glob, re, json, os
ok = True
for f in sorted(glob.glob('ch/*.html')):
    s = open(f, encoding='utf-8').read()
    # validate anim-data json
    for m in re.finditer(r'<script type="application/json" class="anim-data">(.*?)</script>', s, re.S):
        try:
            data = json.loads(m.group(1))
        except Exception as e:
            ok = False
            print('BAD JSON', f, e)
            continue
        if not isinstance(data, list) or not data:
            ok = False
            print('BAD DATA', f, data)
    # validate img src exist
    for m in re.findall(r'<img[^>]+src="([^"]+)"', s):
        p = os.path.normpath(os.path.join('ch', m))
        if not os.path.exists(p):
            ok = False
            print('MISSING IMG', f, m)
    # count anim figures
    figs = re.findall(r'<figure class="anim" data-delay="(\d+)" data-n="(\d+)" data-key="([^"]+)"', s)
    for delay, n, key in figs:
        if int(n) < 2:
            ok = False
            print('BAD N', f, key, n)
        if not os.path.exists(f'assets/anim/{key}/f00.png'):
            ok = False
            print('MISSING FRAME', f, key)
    # check anim-data count == figure count
    if len(figs) != len(re.findall(r'class="anim-data"', s)):
        ok = False
        print('COUNT MISMATCH', f, len(figs), len(re.findall(r'class="anim-data"', s)))
print('ALL OK' if ok else 'ISSUES FOUND')
total_anim = 0
for f in sorted(glob.glob('ch/*.html')):
    s = open(f, encoding='utf-8').read()
    total_anim += len(re.findall(r'<figure class="anim"', s))
print('anim figures in chapters:', total_anim)
