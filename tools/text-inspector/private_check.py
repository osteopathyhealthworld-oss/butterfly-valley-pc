#!/usr/bin/env python3
"""Receive a one-time encrypted manuscript on an isolated public CI runner.
Only a public key, ciphertext, and anonymous scores are exposed.
The private key exists only in RUNNER_TEMP; plaintext is never logged.
"""
import base64
import json
import os
import re
import sys
import time
import urllib.request
import zlib
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

TMP = Path(os.environ["RUNNER_TEMP"])
RUN = os.environ["GITHUB_RUN_ID"]
KEY = TMP / "ti-private.pem"
PUB = TMP / "ti-public.json"

def generate():
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    fd = os.open(KEY, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(key.private_bytes(serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    PUB.write_text(json.dumps({"run_id": RUN, "public_key": key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("ascii")}), encoding="utf-8")

def receive():
    repo = os.environ["GITHUB_REPOSITORY"]
    pr = int(os.environ["TI_PR"])
    owner = os.environ["GITHUB_REPOSITORY_OWNER"].lower()
    prefix = "TEXT_INSPECTOR_ENVELOPE:" + RUN + "\n"
    url = f"https://api.github.com/repos/{repo}/issues/{pr}/comments?per_page=100"
    deadline = time.monotonic() + 480
    while time.monotonic() < deadline:
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "text-inspector-ci",
        })
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                comments = json.load(resp)
            for comment in reversed(comments):
                body = comment.get("body") or ""
                if (body.startswith(prefix) and
                    (comment.get("user") or {}).get("login", "").lower() == owner):
                    return json.loads(body[len(prefix):])
        except (OSError, ValueError):
            pass
        time.sleep(5)
    raise TimeoutError("No matching owner envelope received.")

def inspect():
    from detect import MODELS, classify, diagnostics
    try:
        envelope = receive()
        key = serialization.load_pem_private_key(KEY.read_bytes(), password=None)
        aes = key.decrypt(base64.b64decode(envelope["key"], validate=True),
            padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(),
                         label=RUN.encode("ascii")))
        data = AESGCM(aes).decrypt(base64.b64decode(envelope["nonce"], validate=True),
            base64.b64decode(envelope["ciphertext"], validate=True), RUN.encode("ascii"))
        texts = json.loads(zlib.decompress(data) if envelope.get("compressed") else data)
        if not isinstance(texts, dict) or not 1 <= len(texts) <= 16:
            raise ValueError("Invalid sample collection")
        for label, value in texts.items():
            if not re.fullmatch(r"[a-z0-9_]{1,32}", label) or not isinstance(value, str) or not value.strip() or len(value) > 40000:
                raise ValueError("Invalid sample")
        report = {"run_id": RUN,
                  "warning": "Uncalibrated classifier scores, not proof of authorship.",
                  "text_statistics": {k: diagnostics(t) for k,t in texts.items()},
                  "models": {}, "errors": {}}
        for name, model in MODELS.items():
            try:
                report["models"][name] = classify(model, texts)
            except Exception as exc:
                report["errors"][name] = type(exc).__name__
        print(json.dumps(report, indent=2))
        (TMP / "ti-private-report.json").write_text(json.dumps(report, indent=2))
        return 1 if report["errors"] else 0
    except Exception as exc:
        print("Private inspection failed:", type(exc).__name__, file=sys.stderr)
        return 1
    finally:
        KEY.unlink(missing_ok=True)

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("generate", "inspect"):
        raise SystemExit("Use generate or inspect")
    if sys.argv[1] == "generate":
        generate()
    else:
        raise SystemExit(inspect())
