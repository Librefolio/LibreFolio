"""Tests that read the text of a source file changed between two refs: a lane that changed the file may not have run them.
usage: source_readers.py <repo or worktree> <base> <tip>   -> one path per line, relative to frontend/"""
import os, re, subprocess, sys
repo, base, tip = sys.argv[1:4]
g = lambda *a: subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True).stdout
changed = {os.path.basename(l) for l in g('diff', '--name-only', base, tip, '--', 'frontend/src').split('\n') if l and '.test.' not in l}
for line in g('grep', '-lE', r'readFileSync|\?raw', tip, '--', 'frontend/src').split('\n'):
    if '.test.' in line:
        path = line.split(':', 1)[1]
        names = set(re.findall(r"([A-Za-z0-9_+\-]+(?:\.svelte)?(?:\.ts|\.svelte|\.css|\.json))['\"?`]", g('show', line)))
        if (names - {'index.ts'}) & changed:
            print(path.removeprefix('frontend/'))
