from pathlib import Path
import shutil, subprocess, sys, tempfile

def run(folder, expected):
    p = subprocess.run([sys.executable, 'verify.py'], cwd=folder, capture_output=True)
    if (p.returncode == 0) != expected or (not expected and b'Checksum mismatch' not in p.stderr):
        raise RuntimeError((p.stdout, p.stderr))

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp) / 'copy'
    shutil.copytree(Path(__file__).resolve().parent, folder)
    svg = folder / 'outputs/figure_2.svg'
    original = svg.read_bytes().replace(b'\r\n', b'\n')
    for sep in (b'\n', b'\r\n'):
        svg.write_bytes(original.replace(b'\n', sep))
        run(folder, True)
    svg.write_bytes(original.replace(b'Figure 2', b'Figure 9'))
    run(folder, False)
    svg.write_bytes(original)
    csv = folder / 'outputs/table_II.csv'
    csv.write_bytes(csv.read_bytes() + b' ')
    run(folder, False)
print('PASS: LF, CRLF, SVG tampering and CSV tampering')
