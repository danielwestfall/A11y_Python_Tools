import csv
import os

sp_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\SP"

# Collect all SP files in CSV
sp_in_csv = set()
with open('pair_check_updated.csv', 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        sp_files = row['SP_Files'].split('; ') if row['SP_Files'] else []
        for f in sp_files:
            sp_in_csv.add(f)

# Collect all actual SP files
actual_sp = set(os.listdir(sp_dir))

# Find extra in actual
extra_sp = actual_sp - sp_in_csv
print(f"Extra SP files not in CSV: {len(extra_sp)}")
for f in sorted(extra_sp):
    print(f)

# Find missing in CSV
missing_in_csv = sp_in_csv - actual_sp
print(f"\nSP files in CSV but not in folder: {len(missing_in_csv)}")
for f in sorted(missing_in_csv):
    print(f)