"""Optional memory measurements for Coach. Never trace an invocation used for timing."""

import json
import resource
import subprocess
import sys
import tracemalloc


def _rss_bytes(who: int) -> int:
    peak = resource.getrusage(who).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def cuda_peak(cuda, call) -> int:
    """Additional live PyTorch allocations on the active device, above prepared inputs."""
    cuda.synchronize()
    baseline = cuda.memory_allocated()
    cuda.reset_peak_memory_stats()
    call()
    cuda.synchronize()
    return max(0, cuda.max_memory_allocated() - baseline)


def _python_peak(problem, module, inputs) -> int | None:
    from gymkit.runner import _invoke

    # Don't reset another profiler's statistics. Trace only the solution and
    # its return value, releasing each answer before the next test.
    if tracemalloc.is_tracing():
        return None
    tracemalloc.start()
    try:
        for args in inputs:
            _invoke(problem, module, args)
        if tracemalloc.is_tracing():
            return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return None


def report(gym, problem, lang, path) -> None:
    """Use the first timed seed, or one pass over all built-in cases."""
    from gymkit.runner import COMPILED, _args, _invoke, _plain_args, _torch, load_module

    # Capture the host peak before tracemalloc adds any bookkeeping overhead.
    if gym.lang(lang).kind == "rattle":
        return  # proof checking and executable timing are separate
    toolchain = COMPILED.get(gym.lang(lang).kind)
    if toolchain is None:
        print(f"  peak    rss {_rss_bytes(resource.RUSAGE_SELF)} bytes")
    cases = [problem.performance_case(1000)] if problem.performance_case else problem.functional_cases()
    if toolchain is not None:
        exe = toolchain.build(problem.directory, path, "bench")
        payload = json.dumps({"cases": [_plain_args(problem, case) for case in cases]})
        # A fresh parent sees only the benchmark executable in RUSAGE_CHILDREN,
        # not the compiler, sanitizer or any previously run test binaries.
        result = subprocess.run([sys.executable, "-m", "gymkit.memory", str(exe)],
                                input=payload, text=True, capture_output=True, timeout=130, check=True)
        print(f"  peak    rss {int(result.stdout)} bytes")
        return

    module = load_module(path)
    inputs = [_args(problem, case, fresh=True) for case in cases]
    torch = _torch()
    if torch is not None and torch.cuda.is_initialized():
        def solve():
            for args in inputs:
                _invoke(problem, module, args)

        peak = cuda_peak(torch.cuda, solve)
        print(f"  peak    cuda {peak} bytes")
        return
    peak = _python_peak(problem, module, inputs)
    if peak is not None:
        print(f"  peak    python {peak} bytes")


if __name__ == "__main__":
    # The compiled harness reads its normal JSON input directly from stdin.
    subprocess.run([sys.argv[1]], stdout=subprocess.DEVNULL, check=True, timeout=120)
    print(_rss_bytes(resource.RUSAGE_CHILDREN))
