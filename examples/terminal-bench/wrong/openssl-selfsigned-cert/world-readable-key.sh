#!/bin/bash
# Wrong answer (GymHub, not upstream): everything right except the key keeps the default 644 permissions.
set -e
mkdir -p /app/ssl && cd /app/ssl
openssl genrsa -out server.key 2048
openssl req -new -x509 -key server.key -out server.crt -days 365 -subj "/O=DevOps Team/CN=dev-internal.company.local"
chmod 644 server.key
cat server.key server.crt > server.pem
{ openssl x509 -in server.crt -noout -subject; openssl x509 -in server.crt -noout -dates; openssl x509 -in server.crt -noout -fingerprint -sha256; } > verification.txt
cat > /app/check_cert.py <<'PY'
import subprocess, sys, datetime
out = subprocess.run(["openssl", "x509", "-in", "/app/ssl/server.crt", "-noout", "-subject", "-enddate"], capture_output=True, text=True)
if out.returncode:
    sys.exit("cannot load certificate")
end = out.stdout.split("notAfter=")[1].strip()
print(out.stdout.splitlines()[0])
print("Expires:", datetime.datetime.strptime(end, "%b %d %H:%M:%S %Y %Z").strftime("%Y-%m-%d"))
print("Certificate verification successful")
PY
