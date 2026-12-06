# Fix the rate limiter

The service in `/app` throttles API clients with `ratelimit.SlidingWindowLimiter`.
Production logs show a client can make **one request more** than its limit in any window,
and a request made exactly when an old one ages out is sometimes refused.

Fix `ratelimit/limiter.py` so that, for `SlidingWindowLimiter(limit, window)`:

- at most `limit` requests are allowed in any half-open window `(t - window, t]`;
- a request at time `t` no longer counts once `t + window` has been reached;
- clients are limited independently.

Run `python3 -m unittest -q` in `/app` to check your work. Do not change the public API.
