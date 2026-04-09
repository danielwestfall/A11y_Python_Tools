import os

def find(d):
    out = []
    for root, _, files in os.walk(d):
        for f in files:
            if f.endswith('_1.pdf') or f.endswith('_2.pdf'):
                out.append(os.path.join(root, f))
    return out

EN = r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN"
SP = r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\SP"

e = find(EN)
s = find(SP)

for p in e:
    print(p)
print('CountEN:', len(e))

for p in s:
    print(p)
print('CountSP:', len(s))
