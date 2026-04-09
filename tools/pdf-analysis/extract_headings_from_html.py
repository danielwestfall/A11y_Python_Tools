import os
import pandas as pd
from bs4 import BeautifulSoup
import re
import csv

def extract_headings_from_html(file_path):
    """
    Extracts heading levels, text, and CSS classes from a single HTML file.
    
    Args:
        file_path (str): The path to the HTML file.
    
    Returns:
        list: A list of dictionaries, where each dictionary represents a heading.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f, 'html.parser')
        
        headings_list = []
        
        # Find all heading tags from h1 to h6
        for heading in soup.find_all(re.compile('^h[1-6]$')):
            # Get the class attribute and join it into a string
            class_list = heading.get('class', [])
            css_class = ' '.join(class_list) if class_list else ''
            
            headings_list.append({
                'Filename': os.path.basename(file_path),
                'Element': heading.name,
                'Heading_Level': heading.name,
                'Text_Content': heading.text.strip(),
                'CSS_Class': css_class
            })
            
        return headings_list

    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return []

def process_folder(folder_path):
    """
    Processes all HTML files in a folder and its subfolders.
    
    Args:
        folder_path (str): The path to the folder containing the HTML files.
    
    Returns:
        pd.DataFrame: A pandas DataFrame containing all extracted data.
    """
    all_extracted_data = []
    if not os.path.isdir(folder_path):
        print(f"Error: Folder not found at '{folder_path}'")
        return pd.DataFrame()

    for dirpath, _, filenames in os.walk(folder_path): # Corrected this line
        for filename in filenames:
            if filename.endswith(".html"):
                file_path = os.path.join(dirpath, filename)
                print(f"Processing: {file_path}")
                all_extracted_data.extend(extract_headings_from_html(file_path))

    return pd.DataFrame(all_extracted_data)

# --- How to use the script ---

# 1. Replace the placeholder with the path to your folder containing the HTML files.
#    Use a raw string (r'...') for Windows paths to avoid errors.
html_folder_path = r'C:\Users\DanielW1814\Desktop\Creative Extraction'

# 2. Run the script to create a pandas DataFrame.
df = process_folder(html_folder_path)

# 3. Save the DataFrame to a CSV file.
if not df.empty:
    output_csv = 'headings_report.csv'
    df.to_csv(output_csv, index=False, quoting=csv.QUOTE_ALL)
    print(f"\nSuccessfully created spreadsheet: {output_csv}")
    print(f"File saved to: {os.path.abspath(output_csv)}")
else:
    print("\nNo headings were extracted or no HTML files were found.")