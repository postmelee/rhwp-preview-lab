"""Validate a Pages producer using rhwp's standard release build contract."""
import os
from pathlib import Path
import shutil
import sys
import tempfile

from control import valid_sha


def validate(cache, bundle):
    # rhwp's own restore command accepts manual CI producers only. Pages also
    # produces packages on main pushes and scheduled runs, never on PRs.
    receipt = bundle / 'receipt.json'
    if bundle.is_symlink() or receipt.is_symlink() or not receipt.is_file():
        raise ValueError('missing or linked receipt')
    data = cache.read_json(receipt)
    if (data['ref'] != 'refs/heads/main' or data['event'] not in ('push', 'schedule', 'workflow_dispatch')
            or data.get('pr_number') is not None or not data['run_id'].isdigit()):
        raise ValueError('unexpected Pages producer')
    current = cache.identity('wasm')
    if data['identity'] != current or data['key'] != cache.key_for(current):
        raise ValueError('WASM inputs or toolchain changed')
    expected = {'build.json', *(f'pkg/{name}' for name in cache.PACKAGE_FILES)}
    if set(data['files']) != expected or data['files'] != cache.files_in(bundle):
        raise ValueError('unexpected or changed WASM package')
    producer = valid_sha(data['source_sha'])
    cache.verify_wasm(bundle / 'build.json', [bundle / 'pkg'], producer)
    return producer, data['run_id']


def restore(cache, bundle):
    producer, run = validate(cache, bundle)
    with tempfile.TemporaryDirectory(dir='.') as staging:
        package = Path(staging) / 'pkg'
        shutil.copytree(bundle / 'pkg', package)
        package.rename('pkg')
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print(f'producer={producer}', file=output)
        print(f'run={run}', file=output)
        print('reused=true', file=output)
    print(f'Verified WASM reuse from {producer} (run {run}) for {cache.head()}')


if __name__ == '__main__':
    # Run only in the unprivileged build job, from the pinned source checkout.
    sys.path.insert(0, str(Path.cwd() / 'scripts'))
    import ci_render_build_cache
    restore(ci_render_build_cache, Path('../wasm-product'))
