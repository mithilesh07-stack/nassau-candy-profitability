content = open('scripts/generate_pdfs.py', encoding='utf-8').read()
# Replace all remaining non-latin1 chars
import re

# Remove bullet unicode char everywhere
content = content.replace('\u2022', '-')
# Remove any remaining chars outside latin-1
def safe_latin1(text):
    out = []
    for ch in text:
        try:
            ch.encode('latin-1')
            out.append(ch)
        except UnicodeEncodeError:
            out.append('?')
    return ''.join(out)

content = safe_latin1(content)
open('scripts/generate_pdfs.py', 'w', encoding='utf-8').write(content)

# Now run it
import subprocess, sys
r = subprocess.run([sys.executable, 'scripts/generate_pdfs.py'], capture_output=True, text=True)
print('STDOUT:', r.stdout)
print('STDERR:', r.stderr[-2000:] if r.stderr else '')
print('Return code:', r.returncode)
