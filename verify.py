from pathlib import Path
import hashlib, tempfile, subprocess, sys, json, shutil
base = Path(__file__).resolve().parent
def canonical(name, data):
    # Preserve exact bytes for all files except the SVG line endings.
    return data.replace(b'\r\n', b'\n') if Path(name).suffix == '.svg' else data

for row in (base / 'SHA256SUMS').read_text().splitlines():
    digest, path = row.split('  ', 1)
    if hashlib.sha256(canonical(path, (base / path).read_bytes())).hexdigest() != digest:
        raise SystemExit('Checksum mismatch: ' + path)
with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    shutil.copytree(base / 'data', tmp / 'data')
    shutil.copy(base / 'reproduce.py', tmp)
    command = [sys.executable, 'reproduce.py']
    subprocess.run(command, cwd=tmp, check=True, stdout=subprocess.PIPE)
    for file in (base / 'outputs').iterdir():
        if canonical(file, file.read_bytes()) != canonical(file, (tmp / 'outputs' / file.name).read_bytes()):
            raise SystemExit('Different output: ' + file.name)
    path = tmp / 'data/answers.json'
    obj = json.loads(path.read_text())
    obj['main_sql']['N01']['status'] = 'error'
    path.write_text(json.dumps(obj))
    test = subprocess.run(command, cwd=tmp, capture_output=True)
    if not test.returncode or b'DIFFERS' not in test.stdout:
        raise SystemExit('Negative test failed')
print('PASS: manifest, clean reproduction and negative test')
