import csv

mismatches = []

with open('pair_check_updated.csv', 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        if row['Status'] == 'Matched':
            en_pages = row['EN_Pages'].split('; ')
            sp_pages = row['SP_Pages'].split('; ')
            if len(en_pages) == 1 and len(sp_pages) == 1:
                if en_pages[0] != sp_pages[0] and en_pages[0] != 'N/A' and sp_pages[0] != 'N/A':
                    mismatches.append((row['Base'], en_pages[0], sp_pages[0]))

print("Matched pairs with different page counts:")
for base, en_p, sp_p in mismatches:
    print(f"{base}: EN {en_p} pages, SP {sp_p} pages")

print(f"Total mismatches: {len(mismatches)}")