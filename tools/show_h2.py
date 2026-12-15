import re
for f in ['ch/03-tee.html', 'ch/k04-file.html', 'ch/k05-printk.html', 'ch/l02-artmethod.html', 'ch/m04-cpu.html', 'ch/m07-oem.html', 'ch/f02-gumjs.html', 'ch/l03-hookitem.html']:
    s = open(f, encoding='utf-8').read()
    print('==', f)
    for h in re.findall(r'<h2[^>]*>(.*?)</h2>', s):
        print('  -', re.sub(r'<[^>]+>', '', h))
