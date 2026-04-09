import os
import re

sp_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\SP"

non_matching = []
for file in os.listdir(sp_dir):
    if not re.match(r'.*_SPa11y\.pdf$', file) and not re.match(r'.*_SP\.pdf$', file):
        non_matching.append(file)

print(f"Non-matching SP files: {len(non_matching)}")
for f in non_matching:
    print(f)