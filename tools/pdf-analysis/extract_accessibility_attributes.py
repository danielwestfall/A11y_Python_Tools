import os
import pandas as pd
from bs4 import BeautifulSoup
import re
import csv

def extract_attributes_from_html(file_path):
    """
    Extracts alt text, aria-labels, and CSS classes from a single HTML file.
    
    Args:
        file_path (str): The path to the HTML file.
    
    Returns:
        list: A list of dictionaries, where each dictionary
              represents an extracted attribute.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f, 'html.parser')
        
        attributes_list = []
        
        # 1. Extract alt attributes from <img> tags
        for img in soup.find_all('img'):
            if 'alt' in img.attrs:
                # Get the class attribute and join it into a string
                class_list = img.get('class', [])
                css_class = ' '.join(class_list) if class_list else ''
                
                attributes_list.append({
                    'Filename': os.path.basename(file_path),
                    'Element': 'img',
                    'Attribute': 'alt',
                    'Value': img['alt'],
                    'CSS_Class': css_class
                })

        # 2. Extract aria-label attributes from any tag
        for element in soup.find_all(attrs={'aria-label': True}):
            # Get the class attribute and join it into a string
            class_list = element.get('class', [])
            css_class = ' '.join(class_list) if class_list else ''
            
            attributes_list.append({
                'Filename': os.path.basename(file_path),
                'Element': element.name,
                'Attribute': 'aria-label',
                'Value': element['aria-label'],
                'CSS_Class': css_class
            })
            
        return attributes_list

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

    for dirpath, _, filenames in os.walk(folder_path):
        for filename in filenames:
            if filename.endswith(".html"):
                file_path = os.path.join(dirpath, filename)
                print(f"Processing: {file_path}")
                all_extracted_data.extend(extract_attributes_from_html(file_path))

    return pd.DataFrame(all_extracted_data)

# --- How to use the script ---

# 1. Install the required libraries (if you haven't already):
#    pip install beautifulsoup4 pandas
#
# 2. Replace the placeholder with the path to your folder of HTML reports.
#    Use a raw string (r'...') for Windows paths to avoid errors.
html_folder_path = r'C:\Users\DanielW1814\Desktop\Creative Extraction'

# 3. Run the script to create a pandas DataFrame.
df = process_folder(html_folder_path)

# 4. Save the DataFrame to a CSV file.
if not df.empty:
    output_csv = 'accessibility_attributes.csv'
    # The quoting=csv.QUOTE_ALL parameter ensures that any quotes
    # within the HTML context are handled correctly.
    df.to_csv(output_csv, index=False, quoting=csv.QUOTE_ALL)
    print(f"\nSuccessfully created spreadsheet: {output_csv}")
    print(f"File saved to: {os.path.abspath(output_csv)}")
else:
    print("\nNo data was extracted or no HTML files were found.")