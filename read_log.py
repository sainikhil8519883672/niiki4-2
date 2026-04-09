import io; print(''.join(io.open('server_error.log', 'r', encoding='utf-16le', errors='replace').readlines()[-50:]))
