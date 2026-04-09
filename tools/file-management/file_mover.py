import os
import shutil

def move_files_to_subfolder(file_list, subfolder_name="Moved"):
    """
    Moves a list of files into a specified subfolder.

    Args:
        file_list (list): A list of strings, where each string is the name of a file to move.
        subfolder_name (str): The name of the subfolder to move files into. 
                               Defaults to "Moved".
    """
    # Create the subfolder if it doesn't already exist.
    # The exist_ok=True argument prevents an error if the directory already exists.
    try:
        os.makedirs(subfolder_name, exist_ok=True)
        print(f"Directory '{subfolder_name}/' created or already exists.")
    except OSError as e:
        print(f"Error creating directory {subfolder_name}: {e}")
        return

    # Loop through each file in the provided list.
    for filename in file_list:
        source_path = filename
        destination_path = os.path.join(subfolder_name, os.path.basename(filename))

        # Check if the source file actually exists before trying to move it.
        if os.path.exists(source_path):
            try:
                # Move the file to the new directory.
                shutil.move(source_path, destination_path)
                print(f"Successfully moved '{filename}' to '{subfolder_name}/'")
            except Exception as e:
                print(f"Error moving file '{filename}': {e}")
        else:
            # If the file doesn't exist, print a warning message.
            print(f"Warning: File '{filename}' not found and could not be moved.")

def read_file_list(filename="files_to_move.txt"):
    """
    Reads a list of filenames from a text file.

    Args:
        filename (str): The name of the text file to read from.

    Returns:
        list: A list of filenames, or None if the file cannot be read.
    """
    try:
        # Explicitly open the file with UTF-8 encoding to prevent errors.
        with open(filename, 'r', encoding='utf-8') as f:
            # Read each line, strip whitespace/newlines, and ignore empty lines.
            files = [line.strip() for line in f if line.strip()]
            return files
    except FileNotFoundError:
        print(f"Error: The list file '{filename}' was not found.")
        print(f"Please create '{filename}' in the same directory as the script,")
        print("and add one file to move on each line.")
        return None
    except Exception as e:
        print(f"An error occurred while reading {filename}: {e}")
        return None


if __name__ == "__main__":
    # --- IMPORTANT ---
    # This script now reads file names from a separate file: "files_to_move.txt"
    # Please create that file and list one file to move on each line.

    print("Reading list of files from 'files_to_move.txt'...")
    files_to_move = read_file_list()

    # Only proceed if the file list was read successfully and is not empty.
    if files_to_move:
        print(f"Found {len(files_to_move)} file(s) to move.")
        print("Starting the file moving process...")
        move_files_to_subfolder(files_to_move)
        print("Process finished.")
    else:
        print("No files to move. Exiting.")


