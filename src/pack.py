"""Write compressed byte differences for the public Windows installer."""
import gzip
import json
from struct import pack
from pathlib import Path
import numpy as np
from model import arc, root, game
from gait import filehash, PACKAGE, STATIC, WEAPON_FILES

PATCHES = root.parent / 'patches'


def patch(before: Path, after: Path, output: Path):
    """Match resources by index so insertions don't shift the remaining data."""
    source = np.frombuffer(before.read_bytes(), dtype=np.uint8)
    target = np.frombuffer(after.read_bytes(), dtype=np.uint8)
    old, new = list(arc(before)), list(arc(after))
    if not old or [r[:2] for r in old] != [r[:2] for r in new]:
        raise ValueError(f'Archive layout changed for {before}')
    data = bytearray(pack('<4sI', b'JDP1', target.size))
    cursor = 0

    def emit(offset, count):
        nonlocal cursor
        if not 0 < count <= source.size:
            raise ValueError('Invalid patch block size')
        # Every output byte is relative to a byte in the input, even for the
        # expanded model. A largely untouched block compresses to nearly zero.
        offset = min(offset, source.size - count)
        delta = target[cursor:cursor+count] - source[offset:offset+count]
        data.extend(pack('<II', offset, count))
        data.extend(delta.tobytes())
        cursor += count

    emit(0, new[0][-1])
    for a, b in zip(old, new):
        if cursor != b[-1]:
            raise ValueError('Non-contiguous destination')
        emit(a[-1], len(b[2]))
    if cursor != target.size:
        raise ValueError('Incomplete patch')
    output.write_bytes(gzip.compress(data, compresslevel=9, mtime=0))
    return filehash(output)


def main():
    PATCHES.mkdir(exist_ok=True)
    inputs = json.loads((root/'inputs.json').read_text())
    result = {}
    for name in ('pl01.arc', 'ep01.arc', *WEAPON_FILES):
        group = 'wep' if name.startswith('wep') else 'pl'
        original = (game/'wep' if group == 'wep' else game) / name
        if filehash(original) != inputs[name]['original']:
            raise ValueError(f'Original archive mismatch for {name}')
        main = PACKAGE/group/name
        base = STATIC/name if group == 'pl' else original
        info = {'original': filehash(original), 'static': filehash(base), 'animated': filehash(main)}
        if group == 'pl':
            info['outfitPatch'] = patch(original, base, PATCHES/(name+'.outfit.jdp'))
        if base != main and info['static'] != info['animated']:
            info['motionPatch'] = patch(base, main, PATCHES/(name+'.motion.jdp'))
        result[name] = info
    (PATCHES/'index.json').write_text(json.dumps(result, indent=2)+'\n', encoding='ascii', newline='\n')
    print('Packed the Christmas outfit and custom movement for', len(result), 'archives.')


if __name__ == '__main__':
    main()
