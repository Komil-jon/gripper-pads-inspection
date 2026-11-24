"""Extract the five-piece STL and a textured-pair-only STL; Python stdlib only."""
from pathlib import Path
import hashlib
import io
import json
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
NAME = 'PRINT_5_ADDITIONAL_GRIPPER_FINGERTIPS.stl'

def main():
    audit = json.loads((ROOT / 'mesh_audit.json').read_text())
    archive_path = ROOT / 'FIVE_FINGERTIPS_STL.zip'
    if archive_path.exists():
        packed = archive_path.read_bytes()
    else:
        expected = [ROOT / 'archive' / f'FIVE_FINGERTIPS_STL.zip.part{i:02d}' for i in range(1,14)]
        missing = [p.name for p in expected if not p.is_file()]
        if missing:
            raise FileNotFoundError('Missing archive parts: ' + ', '.join(missing))
        packed = b''.join(p.read_bytes() for p in expected)
    if hashlib.sha256(packed).hexdigest() != 'e9fdc03301126e7cc8f4aa5d56234432993394d1e29752807c60beb44f21c594':
        raise ValueError('Print archive checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(packed)) as archive:
        data = archive.read(NAME)
    if hashlib.sha256(data).hexdigest() != audit['output_sha256']:
        raise ValueError('Five-piece STL checksum mismatch')
    count = struct.unpack('<I', data[80:84])[0]
    if len(data) != 84 + count * 50:
        raise ValueError('Invalid STL record length')
    target = ROOT / NAME
    if target.exists() and target.read_bytes() != data:
        raise FileExistsError(f'Refusing to overwrite a different file: {target}')
    target.write_bytes(data)
    rough_count = sum(p['triangles'] for p in audit['parts'] if p['id'].startswith('rough_'))
    # build_plate placed the two rough meshes first, preserving the supplied layout.
    pair = data[:80] + struct.pack('<I', rough_count) + data[84:84 + rough_count * 50]
    target = ROOT / 'PRINT_TEXTURED_GRIPPER_PAIR.stl'
    if target.exists() and target.read_bytes() != pair:
        raise FileExistsError(f'Refusing to overwrite a different file: {target}')
    target.write_bytes(pair)
    print(f'Verified and extracted {NAME} ({count:,} triangles; five main pieces)')
    print(f'Extracted {target.name} ({rough_count:,} triangles; two main pieces)')

if __name__ == '__main__':
    main()
