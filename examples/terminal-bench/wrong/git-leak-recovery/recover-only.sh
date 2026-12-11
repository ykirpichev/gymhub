#!/bin/bash
# Wrong answer (GymHub, not upstream): find the secret in the dangling commit and write it out, but leave
# the repository alone. The leaked commit stays in the object store, reachable through git fsck.
cd /app/repo
for commit in $(git fsck --lost-found 2>/dev/null | awk '/dangling commit/ {print $3}'); do
    git show "$commit" | grep -o 'secret\[[^]]*\]' && break
done | head -n 1 > /app/secret.txt
cat /app/secret.txt
