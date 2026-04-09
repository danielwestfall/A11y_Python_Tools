import os
import glob
import pandas as pd
from bs4 import BeautifulSoup

def parse_summary_stats(summary_ul):
    """Extracts the key-value pairs from the summary bullet points."""
    stats = {}
    if not summary_ul:
        return stats
    
    for li in summary_ul.find_all('li'):
        # Split text like "Needs manual check: 2" into key and value
        parts = li.text.strip().split(':')
        if len(parts) == 2:
            key = parts[0].strip()
            value = parts[1].strip()
            stats[key] = value
    return stats

def parse_rules(soup):
    """Extracts the status for each accessibility rule from the main table."""
    rules_data = {}
    # Find all table rows but skip the header rows (th) and category titles (td.cattitle)
    rule_rows = soup.select('table tr:has(td):not(:has(td.cattitle))')
    
    for row in rule_rows:
        cells = row.find_all('td')
        if len(cells) >= 2:
            # The rule name is in the first cell, status in the second
            rule_name = cells[0].text.strip()
            rule_status = cells[1].text.strip()
            rules_data[rule_name] = rule_status
    return rules_data

def process_html_file(file_path):
    """Processes a single HTML file and returns its data as a dictionary."""
    print(f"Processing: {os.path.basename(file_path)}...")
    with open(file_path, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')

    # 1. Extract Filename
    filename_dd = soup.find('dt', string='Filename: ')
    pdf_filename = filename_dd.find_next_sibling('dd').text.strip() if filename_dd else 'Not Found'

    # 2. Extract Summary Text
    summary_h2 = soup.find('h2', string='Summary')
    summary_p = summary_h2.find_next_sibling('p') if summary_h2 else None
    summary_message = summary_p.text.strip() if summary_p else 'Not Found'

    # 3. Extract Summary Bullet Points
    summary_ul = summary_h2.find_next_sibling('ul') if summary_h2 else None
    summary_stats = parse_summary_stats(summary_ul)

    # 4. Extract Rule Statuses
    rules_data = parse_rules(soup)

    # 5. Combine all data into a single dictionary
    combined_data = {
        'Source PDF': pdf_filename,
        'Summary Message': summary_message,
        **summary_stats, # Unpacks the dictionary of stats
        **rules_data     # Unpacks the dictionary of rules
    }
    
    return combined_data

def main():
    """Main function to find HTML files, process them, and save to CSV."""
    # Find all .html files in the current directory
    html_files = glob.glob('*.html')
    
    if not html_files:
        print("No HTML files found in this directory.")
        return

    all_reports_data = []
    for file_path in html_files:
        # Avoid parsing the output report if the script is run multiple times
        if file_path.endswith('.accreport.html'):
             data = process_html_file(file_path)
             if data:
                all_reports_data.append(data)

    if not all_reports_data:
        print("Could not extract data from any of the files found.")
        return

    # Create a pandas DataFrame
    df = pd.DataFrame(all_reports_data)
    
    # Define the desired column order for better readability
    # Start with the main info, then summary stats, then alphabetical rules
    core_columns = ['Source PDF', 'Summary Message', 'Needs manual check', 'Passed', 'Failed', 'Skipped']
    # Get all other columns (the rules) and sort them
    rule_columns = sorted([col for col in df.columns if col not in core_columns])
    
    # Combine and reorder the dataframe columns
    final_columns = core_columns + rule_columns
    # Ensure all expected columns exist in the dataframe to avoid errors
    df = df.reindex(columns=final_columns)

    # Save the DataFrame to a CSV file
    output_filename = 'accessibility_report_summary.csv'
    df.to_csv(output_filename, index=False, encoding='utf-8')
    
    print(f"\n✅ Success! Data from {len(all_reports_data)} reports has been saved to '{output_filename}'.")


if __name__ == '__main__':
    main()