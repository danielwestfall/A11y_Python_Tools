import requests
import os
import re
import pandas as pd
from pathlib import Path

# --- Configuration ---
# The name of your spreadsheet file (Excel or CSV)
input_filename = 'download_list.xlsx'  # Change to .csv if using CSV

# The folder where you want to save the downloaded files.
# This folder will be created if it doesn't exist.
output_directory = 'downloads'

# Column indices (0-based):
# Column 0: URL base (e.g., www.website.com/)
# Column 1: Actual filename to download (e.g., 181dd460-8cf0-4cb7-8751-548eb6f7bc1b.pdf)
# Column 2: Desired filename for saving (e.g., mypdf.pdf)
# Column 3: Actual saved filename (will be updated)
# Column 4: Download status (will be updated)

# --- Script ---

def sanitize_filename(filename):
    """
    Remove or replace characters that are invalid in Windows filenames.
    Invalid characters: < > : " / \ | ? *
    Also removes control characters and trims spaces/dots from the end.
    """
    # Replace invalid characters with underscore
    invalid_chars = r'[<>:"/\\|?*]'
    sanitized = re.sub(invalid_chars, '_', filename)
    
    # Remove control characters (ASCII 0-31)
    sanitized = ''.join(char for char in sanitized if ord(char) >= 32)
    
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')
    
    # If filename is empty after sanitization, use a default
    if not sanitized:
        sanitized = 'unnamed_file'
    
    # Limit filename length (Windows has 255 char limit for filenames)
    max_length = 200  # Leave room for extension
    if len(sanitized) > max_length:
        name, ext = os.path.splitext(sanitized)
        sanitized = name[:max_length] + ext
    
    return sanitized

# Create the output directory if it doesn't exist
if not os.path.exists(output_directory):
    os.makedirs(output_directory)

print("Starting the download process...")

try:
    # Read the spreadsheet (supports both Excel and CSV)
    if input_filename.endswith('.csv'):
        df = pd.read_csv(input_filename)
    else:
        df = pd.read_excel(input_filename)
    
    # Ensure we have the required columns
    if df.shape[1] < 3:
        print("Error: Spreadsheet must have at least 3 columns (URL base, actual filename, desired filename)")
        exit(1)
    
    # Add columns for saved filename and status if they don't exist
    if df.shape[1] < 4:
        df['Saved Filename'] = ''
    if df.shape[1] < 5:
        df['Download Status'] = ''
    
    # Process each row
    for idx, row in df.iterrows():
        url_base = str(row.iloc[0]).strip()
        actual_filename = str(row.iloc[1]).strip()
        desired_filename = str(row.iloc[2]).strip()
        
        # Skip empty rows
        if pd.isna(row.iloc[0]) or pd.isna(row.iloc[1]) or pd.isna(row.iloc[2]) or not url_base or not actual_filename or not desired_filename:
            print(f"Skipping row {idx + 2}: Empty URL or filename")
            df.at[idx, df.columns[4]] = 'Skipped - Empty data'
            continue
        
        # Sanitize the desired filename
        sanitized_filename = sanitize_filename(desired_filename)
        
        # Construct the full URL using URL base + actual filename
        if url_base.endswith('/'):
            full_url = url_base + actual_filename
        else:
            full_url = url_base + '/' + actual_filename
        
        filepath = os.path.join(output_directory, sanitized_filename)
        
        print(f"Row {idx + 2}: Downloading '{actual_filename}' as '{sanitized_filename}'...")
        
        try:
            # Make the request to the URL
            response = requests.get(full_url, stream=True, timeout=30)
            
            # Raise an error for bad status codes (4xx or 5xx)
            response.raise_for_status()
            
            # Write the content to a file in binary mode
            with open(filepath, 'wb') as out_file:
                for chunk in response.iter_content(chunk_size=8192):
                    out_file.write(chunk)
            
            # Update the spreadsheet with success info
            df.at[idx, df.columns[3]] = sanitized_filename
            df.at[idx, df.columns[4]] = 'Success'
            print(f" -> Success: Saved to '{filepath}'")
        
        except requests.exceptions.RequestException as e:
            # This catches connection errors, timeouts, invalid URLs, etc.
            error_msg = f"Failed: {str(e)[:100]}"  # Limit error message length
            df.at[idx, df.columns[3]] = ''
            df.at[idx, df.columns[4]] = error_msg
            print(f" -> FAILED: {e}")
        
        except IOError as e:
            # This catches file writing errors
            error_msg = f"File write error: {str(e)[:100]}"
            df.at[idx, df.columns[3]] = ''
            df.at[idx, df.columns[4]] = error_msg
            print(f" -> FAILED: Could not save file. {e}")
    
    # Save the updated spreadsheet
    output_filename = input_filename.replace('.xlsx', '_results.xlsx').replace('.csv', '_results.csv')
    if output_filename.endswith('.csv'):
        df.to_csv(output_filename, index=False)
    else:
        df.to_excel(output_filename, index=False)
    
    print(f"\n✅ Updated spreadsheet saved as: {output_filename}")

except FileNotFoundError:
    print(f"Error: The input file '{input_filename}' was not found. Please create it.")
except Exception as e:
    print(f"An unexpected error occurred: {e}")
    import traceback
    traceback.print_exc()


# --- Final Report ---
print("\n--- Download Report ---")
success_count = len(df[df.iloc[:, 4] == 'Success'])
total_count = len(df[df.iloc[:, 4] != ''])
print(f"✅ Successfully downloaded: {success_count}/{total_count} files")
print(f"📂 Files saved to: {os.path.abspath(output_directory)}")
print("-----------------------")