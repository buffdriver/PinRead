"""Build and verify a Windows x64 release from a committed source tree."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import zipfile

import pinread
from release_notices import collect_openssl_notices, inventory_notice

ROOT = Path(__file__).resolve().parent
DOCS = ('README.md', 'USAGE.md', 'CHANGELOG.md', 'LICENSE',
        'THIRD_PARTY_NOTICES.txt', 'pinread.ini.example')


def run(args, **kwargs):
    return subprocess.run([str(x) for x in args], cwd=ROOT, check=True, **kwargs)


def git(path, *args):
    return run(['git', '-C', path, *args], capture_output=True, text=True).stdout.strip()


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def inventory(command, upstream, config):
    result = run([*command, '-lr', '--upstream', upstream, '--config', config], capture_output=True, text=True)
    names = result.stdout.splitlines()
    if not names or names != sorted(set(names)) or any(not re.fullmatch(r'[a-z0-9_]+', name) for name in names):
        raise RuntimeError('Invalid supported-ROM inventory')
    return names, result.stderr


def output_file(path, lines):
    path.write_text('\n'.join(lines)+'\n', encoding='utf-8')


def collect_licenses(target):
    target.mkdir()
    python_license = Path(sys.base_prefix)/'LICENSE.txt'
    if not python_license.is_file():
        raise RuntimeError('Python runtime LICENSE.txt not found')
    shutil.copy2(python_license, target/'Python-LICENSE.txt')
    for package in ('pyinstaller', 'windows-curses'):
        dist = importlib.metadata.distribution(package)
        files = [p for p in (dist.files or []) if p.name.lower().startswith(('license','copying','notice','copyright'))]
        if not files:
            raise RuntimeError(f'No packaged license file found for {package}; review its distribution metadata')
        for i, file in enumerate(files):
            shutil.copy2(dist.locate_file(file), target/f'{package}-{i}-{file.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, default=ROOT.parent/'py-pinmame-nvmaps')
    parser.add_argument('--nvram-dir', type=Path, default=ROOT.parent/'nvram')
    parser.add_argument('--native-only', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT/'release')
    args = parser.parse_args()
    if sysconfig.get_platform() != 'win-amd64':
        parser.error('Run with Windows x64 Python (win-amd64)')
    if git(ROOT, 'status', '--porcelain', '--untracked-files=no'):
        parser.error('Commit or restore tracked changes before building')
    commit = git(ROOT, 'rev-parse', 'HEAD')
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    name = f'PinRead-{pinread.VERSION}-win64' + ('-native' if args.native_only else '')
    final = args.output/name
    archive = args.output/(name+'.zip')
    checksum = args.output/(name+'.zip.sha256')
    if any(x.exists() for x in (final, archive, checksum)):
        parser.error('Release output exists; move the prior build aside or use --output')
    upstream_info = None
    if not args.native_only:
        upstream = args.upstream.resolve()
        names, _, problems = pinread.map_inventory(upstream)
        if problems or not names:
            raise RuntimeError(f'Upstream map inventory incomplete: {problems[:3]}')
        pinread.load_upstream(upstream)
        fixture = args.nvram_dir.resolve()/'abv106.nv'
        if not fixture.is_file():
            raise RuntimeError('Upstream smoke test requires abv106.nv in --nvram-dir')
        upstream_info = dict(parser_revision=git(upstream, 'rev-parse', 'HEAD'),
                             maps_revision=git(upstream/'maps', 'rev-parse', 'HEAD'),
                             parser_sha256=sha(upstream/'nvram_parser.py'),
                             index_sha256=sha(upstream/'maps'/'index.json'))
        if git(upstream, 'status', '--porcelain') or git(upstream/'maps', 'status', '--porcelain'):
            raise RuntimeError('Upstream checkout is dirty; use a clean pinned checkout for release')
    run([sys.executable, '-B', '-m', 'unittest', '-v'])
    with tempfile.TemporaryDirectory(prefix='pinread-build-', dir=args.output) as tmp:
        tmp = Path(tmp)
        stage = tmp/name
        stage.mkdir()
        cfg = tmp/'empty.ini'
        cfg.write_text('[paths]\n', encoding='utf-8')
        missing = tmp/'no-upstream'
        run([sys.executable, '-m', 'PyInstaller', '--onefile', '--console', '--noupx',
             '--name', 'PinRead', '--hidden-import', 'curses.ascii',
             '--distpath', stage, '--workpath', tmp/'build', '--specpath', tmp,
             ROOT/'pinread.py'])
        exe = stage/'PinRead.exe'
        command = [exe]
        if run([exe, '-v'], capture_output=True, text=True).stdout.strip() != f'PinRead {pinread.VERSION}':
            raise RuntimeError('Executable version mismatch')
        native, _ = inventory(command, missing, cfg)
        if native != sorted(pinread.NATIVE_ROMS):
            raise RuntimeError('Frozen native inventory differs from source')
        configured = native
        if upstream_info:
            configured, warnings = inventory(command, upstream, cfg)
            if warnings or configured != sorted(set(names)|pinread.NATIVE_ROMS):
                raise RuntimeError('Frozen upstream inventory differs from source or emitted warnings: '+warnings)
        # Read synthetic SPIKE-1 and both SPIKE-2 layouts, then an actual local legacy save if configured.
        from test_pinread import make_container, make_blob
        synthetic = tmp/'got_137h.nv'
        synthetic.write_bytes(make_container([make_blob(9876543210)]))
        from test_spike2 import make_spike2_container
        spike2_samples = []
        for rom in ('swars_131h', 'beatles_129h'):
            sample = tmp/(rom+'.nv')
            sample.write_bytes(make_spike2_container(rom, wide=True))
            spike2_samples.append((sample, missing))
        for sample, maps in [(synthetic, missing)] + spike2_samples + ([(fixture, upstream)] if upstream_info else []):
            before = sha(sample)
            opts = [sample, '--json', '--upstream', maps, '--config', cfg]
            expected = json.loads(run([sys.executable, ROOT/'pinread.py', *opts], capture_output=True, text=True).stdout)
            actual = json.loads(run([exe, *opts], capture_output=True, text=True).stdout)
            if expected != actual or actual['status'] != 'ok' or not actual['rows'] or sha(sample) != before:
                raise RuntimeError(f'Packaged read failed: {sample.name}')
        output_file(stage/'NATIVE_ROMS.txt', native)
        output_file(stage/'SUPPORTED_ROMS.txt', configured)
        for filename in DOCS:
            shutil.copy2(ROOT/filename, stage/filename)
        licenses = stage/'runtime_licenses'
        collect_licenses(licenses)
        from PyInstaller.archive.readers import CArchiveReader
        openssl_components = collect_openssl_notices(CArchiveReader(str(exe)), licenses)
        output_file(stage/'ROM_INVENTORY_NOTICE.txt', inventory_notice(upstream_info, commit))
        info = dict(version=pinread.VERSION, source_commit=commit, python=sys.version.split()[0],
                    pyinstaller=importlib.metadata.version('pyinstaller'),
                    windows_curses=importlib.metadata.version('windows-curses'),
                    native_rom_count=len(native), configured_rom_count=len(configured), upstream=upstream_info,
                    openssl_components=openssl_components, inventory_notice='ROM_INVENTORY_NOTICE.txt',
                    checks=['synthetic unit tests','frozen version','frozen inventory','source/frozen SPIKE-1 and both SPIKE-2 layout parity', 'version-matched OpenSSL notices', 'inventory provenance'] +
                           (['source/frozen upstream smoke parity'] if upstream_info else []))
        (stage/'BUILD_INFO.json').write_text(json.dumps(info, indent=2)+'\n', encoding='utf-8')
        output_file(stage/'SHA256SUMS.txt', [f'{sha(f)}  {f.relative_to(stage).as_posix()}' for f in sorted(stage.rglob('*')) if f.is_file()])
        temp_zip = tmp/(name+'.zip')
        with zipfile.ZipFile(temp_zip, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in sorted(stage.rglob('*')):
                if f.is_file():
                    z.write(f, f.relative_to(tmp).as_posix())
        with zipfile.ZipFile(temp_zip) as z:
            if z.testzip() is not None:
                raise RuntimeError('ZIP CRC verification failed')
        stage.rename(final)
        temp_zip.rename(archive)
        output_file(checksum, [f'{sha(archive)}  {archive.name}'])
    print(f'Release build: {archive}')
    print(f'Native definitions: {len(native)}; configured definitions: {len(configured)}')
    print('Review the package and complete cabinet acceptance before tagging.')


if __name__ == '__main__':
    main()
