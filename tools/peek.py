s = open('ch/06-open.html', encoding='utf-8').read()
i = s.find('data-key="a_plt"')
print(s[i - 700:i + 1400])
