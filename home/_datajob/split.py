#!/usr/bin/env python3
"""Split the built index.html into a small shell + a content-hashed JS file.

usage: split.py [--join] [path/to/index.html]
  default : index.html holds the inline bundle -> writes app.<hash>.js and a shell
  --join  : index.html is a shell -> re-inlines app.*.js back into index.html
The hashed name changes whenever the bundle changes, so a phone can cache it forever.
"""
import hashlib, os, re, sys

def split(path):
    h = open(path, encoding='utf-8').read()
    if '<script src="app.' in h:
        print('already split'); return
    o = h.find('<script>')
    c = h.find('</script>', o)
    body = h[o + len('<script>'):c]
    if len(body) < 100000:
        sys.exit('no big inline bundle found (%d bytes)' % len(body))
    dig = hashlib.sha1(body.encode('utf-8')).hexdigest()[:10]
    name = 'app.%s.js' % dig
    open(os.path.join(os.path.dirname(os.path.abspath(path)), name), 'w', encoding='utf-8').write(body)
    h = h[:o] + '<script src="%s"></script>' % name + h[c + len('</script>'):]
    open(path, 'w', encoding='utf-8').write(h)
    print('wrote', name, len(body.encode('utf-8')), 'bytes; shell', len(h.encode('utf-8')), 'bytes')

def join(path):
    h = open(path, encoding='utf-8').read()
    m = re.search(r'<script src="(app\.[0-9a-f]+\.js)"></script>', h)
    if not m:
        print('no external bundle'); return
    d = os.path.dirname(os.path.abspath(path))
    body = open(os.path.join(d, m.group(1)), encoding='utf-8').read()
    h = h[:m.start()] + '<script>' + body + '</script>' + h[m.end():]
    open(path, 'w', encoding='utf-8').write(h)
    os.remove(os.path.join(d, m.group(1)))
    print('joined back; index.html', len(h.encode('utf-8')), 'bytes')

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--join']
    target = args[0] if args else 'index.html'
    (join if '--join' in sys.argv[1:] else split)(target)
