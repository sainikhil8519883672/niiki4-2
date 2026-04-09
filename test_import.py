import traceback
try:
    import app
    print('OK')
except Exception as e:
    with open('syntax_err.txt', 'w') as f:
        traceback.print_exc(file=f)
