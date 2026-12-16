# GymHub · launcher appended to your transformer project
# torchrun --master-addr=127.0.0.1 --nproc-per-node=2 transformer.py --steps 16
def _run_project():
    import argparse
    import hashlib
    import math
    import os
    import sys
    import time
    from pathlib import Path
    import torch
    import torch.distributed as dist

    alphabet = " acehimnorst"
    parser = argparse.ArgumentParser(description="Train the GymHub character decoder.")
    parser.add_argument("--steps", type=int, default=16, help="Additional optimizer updates")
    parser.add_argument("--prompt", default="the ")
    parser.add_argument("--length", type=int, default=12)
    parser.add_argument("--temperature", type=float, default=0., help="Zero selects greedy decoding")
    parser.add_argument("--corpus", type=Path, help="Plain text in the course alphabet")
    parser.add_argument("--validation", default="the rain is on the sea ")
    parser.add_argument("--window", type=int, help="Targets per sampled window")
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--accumulate", type=int, default=1, help="Micro-batches per update")
    parser.add_argument("--warmup", type=int, default=0, help="Linear learning-rate warmup updates")
    parser.add_argument("--patience", type=int, default=0, help="Stop after this many unimproved validations")
    parser.add_argument("--cuda", action="store_true", help="Use NCCL and one GPU per rank")
    if _MILESTONE >= 5:
        parser.add_argument("--resume", type=Path, help="A single set of shards")
        parser.add_argument("--save", type=Path, help="A fresh output directory")
    if _MILESTONE >= 6:
        parser.add_argument("--profile", action="store_true")
        parser.add_argument("--baseline", type=float, help="Measured one-worker tokens/s")
    if _MILESTONE >= 7:
        parser.add_argument("--checkpoints", type=Path, help="New root for committed generations")
        parser.add_argument("--every", type=int, default=4)
        parser.add_argument("--fail-at", type=int, help="Simulate losing the last rank during a save")
        parser.add_argument("--recover", type=Path, help="Root containing committed generations")
        parser.add_argument("--best", action="store_true")
    args = parser.parse_args()
    args.profile = getattr(args, "profile", False)
    args.recover = getattr(args, "recover", None)
    args.checkpoints = getattr(args, "checkpoints", None)
    args.resume = getattr(args, "resume", None)
    corpus = args.corpus.read_text().strip("\r\n").replace("\n", " ") if args.corpus else "the cat sat on the mat " * 2
    if len(corpus) < 2 or len(args.validation) < 2 or not args.prompt or set(corpus + args.validation + args.prompt) - set(alphabet):
        parser.error(f"Use a nonempty prompt and sequences of at least two characters from {alphabet!r}")
    if min(args.steps, args.batch, args.accumulate) < 1 or min(args.length, args.warmup, args.patience, args.temperature) < 0:
        parser.error("Check steps, batch size, accumulation, length, warmup, patience and temperature.")
    if args.window is not None and not 1 <= args.window < len(corpus):
        parser.error("Choose a positive window shorter than the corpus.")
    if args.profile and args.baseline is not None and args.baseline <= 0:
        parser.error("Use a positive baseline.")
    if args.resume and args.recover or getattr(args, "best", False) and not args.recover:
        parser.error("Choose a single restart source. --best requires --recover.")
    if args.checkpoints and args.every < 1:
        parser.error("Choose a positive save interval.")
    if getattr(args, "fail_at", None) is not None and (not args.checkpoints or args.fail_at % args.every):
        parser.error("Choose a scheduled checkpoint step for --fail-at.")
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
        ids, prompt, held = map(encode, (corpus, args.prompt, args.validation))
        config = dict(corpus=hashlib.sha256(corpus.encode()).hexdigest(), window=args.window,
                      validation_text=args.validation, batch=args.batch, accumulate=args.accumulate,
                      warmup=args.warmup, patience=args.patience)
        seed, cursor, best, stale = 73, 0, float("inf"), 0
        if args.recover:
            args.resume, meta = select_checkpoint(args.recover, args.best)
            if meta.get("config") != config:
                parser.error("Recover with the original corpus and training settings.")
            seed, cursor, best, stale = (meta[k] for k in ("seed", "cursor", "best_loss", "stale"))
        if args.resume:
            state = restore(args.resume, ids)
            if args.recover:
                if state["step"] != meta["step"]:
                    raise ValueError("Manifest step differs from optimizer state")
            else:
                cursor = state["step"] * args.batch * args.accumulate
            if not rank:
                print(f"Restored step {state['step']} on {world} ranks, next window {cursor}")
        else:
            generator = torch.Generator().manual_seed(seed)
            weights = {}
            for name in "qkvoabc":
                shape = {"a": (12, 24), "b": (24, 12)}.get(name, (12, 12))
                full = torch.randn(*shape, generator=generator) * 0.12
                axis = 0 if name in ("o", "b") else 1
                weights[name] = full.chunk(world, dim=axis)[rank].clone().contiguous().to(device)
            state = {"step": 0, "w": weights}
            for group in ("m", "v"):
                state[group] = {k: torch.zeros_like(w) for k, w in weights.items()}

        def save_files(directory, interrupt=False):
            if rank == 0:
                directory.mkdir(parents=True, exist_ok=False)
            dist.barrier()
            if interrupt and rank == world - 1:
                raise RuntimeError("Simulated worker loss before checkpoint publication")
            writer = solve if _MILESTONE == 5 else checkpoint
            writer(directory, state, ids)
            dist.barrier()

        def update(current, offset):
            if not (args.window or args.batch > 1 or args.accumulate > 1 or args.warmup):
                new, losses, _ = fit(ids, current, 1, prompt, 0)
                return new, losses[0]
            # Equal-size windows have equal statistical weight. Apply AdamW once
            # after all micro-batches, using raw moments at the saved boundary.
            window = args.window or len(ids)-1
            step = current["step"] + 1
            lr = 0.015 * min(1., step / max(1, args.warmup))
            params = {k: torch.nn.Parameter(t.clone()) for k,t in current["w"].items()}
            opt = torch.optim.AdamW(params.values(), lr=lr, foreach=False)
            for k,t in params.items():
                t.grad = torch.zeros_like(t)
                opt.state[t] = dict(step=torch.tensor(float(step-1)), exp_avg=current["m"][k].clone(),
                                    exp_avg_sq=current["v"][k].clone())
            loss = ids.new_zeros((), dtype=torch.float32)
            for micro in range(args.accumulate):
                windows = []
                for j in range(args.batch):
                    g = torch.Generator().manual_seed(seed + offset + micro * args.batch + j)
                    start = torch.randint(len(ids)-window, (), generator=g).item()
                    windows.append(ids[start:start+window+1])
                x = torch.cat([features(piece[:-1]) for piece in windows])
                value, grads = differentiate(x, current["w"], torch.stack(windows)[:, 1:])
                loss += value.detach() / args.accumulate
                for k,t in params.items():
                    t.grad.add_(grads[k].detach(), alpha=1/args.accumulate)
            norm2 = sum(t.grad.square().sum() for t in params.values())
            dist.all_reduce(norm2)
            scale = (norm2.sqrt() + 1e-6).reciprocal().clamp(max=1.)
            for t in params.values():
                t.grad.mul_(scale)
            opt.step()
            return dict(step=step, w={k:t.detach() for k,t in params.items()},
                        m={k:opt.state[t]["exp_avg"] for k,t in params.items()},
                        v={k:opt.state[t]["exp_avg_sq"] for k,t in params.items()}), loss

        def sync():
            if args.cuda:
                torch.cuda.synchronize()

        def benchmark():
            # Warm up on a scratch state. Measure a separate window, without
            # validation, I/O or sampling. CUDA events time work on the stream.
            import copy
            warm, _ = update(copy.deepcopy(state), cursor)
            sync()
            if args.cuda:
                torch.cuda.reset_peak_memory_stats()
            original, spans = dist.all_reduce, []
            def stamp():
                if not args.cuda:
                    return time.perf_counter()
                event = torch.cuda.Event(enable_timing=True)
                event.record()
                return event
            def timed(*a, **kw):
                start = stamp()
                value = original(*a, **kw)
                spans.append((start, stamp()))
                return value
            dist.barrier()
            sync()
            start = time.perf_counter()
            dist.all_reduce = timed
            try:
                for i in range(args.steps):
                    warm, _ = update(warm, cursor + i * args.batch * args.accumulate)
                sync()
                elapsed = 1000 * (time.perf_counter() - start)
            finally:
                dist.all_reduce = original
            comm = sum(a.elapsed_time(b) if args.cuda else 1000*(b-a) for a,b in spans)
            memory = torch.cuda.max_memory_allocated() if args.cuda else sum(
                t.numel()*t.element_size() for k in ("w","m","v") for t in warm[k].values())
            n = args.steps * args.batch * args.accumulate * (args.window or len(ids)-1)
            slow, rate, share, size, efficiency = profile(n, elapsed, comm, memory, args.baseline or 1.)
            if not rank:
                metric = "peak CUDA allocation" if args.cuda else "persistent tensor bytes"
                print(f"Profile {world} ranks: {rate:.2f} tokens/s, slowest rank {slow}, {share:.1f}% in reductions, {metric} {size}")
                if args.baseline:
                    print(f"Efficiency {efficiency:.2f}%")
        if args.profile:
            benchmark()
        if args.checkpoints and not rank:
            args.checkpoints.mkdir(parents=True, exist_ok=False)
        losses, validation = [], []
        for _ in range(args.steps):
            state, value = update(state, cursor)
            cursor += args.batch*args.accumulate
            losses.append(value.item())
            score = validation_loss(held, state).item()
            if not math.isfinite(score):
                raise ValueError("Nonfinite validation loss")
            validation.append(score)
            best, stale = (score, 0) if score < best else (best, stale+1)
            step = state["step"]
            if args.checkpoints and step % args.every == 0:
                folder = args.checkpoints / f"step-{step}"
                save_files(folder, args.fail_at == step)
                if rank == 0:
                    commit(folder, dict(world=world, step=step, cursor=cursor, validation=score,
                                        seed=seed, stale=stale, best_loss=best, config=config))
                dist.barrier()
            if args.patience and stale >= args.patience:
                if not rank:
                    print("Early stopping at", step)
                break

        # Sample only after the measured training window. Rank zero draws
        # from normalized class probabilities and shares each decision.
        seq = prompt.clone()
        rng = torch.Generator().manual_seed(seed + state["step"])
        with torch.no_grad():
            for _ in range(args.length):
                row = block(features(seq[-12:]), state["w"])[2][0,-1].contiguous()
                scores = row.new_empty(row.numel()*world)
                dist.all_gather_into_tensor(scores, row)
                token = seq.new_empty(1)
                if not rank:
                    if args.temperature:
                        probs = torch.softmax(scores.cpu() / args.temperature, 0)
                        token.copy_(torch.multinomial(probs, 1, generator=rng))
                    else:
                        token[0] = scores.argmax()
                dist.broadcast(token, 0)
                seq = torch.cat([seq, token])
        if rank == 0:
            print("Training loss:", " ".join(f"{v:.4f}" for v in losses))
            print("Validation loss (after update):", " ".join(f"{v:.4f}" for v in validation))
            print(f"Validation perplexity: {math.exp(min(700.,score)):.3f}")
            print("Sample:", "".join(alphabet[i] for i in seq.tolist()))
            print(f"Step {state['step']} on {world} ranks")
        if getattr(args, "save", None):
            save_files(args.save)
            if rank == 0:
                print("Saved", args.save)
    finally:
        dist.destroy_process_group()


if __name__ == "__main__":
    _run_project()
