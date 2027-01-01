"""Run the existing study with equivalent caching in the main and spawned workers."""
from concurrent.futures import ProcessPoolExecutor, as_completed
import argparse
import hashlib
import sys
import runtime as F
F.install()
import run_diagnostic as R


def parallel(function, keys, device, workers):
    if workers < 1:
        raise ValueError('Positive worker count required')
    # Imports alone do not install runtime patches in a spawned Windows worker.
    with ProcessPoolExecutor(max_workers=workers, initializer=F.install) as pool:
        futures = {pool.submit(function, key, device): key for key in keys}
        for n, future in enumerate(as_completed(futures), 1):
            try:
                print(f'[{n}/{len(keys)}] {future.result()}', flush=True)
            except Exception:
                for pending in futures:
                    pending.cancel()
                raise


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'fasttest':
        import unittest
        import os
        p = argparse.ArgumentParser(); p.add_argument('stage'); p.add_argument('--device', default='cpu')
        a = p.parse_args(); os.environ['FAST_TEST_DEVICE'] = a.device
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_fast'))
        if not result.wasSuccessful():
            raise SystemExit(1)
    else:
        R.parallel = parallel
        # Additional runtime provenance is included in the ordinary artifact hash manifest.
        # No training/result identity, parent file or checkpoint is rewritten.
        if sys.argv[1] == 'preflight':
            R.prepare()
            files = {p.name: F.Q.C.paths.sha_lf(p) for p in F.HERE.glob('*.py')}
            F.Q.C.write(F.Q.OUT / 'ACCELERATION.json', dict(version=1, files=files,
                changes=['64MiB CUDA encoder-array cache per worker', '2048-entry frozen local-history feature cache'],
                scientific_source_identity=F.Q.identity(), settings_changed=False))
        R.main()
