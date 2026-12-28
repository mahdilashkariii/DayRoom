import ast, hashlib, json
from pathlib import Path
root = Path(__file__).resolve().parents[1]
def read(name):
    text = (root / name).read_text(encoding='utf8').strip()
    if not text:
        raise ValueError(name)
    return text
cfg = json.loads(read('config.json'))
for key in ('profile', 'permissions'):
    json.loads(read(cfg[key]))
legacy = cfg['legacy_personality']
assert hashlib.sha256((root / legacy['file']).read_bytes()).hexdigest() == legacy['sha256']
tree = ast.parse(read(legacy['file']))
assert set(legacy['sections_for_new_prompt']) <= {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
for path in cfg['core_files'] + list(cfg['knowledge'].values()):
    read(path)
for spec in cfg['skills'].values():
    read(spec['file'])
    assert set(spec['knowledge']) <= cfg['knowledge'].keys()
assert cfg['runtime_mode'] == 'advisory_only'
print('OK: files, JSON, personality checksum, references, advisory mode')

