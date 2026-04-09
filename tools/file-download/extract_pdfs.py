import pandas as pd
import re

# --- Configuration ---
# Replace 'your_input_file.csv' with the actual name of your Asana CSV file.
input_filename = 'QRD-A11y_Existing_Printables_Workflow.csv'
# This is the name of the file the script will create.
output_filename = 'unique_pdf_files_with_details.csv'
# The web address you want to add before the PDF file name.
web_address_prefix = 'https://users.quavered.com/media/images/'
# This is a regular expression to find the PDF file names.
pdf_regex = r'[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}\.pdf'


# --- Functions ---
def sanitize_filename(text):
    text = re.sub(r'[^a-zA-Z0-9_ -]', '', str(text))
    text = text.replace(' ', '_')
    return text + '.pdf'

# --- Script ---
try:
    df = pd.read_csv(input_filename)
    
    # --- STEP 1: DEBUGGING ---
    # This will print the exact column names pandas has found.
    # Look for the one that should be 'M'.
    print("Columns found in the CSV file:")
    print(df.columns.tolist())
    # --- END DEBUGGING STEP ---

except FileNotFoundError:
    print(f"Error: The file '{input_filename}' was not found.")
    df = pd.DataFrame() # Create an empty dataframe to prevent further errors

# --- STEP 2: UPDATE THIS VARIABLE ---
# Copy the correct column name from the list printed above and paste it here.
# Make sure it's inside the quotes. For example, it might be ' M ' or 'Task Name'.
target_column_name = 'Name' 

# --- SCRIPT CONTINUES ---
if not df.empty:
    unique_files_data = {}
    
    if target_column_name not in df.columns:
        print(f"\nError: Column '{target_column_name}' not found.")
        print("Please check the list of columns printed above and update the 'target_column_name' variable in the script with the exact name.")
    else:
        for index, row in df.iterrows():
            col_m_value = row[target_column_name]
            for cell in row:
                found_files = re.findall(pdf_regex, str(cell))
                for pdf_file in found_files:
                    if pdf_file not in unique_files_data:
                        unique_files_data[pdf_file] = col_m_value

        output_data = []
        for pdf_file, col_m_text in unique_files_data.items():
            full_url = web_address_prefix + pdf_file
            new_filename = sanitize_filename(col_m_text)
            output_data.append([full_url, new_filename])

        output_df = pd.DataFrame(output_data, columns=['File Web Address', 'New Filename'])
        output_df.to_csv(output_filename, index=False)
        print(f"\nSuccessfully processed and saved the data to '{output_filename}'")