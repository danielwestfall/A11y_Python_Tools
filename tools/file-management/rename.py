import os

def rename_files_sequentially(folder_path, prefix='A', start_index=1):
    """
    Renames all files in a given folder to a sequential name (e.g., A1.txt, A2.jpg).

    Args:
        folder_path (str): The absolute path to the folder containing the files.
        prefix (str): The string prefix for the new file names (default is 'A').
        start_index (int): The number to start the sequence from (default is 1).
    """
    try:
        # Get a list of all items in the folder
        items = os.listdir(folder_path)
    except FileNotFoundError:
        print(f"❌ Error: Folder not found at '{folder_path}'")
        return
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")
        return

    # Filter out directories, keeping only files
    files_to_rename = [
        item for item in items 
        if os.path.isfile(os.path.join(folder_path, item))
    ]
    
    # Sort the files for a predictable renaming order (by original name)
    files_to_rename.sort()

    print(f"Found {len(files_to_rename)} files to rename.")
    
    current_index = start_index
    
    # Iterate through the filtered list of files
    for old_filename in files_to_rename:
        # 1. Separate the file name and its extension
        name_part, extension = os.path.splitext(old_filename)
        
        # 2. Construct the new file name
        new_filename = f"{prefix}{current_index}{extension}"
        
        # 3. Create the full paths for the operation
        old_path = os.path.join(folder_path, old_filename)
        new_path = os.path.join(folder_path, new_filename)

        # 4. Perform the rename operation
        try:
            os.rename(old_path, new_path)
            print(f"✅ Renamed: '{old_filename}' to '{new_filename}'")
            current_index += 1
        except Exception as e:
            print(f"❌ Failed to rename '{old_filename}': {e}")
            
    print("\n--- Summary ---")
    print(f"Renaming complete. {current_index - start_index} files successfully renamed.")


# ------------------ Configuration ------------------

# ⚠️ IMPORTANT: Replace this with the path to your target folder.
# Use an 'r' prefix for raw strings on Windows paths (e.g., r'C:\MyFiles\Photos').
TARGET_FOLDER = r'C:\Users\DanielW1814\Desktop\READY\Middle\New folder' 

# Set the desired prefix (e.g., 'A', 'Image', 'Data')
FILE_PREFIX = 'A'

# Set the starting number for the sequence
STARTING_INDEX = 1

# -------------------- Execution --------------------

rename_files_sequentially(TARGET_FOLDER, FILE_PREFIX, STARTING_INDEX)