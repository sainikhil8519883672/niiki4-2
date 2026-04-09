import urllib.request

urls = [
    ('/', 'Index'),
    ('/test', 'Test'),
    ('/register', 'Register'),
    ('/verify', 'Verify'),
    ('/admin', 'Admin'),
    ('/admin/employees', 'Admin Employees'),
    ('/admin/logs', 'Admin Logs'),
    ('/admin/attendance', 'Admin Attendance'),
    ('/api/status', 'API Status')
]

for url, name in urls:
    try:
        response = urllib.request.urlopen(f'http://127.0.0.1:5000{url}')
        print(f'{name}: {response.status}')
    except Exception as e:
        print(f'{name}: ERROR - {e}')

