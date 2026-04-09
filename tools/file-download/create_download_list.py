import pandas as pd
import os
import re

def clean_filename(name):
    """
    Removes characters that are not allowed in file names and
    replaces spaces with underscores.
    """
    name = str(name)
    name = re.sub(r'\s+', '_', name)
    name = re.sub(r'[^a-zA-Z0-9_-]', '', name)
    return name

def process_guid(guid_val):
    """
    Cleans the GUID value by ensuring it doesn't contain extra '.pdf' extensions.
    """
    if isinstance(guid_val, str):
        return guid_val.replace('.pdf', '')
    return ''

# --- Configuration ---
# The name of your single Excel file
excel_filename = 'FileNames.xlsx' 
# The names of the sheets you want to process
sheet_names_to_process = ['Pre-K1', 'K1']

BASE_URL = "https://users.quavered.com/media/images/"
processed_data = []

# --- Main Processing Loop ---
if not os.path.exists(excel_filename):
    print(f"Error: Excel file not found at '{excel_filename}'. Exiting.")
else:
    for sheet_name in sheet_names_to_process:
        print(f"Processing sheet: {sheet_name}")
        try:
            # Read the specific sheet from the Excel file
            df = pd.read_excel(excel_filename, sheet_name=sheet_name)
        except Exception as e:
            print(f"Warning: Could not read sheet '{sheet_name}'. Skipping. Error: {e}")
            continue

        # Normalize column names
        df.columns = [col.strip().lower().replace(' ', '_') for col in df.columns]

        # Filter rows where 'sp_guid' is not empty
        df_filtered = df.dropna(subset=['sp_guid'])

        for index, row in df_filtered.iterrows():
            lesson_location = row.get('lesson_location') or row.get('lesson_location')
            worksheet_type = row.get('type_of_worksheet')
            eng_guid = row.get('eng_guid')
            sp_guid = row.get('sp_guid')

            clean_loc = clean_filename(lesson_location)
            clean_type = clean_filename(worksheet_type)
            
            base_name = f"{sheet_name}_{clean_loc}_{clean_type}"
            en_a11y_name = f"{base_name}_ENa11y.pdf"
            sp_a11y_name = f"{base_name}_SPa11y.pdf"

            clean_eng_guid = process_guid(eng_guid)
            clean_sp_guid = process_guid(sp_guid)

            if not clean_eng_guid or not clean_sp_guid:
                continue

            eng_guid_url = f"{BASE_URL}{clean_eng_guid}.pdf"
            sp_guid_url = f"{BASE_URL}{clean_sp_guid}.pdf"

            processed_data.append({
                'ENa11y name': en_a11y_name,
                'ENG guid string': eng_guid_url,
                'SPa11y name': sp_a11y_name,
                'SP guid string': sp_guid_url
            })

# --- Create and Save the Final Spreadsheet ---
if processed_data:
    output_df = pd.DataFrame(processed_data)
    output_filename = 'download_list.csv'
    output_df.to_csv(output_filename, index=False)
    print(f"\nSuccessfully created '{output_filename}' with {len(output_df)} entries.")
else:
    print("\nNo data to process. The output file was not created.")