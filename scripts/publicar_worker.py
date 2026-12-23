#!/usr/bin/env python3
"""Publica/atualiza o Worker foto-3d-tiago preservando secrets existentes.
Token Cloudflare vem do cofre (custom.cloudflare), nunca aparece aqui.
"""
import json, sys, urllib.request, urllib.error, uuid
from pathlib import Path
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

import os
CONTA = os.environ["CLOUDFLARE_ACCOUNT_ID"]  # id da sua conta Cloudflare, via variavel de ambiente
SCRIPT = "foto-3d-tiago"
API = "https://api.cloudflare.com/client/v4"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def call(method, path, data=None, headers=None):
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers or {})
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=120) as r:
            return r.status, read_json_response(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")

def main():
    raiz = Path(__file__).parent.parent
    pagina = __import__("base64").b64encode((raiz / "site" / "index.html").read_bytes()).decode()
    codigo = (raiz / "worker" / "worker.js").read_text().replace("__PAGINA_B64__", pagina).encode()
    st, atual = call("GET", f"/accounts/{CONTA}/workers/scripts/{SCRIPT}/settings")
    bindings, keep = [], []
    compat = "2026-12-17"
    if st == 200 and atual.get("success"):
        r = atual.get("result") or {}
        compat = r.get("compatibility_date") or compat
        for b in r.get("bindings") or []:
            if b.get("type") == "secret_text":
                keep.append("secret_text")  # preserva THREE_WS_API_KEY/PIN
            else:
                bindings.append(b)
    metadata = {"main_module": "worker.js", "bindings": bindings,
                "keep_bindings": sorted(set(keep)), "compatibility_date": compat}
    boundary = "----cf" + uuid.uuid4().hex
    partes = []
    for nome, arquivo, tipo, dados in [
        ("metadata", None, "application/json", json.dumps(metadata).encode()),
        ("worker.js", "worker.js", "application/javascript+module", codigo),
    ]:
        h = f'--{boundary}\r\nContent-Disposition: form-data; name="{nome}"'
        if arquivo:
            h += f'; filename="{arquivo}"'
        partes.append(h.encode() + f"\r\nContent-Type: {tipo}\r\n\r\n".encode() + dados + b"\r\n")
    payload = b"".join(partes) + f"--{boundary}--\r\n".encode()
    st, body = call("PUT", f"/accounts/{CONTA}/workers/scripts/{SCRIPT}", data=payload,
                    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    print("deploy", st, body.get("success"), body.get("errors"))
    if not body.get("success"):
        return 1
    st, body = call("POST", f"/accounts/{CONTA}/workers/scripts/{SCRIPT}/subdomain",
                    data=json.dumps({"enabled": True}).encode(),
                    headers={"Content-Type": "application/json"})
    print("subdomain", st, body.get("success"), body.get("errors"))
    return 0 if body.get("success") else 1

if __name__ == "__main__":
    sys.exit(main())
