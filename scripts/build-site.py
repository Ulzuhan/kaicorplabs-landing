#!/usr/bin/env python3
"""Sincroniza navegación, pie, sitemap y hashes ?v= desde catalog.json."""
import argparse
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_landing import manifests, pages

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "/assets/site.css": "landing/assets/site.css",
    "/assets/theme.js": "landing/assets/theme.js",
    "/assets/nav.js": "landing/assets/nav.js",
    "/assets/nav.css": "landing/assets/nav.css",
    "/assets/session.js": "landing/assets/session.js",
    "/assets/arveil.css": "arveil/assets/arveil.css",
}
SWITCHER_RE = re.compile(r'<ul class="kc-switcher-list">\n.*?\n      </ul>', re.S)
FOOTER_SERVICES_RE = re.compile(r'<div>\n        <h3>(?:Services|Servicios|Dienste)</h3>\n        <ul>\n.*?\n        </ul>\n      </div>', re.S)
ASSET_VER_RE = re.compile(r'(/assets/(?:site\.css|theme\.js|nav\.js|nav\.css|session\.js|arveil\.css))\?v=[0-9a-f]{8}\b')
SITEMAP_LOC_RE = re.compile(r'<url><loc>([^<]+)</loc><lastmod>([^<]+)</lastmod></url>')

# Las páginas de landing/ que no llevan selector ni pie: la de error que nginx sirve cuando algo
# falla, que no debe depender de nada más. Todas las demás tienen que llevar los dos bloques,
# exactamente una vez y con la forma que este script reescribe.
SIN_CROMO = {"landing/50x.html"}


class PaginaNoEncaja(ValueError):
    """Una página no tiene la forma que el generador espera: se para en vez de saltársela."""

    def __init__(self, errores):
        self.errores = errores
        super().__init__("\n".join(errores))


def load_catalog(root=ROOT):
    data = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not isinstance(data.get("services"), list):
        raise ValueError("catalog.json inválido")
    return data


def asset_hashes(root=ROOT):
    out = {}
    for url, rel in ASSETS.items():
        path = root / rel
        if not path.is_file():
            raise FileNotFoundError(f"Falta asset {rel}")
        out[url] = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
    return out


def git_lastmod(root, rel_path):
    try:
        status = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--", rel_path],
            capture_output=True, text=True, check=False,
        )
        if status.returncode == 0 and status.stdout.strip():
            return datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        log = subprocess.run(
            ["git", "-C", str(root), "log", "-1", "--format=%cs", "--", rel_path],
            capture_output=True, text=True, check=False,
        )
        if log.returncode == 0 and log.stdout.strip():
            return log.stdout.strip()
    except OSError:
        pass
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def sync_sitemap(root, sitemap_path, write, modified=()):
    """Preserve dates on no-op builds, including shallow CI checkouts."""
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    existing = sitemap_path.read_text(encoding="utf-8")
    by_loc = dict(SITEMAP_LOC_RE.findall(existing))
    expected_entries = []
    for page in sorted((root / "landing").rglob("index.html")):
        rel = page.relative_to(root / "landing")
        url_path = "/" if str(rel) == "index.html" else "/" + rel.parent.as_posix() + "/"
        loc = f"https://kaicorplabs.com{url_path}"
        name = page.relative_to(root).as_posix()
        lastmod = by_loc.get(loc)
        if name in modified:
            lastmod = today
        elif not lastmod:
            lastmod = git_lastmod(root, name)
        else:
            try:
                date = datetime.date.fromisoformat(lastmod)
                if lastmod != date.isoformat() or lastmod > today:
                    raise ValueError
            except ValueError:
                lastmod = git_lastmod(root, name)
        expected_entries.append((loc, lastmod))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod in expected_entries:
        lines.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod}</lastmod></url>")
    lines.append("</urlset>")
    rendered = "\n".join(lines) + "\n"
    if rendered != existing:
        if write:
            sitemap_path.write_text(rendered, encoding="utf-8")
        return [sitemap_path.relative_to(root).as_posix()]
    return []


def encaje_landing(rel, text):
    """Los errores de forma de una página de landing/: vacío si el generador puede reescribirla."""
    if rel in SIN_CROMO:
        if "kc-switcher" in text or "<h3>Services</h3>" in text:
            return [f"{rel}: está en SIN_CROMO pero lleva selector o pie; quítala de la lista"]
        return []
    errores = []
    lang = rel.split("/")[1]
    services = {"es": "Servicios", "de": "Dienste"}.get(lang, "Services")
    if f"<h3>{services}</h3>" not in text:
        errores.append(f"{rel}: la lista de servicios del pie no encaja (idioma)")
    for nombre, regex in (("el selector de apps", SWITCHER_RE), ("la lista de servicios del pie", FOOTER_SERVICES_RE)):
        n = len(regex.findall(text))
        if n != 1:
            errores.append(f"{rel}: {nombre} no encaja ({n} bloques con la forma esperada; hace falta 1)")
    return errores


def sync(root=ROOT, *, write=False):
    catalog = load_catalog(root)
    hashes = asset_hashes(root)
    rendered = dict(pages(root, catalog))
    pendientes = []
    modified = set()
    errores = []

    for base in ("landing", "arveil"):
        base_dir = root / base
        if not base_dir.is_dir():
            continue
        for page in sorted(base_dir.rglob("*.html")):
            rel = page.relative_to(root).as_posix()
            original = page.read_text(encoding="utf-8")
            updated = original
            if base == "landing":
                fallos = encaje_landing(rel, original)
                if fallos:
                    errores.extend(fallos)
                    continue
                if rel not in SIN_CROMO:
                    if rel not in rendered:
                        errores.append(f"{rel}: no hay plantilla para esta página")
                        continue
                    updated = rendered.pop(rel)
                    errores.extend(encaje_landing(rel, updated))
            updated = ASSET_VER_RE.sub(lambda m: f"{m.group(1)}?v={hashes[m.group(1)]}", updated)
            if updated != original:
                # Cache-key churn in shared CSS or scripts isn't a page revision.
                if ASSET_VER_RE.sub(r"\1", original) != ASSET_VER_RE.sub(r"\1", updated):
                    modified.add(rel)
                pendientes.append((page, rel, updated))

    for rel, page_text in rendered.items():
        errores.extend(encaje_landing(rel, page_text))
        updated = ASSET_VER_RE.sub(lambda m: f"{m.group(1)}?v={hashes[m.group(1)]}", page_text)
        modified.add(rel)
        pendientes.append((root / rel, rel, updated))

    for rel, updated in manifests(root, catalog):
        page = root / rel
        if not page.exists() or page.read_text(encoding="utf-8") != updated:
            pendientes.append((page, rel, updated))

    # Nada se escribe si una sola página no encaja: o se regenera todo o no se toca nada.
    if errores:
        raise PaginaNoEncaja(errores)
    changed = []
    for page, rel, updated in pendientes:
        if write:
            page.parent.mkdir(exist_ok=True, parents=True)
            page.write_text(updated, encoding="utf-8")
        changed.append(rel)

    sitemap_path = root / "landing" / "sitemap.xml"
    if sitemap_path.is_file():
        changed.extend(sync_sitemap(root, sitemap_path, write, modified))
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        changed = sync(ROOT, write=args.write)
    except PaginaNoEncaja as exc:
        for error in exc.errores:
            print(f"BUILD_SITE_FAIL {error}", file=sys.stderr)
        return 2
    if args.check and changed:
        for path in changed:
            print(f"BUILD_SITE_DRIFT {path}", file=sys.stderr)
        return 1
    print("BUILD_SITE_OK" if not changed else "BUILD_SITE_UPDATED " + ",".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
