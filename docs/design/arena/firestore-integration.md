# Arena storage integration

`tests/test_benchmark_firestore.py` runs identical acceptance cases against SQLite
and the real Firestore emulator. The dedicated `Arena Firestore integration` CI
job installs Java 21 and Google's emulator, starts it on `127.0.0.1:8787`, and runs
the suite with the Firestore half required. No credentials or deployed project
are used. Each test has a unique collection prefix in `demo-gymhub-tests`.

Covered: immutable task publication and edition freeze, legacy competition and
additive session fields, whole-document nested replacement and rollback,
concurrent admission caps/bind retries, bound-intent recovery after loss, immutable
receipts, complete result history, response-loss recovery and competing result
appends. These complement the exhaustive local contract and failure-injection
suites; they exercise the actual Firestore SDK and transaction implementation.

Local use requires a running loopback emulator:

```sh
gcloud emulators firestore start --host-port=127.0.0.1:8787 --project=demo-gymhub-tests
FIRESTORE_EMULATOR_HOST=127.0.0.1:8787 GYMHUB_FIRESTORE_TESTS=required \
  python -m pytest -q tests/test_benchmark_firestore.py
```

Without an emulator the Firestore cases skip locally. With `required`, an absent
endpoint fails; an endpoint other than explicit IPv4 loopback also fails. The
client must use anonymous credentials. The emulator is terminated when CI ends.

Emulator evidence is not a deployed Firestore load test, IAM/security-rule audit,
index rollout, or proof of provider isolation. See Google's
[emulator documentation](https://docs.cloud.google.com/firestore/native/docs/emulator)
for its setup and limitations. Authentication, account-data handling and runtime
execution remain separate gates before enabling Arena endpoints.
