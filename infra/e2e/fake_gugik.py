"""Podstawione ULDK i UUG do testów E2E, oparte na nagranych odpowiedziach."""

import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

RECORDINGS = Path(sys.argv[1])
ZAGORZ, SANOK = "uldk_zagorz.txt", "uldk_sanok.txt"
RESPONSES = {
    ("GetParcelById", "181707_4.0003.278/2"): ZAGORZ,
    ("GetParcelById", "181701_1.0001.1473"): SANOK,
    ("GetParcelByIdOrNr", "Zagórz 278/2"): "uldk_zagorz_search.txt",
    ("GetParcelByIdOrNr", "Nowa Wieś 10"): "uldk_many.txt",
    # Błąd wysłany z kodem 200, tak jak w prawdziwej usłudze.
    ("GetParcelById", "181701_1.0001.500"): "uldk_bad_request.txt",
    ("GetAddress", "Sanok, Rynek 1"): "uug_address.json",
    ("GetAddress", "Zagórz"): "uug_city.json",
}
DEFAULTS = {"GetParcelByXY": SANOK, "GetAddress": "uug_none.json"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        query = {key: values[0] for key, values in parse_qs(urlparse(self.path).query).items()}
        request = query.get("request", "")
        text = query.get("id") or query.get("address") or ""
        name = RESPONSES.get((request, text)) or DEFAULTS.get(request, "uldk_not_found.txt")
        body = (RECORDINGS / name).read_bytes()
        self.send_response(200)
        self.send_header("content-type", "text/plain; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()  # noqa: S104
