import os
import zipfile


def create_zip():
    zip_filename = 'total_code.zip'
    exclude_dirs = {'.git', '.venv', '.vscode', '__pycache__'}
    exclude_extensions = {'.db', '.zip'}
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk('.'):
            # Exclude directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in exclude_extensions:
                    continue
                
                # Exclude the script itself
                if file == 'zip_code.py':
                    continue
                
                filepath = os.path.join(root, file)
                arcname = os.path.relpath(filepath, '.')
                print(f"Adding {arcname}...")
                zipf.write(filepath, arcname)

if __name__ == "__main__":
    create_zip()
    print("Done! Code zipped successfully to total_code.zip")
