import io

out = open('out.txt', 'w')
for f in ['server_error.log', 'server_error2.log', 'server_error3.log']:
    try:
        content = io.open(f, 'r', encoding='utf-16le', errors='replace').read()
        out.write(f"--- {f} ---\n")
        out.write(content[-3000:])
        out.write("\n\n")
    except Exception as e:
        pass
out.close()
