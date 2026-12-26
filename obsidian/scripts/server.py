#!/usr/bin/env python3
"""server.py - shows secondbrain/mapa.html on the private website, after the password. Python 3.10+, nothing to install.

It listens only on this computer, http://127.0.0.1:8765; Cloudflare Tunnel brings the visitors there. setup.py --web lets it start
with Windows, without a window. A second one ends at once, because the port is taken.
It only reads: the page, and exactly the pictures that the page names. An address from the internet is only looked up in that list
and never becomes a path, so nothing else in the vault can be reached.
The password is "heslo" in ~/.secondbrain.json, or, until he sets one, made from "klic", see password(). He sets his own with
    python secondbrain/scripts/server.py --heslo
It works at once and signs out every browser. A wrong password costs a second and visitors wait in LINES lines by their address, so
nobody tries many of them and one who does blocks only his own line.
"""
import getpass
import gzip
import hashlib
import hmac
import http.client
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode

sys.dont_write_bytecode = True
import brain  # noqa: E402

TYPES = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
         ".webp": "image/webp", ".avif": "image/avif", ".bmp": "image/bmp"}
LINES = 16
FRAME = """<!doctype html><html lang="cs"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Second brain</title><style>body{background:#16171a;color:#ddd;font:18px system-ui;display:grid;place-content:center;min-height:90vh;gap:12px;padding:0 16px}
input,button{font:inherit;padding:10px;border-radius:6px;border:1px solid #555;background:#222;color:#eee;box-sizing:border-box;width:100%%;margin-top:10px}</style>%s</html>"""
LOGIN = """<form method="post" action="/"><label>%s
<input type="password" name="heslo" autocomplete="current-password" autofocus required></label><button>Otevřít mapu</button></form>
<small>Nevíš heslo? Na svém notebooku ve složce vaultu spusť: python secondbrain/scripts/server.py --heslo</small>
<script>if (location.hash.length > 1) { document.forms[0].heslo.value = decodeURIComponent(location.hash.slice(1)); history.replaceState(null, "", "/"); document.forms[0].submit(); }</script>"""


def digest(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def password(web):
    return web["heslo"] or digest(f"heslo {web['klic']}")[:24]


def cookie(web):
    """Changes with the key and with the password, so an old one stops working."""
    return digest(f"cookie {web['klic']}{web['heslo']}")


def link(web):
    """The address that signs in by itself; what is after # never leaves the browser."""
    return f"{web['adresa']}/#{quote(password(web), safe='')}\n"


def same(a, b):
    return hmac.compare_digest(digest(a), digest(b))


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"       # on Windows it would let two of them share the port
    wrong_costs = 1                             # seconds
    loaded = (None, b"", frozenset())           # (time and size of mapa.html, gzip of it, paths of its pictures in the vault)

    def __init__(self, port, base):
        self.base = base                        # the folder secondbrain/
        self.lines = [threading.Lock() for _ in range(LINES)]
        super().__init__(("127.0.0.1", port), Handler)

    def page(self):
        file = self.base / "mapa.html"
        stamp = (file.stat().st_mtime_ns, file.stat().st_size)
        if self.loaded[0] != stamp:
            data = file.read_bytes()
            inside = json.loads(re.search(rb'id="vaultData">(.*?)</script>', data, re.S)[1])
            names = {unquote(url)[3:] for url in inside["obrazky"].values() if url.startswith("../")}
            self.loaded = stamp, gzip.compress(data), frozenset(
                n for n in names if Path(n).suffix.lower() in TYPES and not re.search(r"^/|[\\:]|(^|/)\.\.(/|$)", n))      # only in the vault
        return self.loaded

    def handle_error(self, request, client_address):
        pass                                    # a visitor who went away; without a window there is nowhere to write


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "second-brain", "", 30

    def log_message(self, *args):
        pass

    def answer(self, status, data=b"", kind="text/html; charset=utf-8", **more):
        headers = {"Content-Type": kind, "Content-Length": len(data), "Cache-Control": "no-store, no-transform", "Referrer-Policy": "no-referrer",
                   "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex, nofollow"}
        self.send_response(status)
        for name, value in {**headers, **{name.replace("_", "-"): value for name, value in more.items()}}.items():
            self.send_header(name, str(value))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def say(self, status, text):
        self.answer(status, (FRAME % text).encode())

    def web(self):
        """Read every time, so a new key or password works at once and the old one stops."""
        try:
            web = brain.web_settings()
        except brain.Stop:
            web = None
        if not web:
            self.say(500, "Web není nastavený. Spusť setup.py s --web.")
        return web

    def do_POST(self):
        web, length = self.web(), self.headers.get("Content-Length", "")
        if not web:
            return
        if not re.fullmatch(r"\d{1,4}", length, re.A):
            return self.say(400, "Tohle není heslo.")
        typed = parse_qs(self.rfile.read(int(length)).decode("utf-8", "replace")).get("heslo", [""])[0]
        line = self.server.lines[int(digest(self.headers.get("CF-Connecting-IP", "")), 16) % LINES]     # Cloudflare always sets it itself
        if not line.acquire(timeout=10):
            return self.say(503, LOGIN % "Teď to zkouší moc lidí, zkus to za chvíli")
        try:
            right = same(typed.strip(), password(web))
            if not right:
                time.sleep(self.server.wrong_costs)
        finally:
            line.release()
        if not right:
            return self.say(401, LOGIN % "Heslo nesedí, zkus to znovu")
        self.answer(303, Location="/", Set_Cookie=f"mapa={cookie(web)}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax")

    def do_GET(self):
        web = self.web()
        if not web:
            return
        sent = re.search(r"(?:^|;\s*)mapa=([^;]*)", self.headers.get("Cookie", ""))
        if not same(sent[1] if sent else "", cookie(web)):
            return self.say(401, LOGIN % "Heslo k mapě")
        try:
            _, page, pictures = self.server.page()
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return self.say(404, "Mapa tu ještě není. Spusť /ingest.")
        name = unquote(self.path.split("?")[0])[1:]
        if not name:
            return self.answer(200, page, Content_Encoding="gzip")
        if name not in pictures:
            return self.say(404, "Tady nic není.")
        file = brain.full(self.server.base.parent / name)
        try:
            stat = file.stat()
            tag = f'"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
            known = tag in self.headers.get("If-None-Match", "")
            data = b"" if known else file.read_bytes()
        except OSError:
            return self.say(404, "Obrázek tu není.")
        # private: Cloudflare must never keep a picture, it would give it away without the password
        self.answer(304 if known else 200, data, TYPES[file.suffix.lower()], ETag=tag, Cache_Control="private, no-cache",
                    Content_Security_Policy="sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:")

    do_HEAD = do_GET


def accepted(port, typed):
    """Whether the running server.py takes the password; None when none runs. One from before an upgrade knows only the old password."""
    if not brain.web_runs(port):
        return None
    line = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        line.request("POST", "/", urlencode({"heslo": typed}))
        return line.getresponse().status == 303
    except (OSError, http.client.HTTPException):
        return False
    finally:
        line.close()


def set_password():
    """Asks for a new password in the terminal and saves it with the link. The person runs it, never an AI."""
    web = brain.web_settings()
    if not web:
        raise brain.Stop("Web ještě není zapnutý. Nejdřív spusť setup.py s --web, postup je v obsidian/web/README.md.")
    print(f"Nové heslo k mapě, aspoň {brain.SHORTEST} znaků. Při psaní se nic neukazuje, to je v pořádku.")
    new = getpass.getpass("Nové heslo: ").strip()
    if len(new) < brain.SHORTEST:
        raise brain.Stop(f"Heslo je moc krátké, chce to aspoň {brain.SHORTEST} znaků. Platí dál to staré.")
    if new.isdigit() or len(set(new)) < 6:
        raise brain.Stop("Tohle by někdo uhodl. Zkus třeba čtyři slova, která k sobě nepatří. Platí dál to staré.")
    if getpass.getpass("Ještě jednou: ").strip() != new:
        raise brain.Stop("Hesla nejsou stejná. Platí dál to staré.")
    file = Path(os.environ.get("SECONDBRAIN_WEB") or os.path.expanduser("~/.secondbrain.json"))
    data = {**json.loads(file.read_text(encoding="utf-8-sig")), "heslo": new}
    brain.put(file, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
    os.chmod(file, 0o600)
    code, works = 0, accepted(web["port"], new)
    if works:
        print(f"Hotovo, nové heslo platí hned. Přihlas se s ním v každém prohlížeči znovu na {web['adresa']}")
    elif works is None:
        print("Nové heslo je uložené, ale web teď neběží. Restartuj notebook a přihlas se do Windows, pak bude platit.")
    else:
        code = 1
        print("Nové heslo je uložené, ale ještě NEPLATÍ: běží stará verze webu a ta bere jen staré heslo. Restartuj notebook, pak začne platit.")
    try:
        target = file.with_name("secondbrain-odkaz.txt")
        brain.put(target, link({**web, "heslo": new}).encode())
        os.chmod(target, 0o600)
    except (OSError, brain.Stop) as e:
        code = 1
        print(f"Heslo se změnilo, jen odkaz v souboru secondbrain-odkaz.txt zůstal starý a nefunguje: {e}")
    return code


def main():
    if sys.argv[1:] == ["--heslo"]:
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
        try:
            return set_password()
        except (OSError, ValueError, EOFError, KeyboardInterrupt, brain.Stop) as e:
            print(f"Heslo se nezměnilo: {e}")
            return 1
    try:
        web = brain.web_settings()
        Server((web or {}).get("port", brain.PORT), Path(__file__).resolve().parents[1]).serve_forever()
    except (OSError, brain.Stop) as e:          # it runs already, or the key file is broken; finish says so too
        print(f"Web neběží: {e}")
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
