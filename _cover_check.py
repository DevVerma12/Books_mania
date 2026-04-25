import re
import pathlib
import urllib.request
import ssl

path = pathlib.Path(__file__).parent / 'books_data.py'
text = path.read_text(encoding='utf-8')
entries = []
for part in text.split('"cover_url": "')[1:]:
    url = part.split('"', 1)[0]
    match = re.search(r'ISBN:(\d+)', url)
    if match:
        entries.append((url, match.group(1)))

print('found', len(entries), 'cover entries')

base = 'https://covers.openlibrary.org/b/isbn/{}-L.jpg?default=false'
ssl._create_default_https_context = ssl._create_unverified_context
ok = []
not_ok = []
for idx, (url, isbn) in enumerate(entries[:60], 1):
    test_url = base.format(isbn)
    try:
        req = urllib.request.Request(test_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            ok.append((isbn, test_url, r.getcode(), r.info().get_content_type(), r.info().get('Content-Length')))
    except Exception as e:
        not_ok.append((isbn, test_url, str(e)))

print('OK:', len(ok), 'FAILED:', len(not_ok))
print('OK sample:', ok[:10])
print('FAIL sample:', not_ok[:10])
