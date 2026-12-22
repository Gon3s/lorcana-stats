"""Capture des pages du site avec le CSV d'exemple déjà chargé.

Sert le dépôt sur un port local libre, enregistre le CSV dans le localStorage de la page, ouvre
le tableau de bord, puis prend une capture bureau et une mobile avec Chrome headless. Les
animations sont coupées pour que la capture montre l'état final.

Exemple : python3 scripts/capture_ui.py index.html decks.html --out /tmp/captures
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROMES = ("google-chrome", "chromium", "chromium-browser")
WIDTHS = {"bureau": 1280, "mobile": 390}
FULL_HEIGHT = {"bureau": 5000, "mobile": 9000}
SECTION_HEIGHT = 1000
PARALLEL = 4
TIMEOUT = 20

INJECTION = """
<style>*, *::before, *::after { animation: none !important; transition: none !important; }</style>
<script>
  const verifyCsv = %(csv)s, verifySection = %(section)s;
  // Chrome charge la page à 500 px au moins : sans ceci, les graphiques mobiles sont trop larges.
  document.documentElement.style.maxWidth = new URLSearchParams(location.search).get('largeur') + 'px';
  if (verifyCsv !== null) localStorage.setItem('inkwell_csv', verifyCsv);
  addEventListener('load', () => {
    if (verifyCsv !== null) document.getElementById('loadSavedBtn')?.click();
    if (verifySection === null) return;
    // Masquer ce qui précède la section plutôt que défiler : après un défilement, la capture est vide.
    setTimeout(() => {
      const title = [...document.querySelectorAll('h2, h3, .card-title')]
        .find(el => el.textContent.toLowerCase().includes(verifySection.toLowerCase()));
      if (!title) { console.error('Section introuvable : ' + verifySection); return; }
      for (let el = title; el !== document.body; el = el.parentElement) {
        for (let prev = el.previousElementSibling; prev; prev = prev.previousElementSibling) {
          prev.style.display = 'none';
        }
      }
    }, 1500);
  });
</script>
"""


def to_js(value: str | None) -> str:
    return json.dumps(value).replace("</", "<\\/")


class Handler(SimpleHTTPRequestHandler):
    """Fichiers du dépôt ; le HTML reçoit les données et la coupure des animations."""

    def __init__(self, *args, injection: str, **kwargs):
        self.injection = injection
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        page = Path(self.translate_path(self.path))
        if page.suffix != ".html" or not page.is_file():
            super().do_GET()
            return
        html = page.read_text(encoding="utf-8").replace("</head>", self.injection + "</head>", 1)
        body = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        """Silence : les erreurs utiles viennent de la console du navigateur."""


def capture(chrome: str, url: str, target: Path, size: tuple[int, int]) -> tuple[bool, list[str]]:
    target.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        command = [
            chrome,
            "--headless=new",
            "--no-first-run",
            "--hide-scrollbars",
            # Sans cette option, Chrome attend le trousseau de la session et peut ne jamais finir.
            "--password-store=basic",
            "--enable-logging=stderr",
            f"--user-data-dir={profile}",
            f"--window-size={size[0]},{size[1]}",
            "--virtual-time-budget=8000",
            f"--screenshot={target}",
            url,
        ]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=TIMEOUT,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, [f"délai de {TIMEOUT} s dépassé"]
    return target.is_file(), [line for line in result.stderr.splitlines() if "CONSOLE" in line]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("pages", nargs="+", help="fichiers HTML à capturer, ex. index.html")
    parser.add_argument("--out", type=Path, required=True, help="dossier des captures")
    parser.add_argument("--csv", type=Path, default=ROOT / "data" / "game-history.csv")
    parser.add_argument("--empty", action="store_true", help="sans données : écran d'import")
    parser.add_argument("--section", help="cadre sur la section dont le titre contient ce texte")
    args = parser.parse_args()

    missing = [page for page in args.pages if not (ROOT / page).is_file()]
    if missing:
        print(f"Page introuvable : {', '.join(missing)}", file=sys.stderr)
        return 1
    chrome = next((path for name in CHROMES if (path := shutil.which(name))), None)
    if chrome is None:
        print(f"Aucun navigateur trouvé parmi : {', '.join(CHROMES)}.", file=sys.stderr)
        return 1

    csv = None if args.empty else args.csv.read_text(encoding="utf-8")
    injection = INJECTION % {"csv": to_js(csv), "section": to_js(args.section)}
    args.out.mkdir(parents=True, exist_ok=True)
    handler = partial(Handler, directory=str(ROOT), injection=injection)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    suffix = f"-{args.section}" if args.section else "-vide" if args.empty else ""
    jobs = []
    for page in args.pages:
        name = re.sub(r"[^\w]+", "-", (Path(page).stem + suffix).lower()).strip("-")
        for label, width in WIDTHS.items():
            height = SECTION_HEIGHT if args.section or args.empty else FULL_HEIGHT[label]
            target = (args.out / f"{name}-{label}.png").resolve()
            url = f"http://127.0.0.1:{server.server_port}/{page}?largeur={width}"
            jobs.append((chrome, url, target, (width, height)))

    failed = False
    with ThreadPoolExecutor(max_workers=PARALLEL) as pool:
        results = pool.map(lambda job: capture(*job), jobs)
        for (_, url, target, _), (ok, console) in zip(jobs, results):
            print(target if ok else f"ÉCHEC {url} ({target.stem})")
            for line in console:
                print(f"  {line}", file=sys.stderr)
            failed = failed or not ok or bool(console)
    server.shutdown()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
