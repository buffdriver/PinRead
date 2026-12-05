"""Explicit provenance and notices for frozen release dependencies and inventories."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent
OPENSSL_NOTICES = ROOT / 'third_party' / 'openssl'
MAP_REPOSITORY = 'https://github.com/tomlogic/pinball-memory-maps'
ODBL = 'https://opendatacommons.org/licenses/odbl/1-0/'
DBCL = 'https://opendatacommons.org/licenses/dbcl/1-0/'


def collect_openssl_notices(archive, target, notices_root=OPENSSL_NOTICES):
    """Inspect the actual frozen archive, not the build interpreter's SSL module."""
    components = []
    copied = set()
    for name in sorted(archive.toc):
        filename = name.replace('\\', '/').rsplit('/', 1)[-1]
        if not re.fullmatch(r'lib(?:crypto|ssl)(?:[-_].*)?\.dll', filename, re.I):
            continue
        data = archive.extract(name)
        versions = set(re.findall(rb'OpenSSL (\d+\.\d+\.\d+)(?= |\x00)', data))
        if len(versions) != 1:
            raise RuntimeError(f'Cannot identify one OpenSSL version in {name}')
        version = versions.pop().decode('ascii')
        directory = notices_root / version
        required = ('LICENSE.txt', 'COPYRIGHT.txt')
        if not all((directory / file).is_file() for file in required):
            raise RuntimeError(
                f'OpenSSL {version} in {name} lacks reviewed notices; '
                f'add version-matched notices under {directory}')
        if version not in copied:
            for file in required:
                shutil.copy2(directory / file, target / f'OpenSSL-{version}-{file}')
            copied.add(version)
        components.append(dict(file=name, version=version, license='Apache-2.0',
                               source=f'https://github.com/openssl/openssl/tree/openssl-{version}',
                               notices=[f'runtime_licenses/OpenSSL-{version}-{file}'
                                        for file in required]))
    return components


def inventory_notice(upstream, source_commit):
    """Keep inventory lines machine-readable and attribution in a companion file."""
    lines = [
        'PinRead ROM inventory provenance',
        f'PinRead source commit: {source_commit}',
        '',
        'NATIVE_ROMS.txt: sorted built-in ROM definitions.',
        'Support definitions do not establish exhaustive decoding validation.',
    ]
    if upstream is None:
        lines += ['SUPPORTED_ROMS.txt: identical to NATIVE_ROMS.txt (native-only build).']
    else:
        revision = upstream['maps_revision']
        lines += [
            '',
            'This program makes use of content from the Pinball Memory Maps project.',
            'Pinball Memory Maps — Tom Collins and contributors.',
            MAP_REPOSITORY,
            f'Exact upstream map revision: {revision}',
            f'{MAP_REPOSITORY}/tree/{revision}',
            f"Upstream parser revision: {upstream['parser_revision']}",
            f"Map index SHA-256: {upstream['index_sha256']}",
            '',
            'SUPPORTED_ROMS.txt is a machine-readable list combining native ROM',
            'definitions with ROM identifiers selected from the upstream map index.',
            'This combined inventory is made available under ODbL 1.0:',
            ODBL,
            'Individual upstream database contents retain DbCL 1.0:',
            DBCL,
            'The PinRead software remains MIT licensed; data retains its own terms.',
            '',
            'To reproduce the inventory, check out the PinRead source commit and',
            'external parser/map revisions above; configure the external checkout',
            'as --upstream, then run PinRead -lr. The build verifies the result',
            'against the sorted union of the upstream inventory and NATIVE_ROMS.',
            'The complete combined list is included in machine-readable text.',
        ]
    return lines
