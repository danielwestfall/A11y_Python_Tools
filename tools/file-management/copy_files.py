import os
import shutil

def read_basenames_from_file(filepath):
    """Reads a list of filenames from a text file, one filename per line."""
    try:
        with open(filepath, 'r') as f:
            # Read each line, strip whitespace, and filter out any blank lines
            basenames = [line.strip() for line in f if line.strip()]
        return basenames
    except FileNotFoundError:
        print(f"❌ Error: The file list at '{filepath}' was not found.")
        return None # Return None to indicate failure
    except Exception as e:
        print(f"❌ An error occurred while reading the file: {e}")
        return None

def find_and_copy_files_by_basename(source_dir, dest_dir, basenames_to_find):
    """
    Finds files matching a base name (regardless of extension) and copies them.
    """
    # 1. Validate that the source directory exists.
    if not os.path.isdir(source_dir):
        print(f"❌ Error: Source directory not found at '{source_dir}'")
        return

    # 2. Create the destination directory if it doesn't exist.
    os.makedirs(dest_dir, exist_ok=True)
    print(f"✅ Destination folder is ready at '{dest_dir}'")

    # Use a set for faster searching of basenames.
    basenames_set = set(basenames_to_find)
    found_basenames = set()
    copied_file_count = 0

    print("\n🔎 Starting search...")

    # 3. Walk through the entire directory tree from the source directory.
    for dirpath, _, filenames in os.walk(source_dir):
        for filename in filenames:
            # 4. Get the base name of the current file by splitting it from its extension.
            # For "report.pdf", this will be "report"
            current_basename = os.path.splitext(filename)[0]

            # 5. If the file's base name is in our search list...
            if current_basename in basenames_set:
                source_path = os.path.join(dirpath, filename)
                destination_path = os.path.join(dest_dir, filename)

                # 6. ...copy it to the destination folder.
                try:
                    print(f"  -> Found '{filename}'. Copying...")
                    shutil.copy2(source_path, destination_path)
                    found_basenames.add(current_basename)
                    copied_file_count += 1
                except Exception as e:
                    print(f"  ❌ Error copying '{filename}': {e}")

    print("\n--- Search Complete ---")

    # 7. Provide a summary of what was and was not found.
    found_count = len(found_basenames)
    total_count = len(basenames_set)
    print(f"Summary: Copied a total of {copied_file_count} file(s).")
    print(f"Found matches for {found_count} out of {total_count} requested names.")

    not_found = basenames_set - found_basenames
    if not_found:
        print("\n⚠️ No files were found for the following names:")
        for name in sorted(list(not_found)):
            print(f"  - {name}")

# This block runs when the script is executed directly
if __name__ == "__main__":
    print("--- Find and Copy Files by Name (Any Extension) ---")

    source_folder = input("Enter the full path of the FOLDER TO SEARCH IN: ")
    destination_folder = input("Enter the full path for the NEW FOLDER to copy files into: ")
    print("\nProvide the path to a .txt file containing the list of file names.")
    print("Each name should be on a new line, WITHOUT the extension.")
    file_list_path = input("Path to .txt file: ")

    # Read the basenames from the provided text file
    basenames_list = read_basenames_from_file(file_list_path)

    # Proceed only if the file was read successfully and contains filenames
    if basenames_list:
        print(f"✅ Successfully read {len(basenames_list)} names from the list.")
        # Call the main function with the user's input
        find_and_copy_files_by_basename(source_folder, destination_folder, basenames_list)
    else:
        print("Operation cancelled because no file names could be read from the file.")