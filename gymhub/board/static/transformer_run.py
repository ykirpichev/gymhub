# GymHub · appended to your milestone 4 or 5 code by Download transformer.py
# torchrun --master-addr=127.0.0.1 --nproc-per-node=2 transformer.py --steps 16
def _run_project():
    import argparse
    import os
    import sys
    from pathlib import Path
    import torch
    import torch.distributed as dist

    alphabet = " acehimnorst"
    parser = argparse.ArgumentParser(description="Train the GymHub character decoder.")
    parser.add_argument("--steps", type=int, default=16, help="Number of new updates")
    parser.add_argument("--prompt", default="the ")
    parser.add_argument("--length", type=int, default=12)
    parser.add_argument("--cuda", action="store_true", help="Use NCCL and one GPU per rank")
    if _CHECKPOINTS:
        parser.add_argument("--resume", type=Path)
        parser.add_argument("--save", type=Path, help="New directory for this checkpoint")
    args = parser.parse_args()
    if args.steps < 1 or args.length < 0 or not args.prompt or set(args.prompt) - set(alphabet):
        parser.error(f"Use positive steps, nonnegative length and a prompt from {alphabet!r}")
    if sys.platform == "darwin":
        os.environ.setdefault("GLOO_SOCKET_IFNAME", "lo0")
    device = torch.device("cuda", int(os.environ["LOCAL_RANK"])) if args.cuda else torch.device("cpu")
    if args.cuda:
        torch.cuda.set_device(device)
    dist.init_process_group("nccl" if args.cuda else "gloo")
    try:
        world, rank = dist.get_world_size(), dist.get_rank()
        if world not in (1, 2, 3, 6):
            parser.error("Choose 1, 2, 3 or 6 processes for six heads.")

        def encode(text):
            return torch.tensor([alphabet.index(c) for c in text], device=device)

        ids, prompt = encode("the cat sat on the mat " * 2), encode(args.prompt)
        if _CHECKPOINTS and args.resume:
            # Milestone 5 performs a trial update. Start at the saved boundary
            # so the loss curve includes every requested update exactly once.
            state, _ = solve(args.resume, None, ids)
        else:
            generator = torch.Generator().manual_seed(73)
            weights = {}
            for name in "qkvoabc":
                shape = {"a": (12, 24), "b": (24, 12)}.get(name, (12, 12))
                full = torch.randn(*shape, generator=generator) * 0.12
                axis = 0 if name in ("o", "b") else 1
                weights[name] = full.chunk(world, dim=axis)[rank].clone().contiguous().to(device)
            state = {"step": 0, "w": weights}
            for group in ("m", "v"):
                state[group] = {k: torch.zeros_like(w) for k, w in weights.items()}

        state, curve, suffix = fit(ids, state, args.steps, prompt, args.length)
        if rank == 0:
            losses = curve.tolist()
            print("Training loss:", " ".join(f"{v:.4f}" for v in losses))
            lo, hi = min(losses), max(losses)
            print("Curve:", "".join("▁▂▃▄▅▆▇█"[round(7*(v-lo)/(hi-lo or 1))] for v in losses))
            print("Sample:", args.prompt + "".join(alphabet[i] for i in suffix.tolist()))
            print(f"Step {state['step']} on {world} ranks")
        if _CHECKPOINTS and args.save:
            if rank == 0:
                args.save.mkdir(parents=True, exist_ok=False)
            dist.barrier()
            solve(args.save, state, ids)
            dist.barrier()
            if rank == 0:
                print("Saved", args.save)
    finally:
        dist.destroy_process_group()


if __name__ == "__main__":
    _run_project()
