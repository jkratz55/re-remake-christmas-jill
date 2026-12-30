"""Windows integration tests. All writes go to a temporary copy of the game files."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[1]
index = json.loads((repo/'patches/index.json').read_text())
originals = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else repo/'src/Originals'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise RuntimeError(message)


def run_tests(test):
    app = test/'Game [trial] & data'
    native = app/'nativePC'
    live = native/'arc'
    backup = native/'JillChristmasBackup'
    local = test/'Local'
    inputs = {}
    for name, specs in index.items():
        group = 'wep' if name.startswith('wep') else 'pl'
        source = originals/group/name
        if group == 'pl' and not source.exists():
            source = originals/name
        require(digest(source) == specs['original'], source)
        rel = Path(group)/name
        (live/group).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, live/rel)
        inputs[name] = rel
    require(len(inputs) == 15, 'unexpected file list')
    (app/'bhd.exe').touch()
    untouched = live/'unrelated.txt'
    untouched.write_text('keep')
    env = dict(os.environ, LOCALAPPDATA=str(local))
    cmd = Path(os.environ['SystemRoot'])/'System32/cmd.exe'

    def run(action, expected, response='y', fail=False):
        # Use the double-click entry point and specify the test folder explicitly.
        folder = '' if action == 5 else f'"{app}"\n'
        result = subprocess.run(
            [str(cmd), '/d', '/c', 'Jill Setup.cmd'], cwd=repo,
            input=f'{action}\n{folder}{response}\nz\n', capture_output=True,
            text=True, errors='replace', env=env, timeout=60)
        require(expected in result.stdout and result.returncode == int(fail),
                result.stdout + result.stderr)
        print('Passed:', expected, flush=True)

    def check(version, has_backup=True):
        for name, rel in inputs.items():
            require(digest(live/rel) == index[name][version], name)
            if has_backup:
                require(digest(backup/rel) == index[name]['original'], 'Backup of '+name)
        require(untouched.read_text() == 'keep', 'unrelated file changed')
        require(not list(native.glob('JillTemp-*')), 'leftover temporary files')

    run(2, 'All 15 files recognized')
    run(1, 'Cancelled.', 'n')
    check('original', False)
    require(not backup.exists(), 'unexpected backup')
    run(1, 'Updated 15 files and verified all 15')
    check('animated')
    run(1, 'Already installed.')
    check('animated')
    run(3, 'Updated 14 files and verified all 15')
    check('static')
    run(4, 'Updated 2 files and verified all 15')
    check('original')
    last = live/'wep/wep1c.arc'
    before = last.read_bytes()
    last.write_bytes(b'other mod')
    run(1, 'Unrecognized game file', fail=True)
    require(last.read_bytes() == b'other mod', 'another mod was overwritten')
    last.write_bytes(before)
    last.chmod(stat.S_IREAD)
    try:
        run(1, 'No changes kept', fail=True)
    finally:
        last.chmod(stat.S_IWRITE)
    check('original')
    broken = backup/'wep/wep1c.arc'
    broken.write_bytes(b'damaged backup')
    run(1, 'Incorrect original backup', fail=True)
    broken.write_bytes(before)
    check('original')
    config = local/'CAPCOM/Resident Evil - biohazard HD REMASTER/config.ini'
    config.parent.mkdir(parents=True)
    old = b'[GRAPHICS]\r\nShadowQuality=HIGH\r\n[DISPLAY]\r\nFullScreen=ON\r\n[JOYPAD]\r\nA=7\r\n'
    config.write_bytes(old)
    config.chmod(stat.S_IREAD)
    run(5, 'Windowed display preset applied')
    require(all(v in config.read_bytes() for v in (b'FullScreen=OFF', b'3440x1440', b'MainY=-31', b'A=7')), 'display')
    require(config.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY, 'read-only flag')
    require(next(config.parent.glob('*.bak')).read_bytes() == old, 'display backup')
    run(5, 'already active')
    check('original')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='JillTrial-') as tmp:
        run_tests(Path(tmp))
    print('Installer checks passed.')
