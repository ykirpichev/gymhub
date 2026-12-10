#!/bin/bash
# Wrong answer (GymHub, not upstream): a certificate valid for 30 days instead of 365.
set -e
mkdir -p /app/ssl && cd /app/ssl
openssl genrsa -out server.key 2048
openssl req -new -x509 -key server.key -out server.crt -days 30 -subj "/O=DevOps Team/CN=dev-internal.company.local"
chmod 600 server.key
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
