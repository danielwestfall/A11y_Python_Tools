import os
import shutil

en_files = [
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\QRD-SP-The_Mindset_Battle_-_Lyrics_Printable_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\QRD-SP_ComicStripStarters_Worksheet_Printable_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\QRD-SP_Peace_Corner_Resources__Calm_Down_Script_-_K-2_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\QRD-SP_Peace_Corner_Resources__Calm_Down_Script_3-5_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\QReady_SP-Behavior_Resources_-_First_Then_3-5_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\SP-Behavior_Resources_-_First_Then_K-2_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\SP-QReady_Behavior_Resources_-Token_Board_3-5_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\SP-QReady_Behavior_Resources_-Token_Board_K-2_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\SP-QReady_Behavior_Resources_-_Break_Cards_K-2_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\SP-QReady_Behavior_Resources_Choice_Board_3-5_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN\SP-QReady_Behavior_Resources_Choice_Board_K-2_2.pdf",
]

sp_files = [
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\SP\QRD-SP_4LP10-06_WhatareConsequences_Worksheet_Printable_2.pdf",
    r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\SP\QRD-SP_Benefits_of_Self-Discipline_Emotions_Journal_Printable_2.pdf",
]

conf_root = r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\conflicts"
en_dest = os.path.join(conf_root, "EN")
sp_dest = os.path.join(conf_root, "SP")
os.makedirs(en_dest, exist_ok=True)
os.makedirs(sp_dest, exist_ok=True)

moved = []
missing = []
errors = []

for f in en_files:
    try:
        if os.path.exists(f):
            dest = os.path.join(en_dest, os.path.basename(f))
            shutil.move(f, dest)
            print("Moved (EN):", f, "->", dest)
            moved.append(f)
        else:
            print("Missing (EN):", f)
            missing.append(f)
    except Exception as e:
        print("Error moving (EN):", f, e)
        errors.append((f, str(e)))

for f in sp_files:
    try:
        if os.path.exists(f):
            dest = os.path.join(sp_dest, os.path.basename(f))
            shutil.move(f, dest)
            print("Moved (SP):", f, "->", dest)
            moved.append(f)
        else:
            print("Missing (SP):", f)
            missing.append(f)
    except Exception as e:
        print("Error moving (SP):", f, e)
        errors.append((f, str(e)))

print('\nSummary:')
print('Moved total:', len(moved))
print('Missing total:', len(missing))
print('Errors total:', len(errors))

# Run verification (list_conflicts.py) if it exists
verify = r"C:\Users\DanielW1814\Desktop\Python Scripts\list_conflicts.py"
if os.path.exists(verify):
    print('\nRunning verification script: list_conflicts.py')
    os.system(f'python "{verify}"')
else:
    print('\nVerification script not found:', verify)
