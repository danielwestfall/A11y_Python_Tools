import os
import hashlib
import shutil
from collections import defaultdict

def calculate_hash(filepath, block_size=65536):
    """
    Calculates the MD5 hash of a file by reading it in chunks
    to handle large files efficiently.
    """
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            # Read the file in chunks and update the hash
            buf = f.read(block_size)
            while len(buf) > 0:
                hasher.update(buf)
                buf = f.read(block_size)
        return hasher.hexdigest()
    except (IOError, PermissionError) as e:
        # Handle cases where the file can't be read
        print(f"Could not read {filepath}: {e}")
        return None

def find_duplicate_files(folder_path):
    """
    Finds all duplicate files within a given folder and its subfolders.
    Returns a dictionary of hashes mapped to lists of duplicate file paths.
    """
    if not os.path.isdir(folder_path):
        print(f"Error: Provided path '{folder_path}' is not a valid directory.")
        return {}

    # Use a defaultdict to easily append file paths to a list for each hash
    hashes = defaultdict(list)
    
    print(f"\nScanning files in '{folder_path}'...")

    # Walk through the directory tree
    for dirpath, _, filenames in os.walk(folder_path):
        for filename in filenames:
            # Get the full path of the file
            full_path = os.path.join(dirpath, filename)
            
            # Calculate the file's hash
            file_hash = calculate_hash(full_path)
            
            # If hash calculation was successful, add it to our dictionary
            if file_hash:
                hashes[file_hash].append(full_path)
    
    # Filter out the hashes that only have one file (i.e., are not duplicates)
    duplicates = {hash_val: paths for hash_val, paths in hashes.items() if len(paths) > 1}
    
    return duplicates

def move_duplicates(duplicate_files, search_path):
    """
    Moves all but one file from each duplicate group to a new '_duplicates_' folder.
    """
    duplicates_folder = os.path.join(search_path, '_duplicates_')
    
    # Create the folder if it doesn't exist
    os.makedirs(duplicates_folder, exist_ok=True)
    print(f"\nMoving duplicates to '{duplicates_folder}'...")
    
    moved_count = 0
    # Iterate through the dictionary of duplicates
    for file_paths in duplicate_files.values():
        # The first file in the list is designated as the original to keep
        original_to_keep = file_paths[0]
        print(f"\nKeeping original: {original_to_keep}")

        # Iterate through the rest of the files in the list to move them
        for duplicate_path in file_paths[1:]:
            try:
                base_filename = os.path.basename(duplicate_path)
                # Prepend the parent directory's name to the filename to make it more unique
                parent_dir_name = os.path.basename(os.path.dirname(duplicate_path))
                new_filename = f"{parent_dir_name}_{base_filename}"
                
                destination_path = os.path.join(duplicates_folder, new_filename)

                # Add a counter if a file with the new name already exists in the duplicates folder
                counter = 1
                while os.path.exists(destination_path):
                    name, ext = os.path.splitext(new_filename)
                    destination_path = os.path.join(duplicates_folder, f"{name}_{counter}{ext}")
                    counter += 1

                # Move the file
                shutil.move(duplicate_path, destination_path)
                print(f"  -> Moved '{duplicate_path}' to '{destination_path}'")
                moved_count += 1
            except (shutil.Error, IOError) as e:
                print(f"  [ERROR] Could not move '{duplicate_path}': {e}")
    
    print(f"\nProcess complete. Successfully moved {moved_count} duplicate files.")


# --- Main Script Execution ---
if __name__ == "__main__":
    # 1. Get the folder path from the user
    search_path = input("Enter the full path of the folder to scan for duplicates: ")

    # 2. Find the duplicates
    duplicate_files = find_duplicate_files(search_path)

    # 3. Print the results
    if not duplicate_files:
        print("\nScan complete. No duplicate files were found.")
    else:
        print("\nScan complete. Found the following duplicate files:")
        print("--------------------------------------------------")
        
        group_num = 1
        for file_paths in duplicate_files.values():
            print(f"Duplicate Group {group_num}:")
            for path in file_paths:
                print(f"  - {path}")
            group_num += 1
        
        print("--------------------------------------------------")
        
        # 4. Ask the user if they want to move the files
        choice = input("\nDo you want to move these duplicates (keeping one original)? (yes/no): ").lower()
        if choice == 'yes':
            move_duplicates(duplicate_files, search_path)
        else:
            print("\nNo files were moved.")

