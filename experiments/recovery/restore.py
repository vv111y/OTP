"""Run beside the pinned R2.1 files in a disposable directory, never on real data."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory

EXPECTED = {'note.txt': b'synthetic recovery\n', 'sample.dat': bytes(range(256))}


def pack(files):
    raw = BytesIO()
    with tarfile.open(fileobj=raw, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        for name, data in files.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            archive.addfile(entry, BytesIO(data))
    return raw.getvalue()


def unpack(raw, target):
    with tarfile.open(fileobj=BytesIO(raw), mode='r:') as archive:
        members = archive.getmembers()
        if [m.name for m in members] != list(EXPECTED) or not all(m.isfile() for m in members):
            raise ValueError('unexpected inventory')
        payloads = {m.name: archive.extractfile(m).read() for m in members}
        if payloads != EXPECTED:
            raise ValueError('unexpected content')
    target.mkdir()
    for name in EXPECTED:
        with (target / name).open('xb') as out:
            out.write(payloads[name])
    if {p.name: p.read_bytes() for p in target.iterdir()} != EXPECTED:
        raise ValueError('restore readback failed')


def main():
    here = Path(__file__).resolve().parent
    with TemporaryDirectory(dir=here) as tmp:
        work = Path(tmp)
        for bad in (EXPECTED | {'counter.txt': b'extra'}, EXPECTED | {'note.txt': b'changed'}):
            try:
                unpack(pack(bad), work / 'rejected')
            except ValueError:
                continue
            raise RuntimeError('invalid inventory accepted')
        raw = pack(EXPECTED)
        print('USTAR', len(raw), 'bytes', sha256(raw).hexdigest(), flush=True)
        (work / 'input.tar').write_bytes(raw)
        subprocess.run([shutil.which('node'), '--permission', f'--allow-fs-read={here}',
                        f'--allow-fs-write={work}', here / 'restore.mjs'], cwd=work,
                       env={'LC_ALL': 'C'}, check=True, timeout=20)
        for generation in ('G1', 'G2'):
            name = generation + '.gcm'
            first, second = [(work / role / name).read_bytes() for role in ('primary', 'backup')]
            if first != second or len(first) != len(raw) + 28:
                raise ValueError('inconsistent images')
            data = (work / (generation + '.tar')).read_bytes()
            if data != raw:
                raise ValueError('restored archive differs from independent source')
            unpack(data, work / generation)
            print(generation, 'restored two regular files, 275 bytes verified')
        for role in ('primary', 'backup'):
            if {p.name for p in (work / role).iterdir()} != {'G1.gcm', 'G2.gcm'}:
                raise ValueError('unexpected image')
        for role in ('primary', 'backup'):
            (work / role / 'G1.gcm').unlink()
        print('G2 accepted. Both known G1 images removed. Extra entry and altered content refused.')


if __name__ == '__main__':
    main()
