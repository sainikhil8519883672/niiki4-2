import io
import sys

def read_log(filename):
    print(f"--- {filename} ---")
    try:
        lines = io.open(filename, 'r', encoding='utf-16le', errors='replace').readlines()[-50:]
        print(''.join(lines))
    except Exception as e:
        print(f"Could not read {filename}: {e}")

read_log('server_error.log')
read_log('server_error2.log')
read_log('server_error3.log')
