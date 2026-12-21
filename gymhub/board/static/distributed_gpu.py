"""Distributed GPU programming lab. Edit the three functions above the checks.

    torchrun --master-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py gradient
    torchrun --master-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py linear
    torchrun --master-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py softmax
    torchrun --master-addr=127.0.0.1 --nproc-per-node=3 distributed_gpu.py all

Append --cuda to use one NVIDIA GPU per process with NCCL instead of Gloo.
The initial local answers should fail. Keep every rank in the same collectives.
"""

import argparse
from datetime import timedelta
import os

import torch
import torch.distributed as dist


def gradient(mean, count):
    """Return the global mean over examples. An idle rank has a finite placeholder."""
    # TODO: pack a weighted sum and count, then perform one SUM all-reduce.
    return mean


def linear(x, weight, bias):
    """Return the full output for a row-sharded weight and replicated bias."""
    # TODO: combine partial products. Where should the bias be added?
    return x @ weight + bias


def softmax(logits):
    """Return the local slice of a softmax over the entire vocabulary."""
    # TODO: use a scalar MAX and a scalar SUM, even for unequal shard lengths.
    return logits.softmax(dim=0)


# Checks below. Each process builds the same tiny dense example for comparison.
def check_gradient(rank, size, device):
    means = torch.arange(1, 3 * size + 1, device=device, dtype=torch.float32).view(size, 3)
    for start in (1, 0):
        counts = torch.arange(start, start + size, device=device)
        expected = (means * counts[:, None]).sum(dim=0) / counts.sum()
        got = gradient(means[rank].clone(), rank + start)
        torch.testing.assert_close(got, expected)


def check_linear(rank, size, device):
    # Different numbers of rows on different workers, identical output widths.
    rows = 2 * size + 1
    x = torch.arange(rows, device=device, dtype=torch.float32) - 1
    weight = torch.arange(rows * 3, device=device, dtype=torch.float32).view(rows, 3) % 7 - 3
    bias = x.new_tensor([1, -2, 3])
    expected = x @ weight + bias
    got = linear(x.tensor_split(size)[rank].clone(), weight.tensor_split(size)[rank].clone(), bias)
    torch.testing.assert_close(got, expected)


def check_softmax(rank, size, device):
    values = torch.arange(2 * size + 1, device=device, dtype=torch.float32)
    for logits in (1000 + values, -1000 - values, torch.zeros_like(values)):
        expected = logits.softmax(dim=0).tensor_split(size)[rank]
        got = softmax(logits.tensor_split(size)[rank].clone())
        torch.testing.assert_close(got, expected)


def main():
    checks = {"gradient": check_gradient, "linear": check_linear, "softmax": check_softmax}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=[*checks, "all"])
    parser.add_argument("--cuda", action="store_true")
    args = parser.parse_args()
    if int(os.environ.get("WORLD_SIZE", 1)) < 2:
        parser.error("Use torchrun --master-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py " + args.task)
    device = torch.device("cpu")
    if args.cuda:
        if not dist.is_nccl_available() or torch.cuda.device_count() < int(os.environ["LOCAL_WORLD_SIZE"]):
            parser.error("--cuda needs NCCL and one visible NVIDIA GPU per local process")
        device = torch.device("cuda", int(os.environ["LOCAL_RANK"]))
        torch.cuda.set_device(device)

    dist.init_process_group("nccl" if args.cuda else "gloo", timeout=timedelta(seconds=30))
    try:
        rank, size = dist.get_rank(), dist.get_world_size()
        for name, check in checks.items():
            if args.task in (name, "all"):
                try:
                    check(rank, size, device)
                except AssertionError as exc:
                    raise AssertionError(f"{name} failed on rank {rank} of {size}\n{exc}") from exc
                dist.barrier()
                if rank == 0:
                    print(f"PASS {name} on {size} ranks ({dist.get_backend()})", flush=True)
    finally:
        dist.destroy_process_group()


if __name__ == "__main__":
    main()
