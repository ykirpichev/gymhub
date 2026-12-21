"""Short CPU compatibility probe only. No compiler build or project upload."""

import modal

probe = """
import os, platform, shutil
flags = set(open('/proc/cpuinfo').read().split())
print(platform.system(), platform.machine(), 'AVX2', 'avx2' in flags)
print('visible CPUs', len(os.sched_getaffinity(0)), 'free GiB', shutil.disk_usage('/tmp').free // 2**30)
print('other x86 features', sorted(flags.intersection({'bmi1','bmi2','fma','popcnt','avx','movbe','f16c'})))
assert platform.system() == 'Linux' and platform.machine() == 'x86_64' and 'avx2' in flags
"""
if __name__ == "__main__":
    app = modal.App.lookup("gymhub-rattle", create_if_missing=True)
    sandbox = modal.Sandbox.create(
        "python", "-c", probe, app=app, image=modal.Image.debian_slim(python_version="3.12"),
        cpu=(12, 12), memory=(32768, 32768), block_network=True, timeout=45,
    )
    try:
        status = sandbox.wait()
        print(sandbox.stdout.read(), sandbox.stderr.read())
        raise SystemExit(status)
    finally:
        sandbox.terminate()
