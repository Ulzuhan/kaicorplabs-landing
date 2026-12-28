"""Pruebas de build-site.py, check-assets.py y guardas en session.js."""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD_SITE = ROOT / "scripts" / "build-site.py"
CHECK_ASSETS = ROOT / "scripts" / "check-assets.py"


def load_build_site():
    spec = importlib.util.spec_from_file_location("build_site", BUILD_SITE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class BuildSiteTests(unittest.TestCase):
    def test_repo_in_sync(self):
        res = subprocess.run([sys.executable, str(BUILD_SITE), "--check"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr)
        assets = subprocess.run([sys.executable, str(CHECK_ASSETS)], capture_output=True, text=True, check=False)
        self.assertEqual(assets.returncode, 0, assets.stderr)

    def test_detects_drift_and_updates_when_run_with_write(self):
        mod = load_build_site()
        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            shutil.copytree(ROOT / "content", troot / "content")
            shutil.copy2(ROOT / "catalog.json", troot / "catalog.json")
            shutil.copytree(ROOT / "landing", troot / "landing")
            shutil.copytree(ROOT / "arveil", troot / "arveil")
            page = troot / "landing" / "index.html"
            page.write_text(
                page.read_text(encoding="utf-8").replace("TabUp", "StaleTool"),
                encoding="utf-8",
            )
            drifted = mod.sync(troot, write=False)
            self.assertIn("landing/index.html", drifted)
            mod.sync(troot, write=True)
            self.assertEqual(mod.sync(troot, write=False), [])

    def test_sitemap_only_dates_content_changes(self):
        mod = load_build_site()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy2(ROOT / 'catalog.json', root / 'catalog.json')
            for name in ('content', 'landing', 'arveil'):
                shutil.copytree(ROOT / name, root / name)
            landing = root / 'landing'
            sitemap = landing / 'sitemap.xml'
            before = sitemap.read_text()
            old = '2001-02-03'
            for _, date in mod.SITEMAP_LOC_RE.findall(before):
                before = before.replace(date, old)
            sitemap.write_text(before)
            self.assertEqual(mod.sync(root, write=True), [])
            # Changing a shared CSS cache key does not modify page content.
            css = landing / 'assets' / 'site.css'
            css.write_bytes(css.read_bytes() + b'\n')
            self.assertIn('landing/index.html', mod.sync(root, write=True))
            self.assertEqual(sitemap.read_text(), before)
            # Editing a single translation changes precisely one lastmod.
            copy = root / 'content' / 'fr.json'
            data = json.loads(copy.read_text())
            data['meta.about'] += ' Libre.'
            copy.write_text(json.dumps(data, ensure_ascii=False))
            self.assertIn('landing/sitemap.xml', mod.sync(root, write=False))
            self.assertEqual(sitemap.read_text(), before)
            mod.sync(root, write=True)
            dates = dict(mod.SITEMAP_LOC_RE.findall(sitemap.read_text()))
            self.assertEqual([k for k, v in dates.items() if v != old],
                             ['https://kaicorplabs.com/fr/about/'])
            self.assertEqual(mod.sync(root, write=False), [])
            # Corrupt dates should fail a check but only a write can repair them.
            invalid = sitemap.read_text().replace(old, '3000-02-12', 1).replace(old, '2026-02-30', 1)
            sitemap.write_text(invalid)
            self.assertEqual(mod.sync(root, write=False), ['landing/sitemap.xml'])
            self.assertEqual(sitemap.read_text(), invalid)
            mod.sync(root, write=True)
            self.assertEqual(mod.sync(root, write=False), [])

    def test_session_js_guards_present(self):
        js = (ROOT / "landing" / "assets" / "session.js").read_text(encoding="utf-8")
        self.assertIn('e.key === "Escape"', js)
        self.assertIn('endsWith(".kaicorplabs.com")', js)

    def test_check_assets_rejects_unwrapped_mailto_and_missing_local_asset(self):
        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            shutil.copytree(ROOT / "landing", troot / "landing")
            shutil.copytree(ROOT / "arveil", troot / "arveil")
            shutil.copytree(ROOT / "tests", troot / "tests")
            (troot / "scripts").mkdir()
            checker = troot / "scripts" / "check-assets.py"
            checker.write_text(CHECK_ASSETS.read_text(encoding="utf-8"), encoding="utf-8")
            page = troot / "landing" / "about" / "index.html"
            page.write_text(
                page.read_text(encoding="utf-8") + '\n<a href="mailto:raw@example.com">x</a><img src="/assets/missing.png">',
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(checker)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            self.assertIn("mailto:", res.stderr)
            self.assertIn("missing referenced local asset", res.stderr)


def site_copy(tmp):
    """El sitio, el catálogo, la tabla de reglas y los dos scripts en un directorio temporal."""
    troot = Path(tmp)
    shutil.copytree(ROOT / "content", troot / "content")
    shutil.copy2(ROOT / "catalog.json", troot / "catalog.json")
    shutil.copytree(ROOT / "landing", troot / "landing")
    shutil.copytree(ROOT / "arveil", troot / "arveil")
    shutil.copytree(ROOT / "tests", troot / "tests")
    (troot / "scripts").mkdir()
    for script in (BUILD_SITE, CHECK_ASSETS, ROOT / "scripts/render_landing.py", ROOT / "scripts/header.html", ROOT / "scripts/commercial.py"):
        (troot / "scripts" / script.name).write_text(script.read_text(encoding="utf-8"), encoding="utf-8")
    return troot


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise AssertionError(f"{old!r} no está en {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def run(script, *args):
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, check=False)


class BuildSiteFitTests(unittest.TestCase):
    """build-site.py para en vez de saltarse una página que no encaja, y entonces no escribe nada."""

    def test_page_without_the_switcher_stops_the_build_and_writes_nothing(self):
        mod = load_build_site()
        with tempfile.TemporaryDirectory() as tmp:
            troot = site_copy(tmp)
            about = troot / "landing" / "about" / "index.html"
            edit(about, '<ul class="kc-switcher-list">', '<ul class="kc-switcher-list kc-otra">')
            index = troot / "landing" / "index.html"
            edit(index, "TabUp", "StaleTool")
            stale = index.read_text(encoding="utf-8")
            with self.assertRaises(mod.PaginaNoEncaja) as ctx:
                mod.sync(troot, write=True)
            self.assertIn("landing/about/index.html: el selector de apps no encaja", str(ctx.exception))
            self.assertEqual(index.read_text(encoding="utf-8"), stale)

    def test_footer_that_does_not_fit_fails_on_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            troot = site_copy(tmp)
            edit(troot / "landing" / "privacy" / "index.html", "<h3>Services</h3>", "<h3>Servicios</h3>")
            res = run(troot / "scripts" / "build-site.py", "--check")
            self.assertEqual(res.returncode, 2, res.stderr)
            self.assertIn("BUILD_SITE_FAIL landing/privacy/index.html: la lista de servicios del pie no encaja", res.stderr)

    def test_page_without_chrome_must_not_grow_one(self):
        mod = load_build_site()
        with tempfile.TemporaryDirectory() as tmp:
            troot = site_copy(tmp)
            edit(troot / "landing" / "50x.html", "</main>", '<nav class="kc-switcher"></nav></main>')
            with self.assertRaises(mod.PaginaNoEncaja) as ctx:
                mod.sync(troot, write=False)
            self.assertIn("landing/50x.html: está en SIN_CROMO", str(ctx.exception))

    def test_oneleft_icon_has_a_fresh_cache_key_on_both_sites(self):
        for site, folder in (("landing", "studio"), ("arveil", "kc")):
            sprite = f"/assets/{folder}/icons-v1.svg"
            data = (ROOT / site / sprite[1:]).read_bytes()
            self.assertIn(b'id="oneleft"', data)
            version = hashlib.sha256(data).hexdigest()[:8]
            for page in (ROOT / site).rglob("*.html"):
                html = page.read_text()
                if 'data-product="oneleft"' in html:
                    self.assertIn(f'{sprite}?v={version}#oneleft', html, page)
                    self.assertNotIn(sprite + '#oneleft', html, page)

    def test_every_catalog_service_reaches_switcher_and_footer(self):
        mod = load_build_site()
        catalog = mod.load_catalog(ROOT)
        index = (ROOT / "landing" / "index.html").read_text(encoding="utf-8")
        for service in catalog["services"]:
            link = service["url"] + (service["app_path"] + "?lang=en" if "app_path" in service else "")
            self.assertEqual(f'<li><a href="{link}" class="kc-switcher-link">' in index, service["in_switcher"])
            self.assertIn(f'<li><a class="link" href="{link}">{service["name"]}</a></li>', index)


    def test_status_is_public_even_when_the_dashboard_is_listed(self):
        for lang in ("en", "es", "fr", "de"):
            root = ROOT / "landing" / ("" if lang == "en" else lang)
            page = (root / "index.html").read_text()
            self.assertIn(f'href="https://status.kaicorplabs.com/app?lang={lang}" class="kc-switcher-link"', page)
            projects = (root / "projects/index.html").read_text()
            self.assertIn(f'class="textLink" href="https://status.kaicorplabs.com/app?lang={lang}"', projects)
            self.assertGreaterEqual(page.count(f'href="https://status.kaicorplabs.com/?lang={lang}"'), 2)


class LanguageTests(unittest.TestCase):
    def test_arveil_oneleft_native_appearance(self):
        for lang in ("en", "es", "fr", "de"):
            root = ROOT / "arveil" / ("" if lang == "en" else lang)
            for path in ("", "instalar", "privacidad") if lang == "es" else ("", "install", "privacy"):
                page = (root / path / "index.html").read_text(encoding="utf-8")
                menu = page.split('id="kc-app-switcher"', 1)[1].split("</nav>", 1)[0]
                self.assertEqual(menu.count("<li>"), 10)
                for mode in ("system", "light", "dark"):
                    expected = (f'href="https://oneleft.kaicorplabs.com/?lang={lang}&amp;kc_theme={mode}" '
                                f'class="kc-switcher-link" data-kn-for-theme="{mode}"')
                    self.assertEqual(menu.count(expected), 1, (lang, path, mode))
                    self.assertEqual(menu.count(expected.replace("oneleft.", "games.")), 1)

    def test_account_links_preserve_language_and_return_destination(self):
        account = "https://account.kaicorplabs.com"
        for lang in ("en", "es", "fr", "de"):
            prefix = "" if lang == "en" else "/" + lang
            page = (ROOT / f"landing{prefix}/account/index.html").read_text()
            back = quote(f"https://kaicorplabs.com{prefix}/", safe="")
            for path in ("/entrar", "/registro", "/recuperar", "/", "/cuenta"):
                suffix = f"&amp;next={back}" if path in ("/entrar", "/registro") else ""
                self.assertIn(f'href="{account}{path}?lang={lang}{suffix}"', page)

    def test_incomplete_locale_does_not_write_other_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = site_copy(tmp)
            path = root / "content" / "fr.json"
            copy = json.loads(path.read_text())
            del copy["home.info"]
            path.write_text(json.dumps(copy))
            original = root / "landing" / "index.html"
            edit(original, "TabUp", "StaleTool")
            with self.assertRaisesRegex(ValueError, "fr:.*home.info"):
                load_build_site().sync(root, write=True)
            self.assertIn("StaleTool", original.read_text())

    def test_translation_pages_have_reciprocal_links_and_local_navigation(self):
        catalog = load_build_site().load_catalog()
        paths = ["/", "/projects/", "/account/", "/workflows/", "/privacy/", "/about/", "/for-teams/"]
        paths.extend(f"/workflows/{case}/" for case in ("agency", "events", "business", "tech", "group"))
        paths.extend(s["project_path"] for s in catalog["services"])
        prefixes = {"en": "", "es": "/es", "fr": "/fr", "de": "/de"}
        for path in paths:
            for language, prefix in prefixes.items():
                target = prefix + path
                page = (ROOT / ("landing" + target + "index.html")).read_text()
                with self.subTest(target=target):
                    self.assertIn(f'<html lang="{language}">', page)
                    self.assertIn(f'rel="canonical" href="{catalog["base_url"]}{target}"', page)
                    self.assertIn(f'<a href="{prefix}/" class="kn-brand"', page)
                    self.assertNotIn("{name}", page)
                    for lang, other in prefixes.items():
                        self.assertIn(f'hreflang="{lang}" href="{other}{path}"', page)
                        self.assertIn(f'hreflang="{lang}" href="{catalog["base_url"]}{other}{path}"', page)
                    self.assertIn(f'hreflang="x-default" href="{catalog["base_url"]}{path}"', page)

    def test_home_and_catalog_contain_every_service_in_every_language(self):
        catalog = load_build_site().load_catalog()
        for prefix in ("", "es/", "fr/", "de/"):
            home = (ROOT / "landing" / prefix / "index.html").read_text()
            tools = (ROOT / "landing" / prefix / "projects/index.html").read_text()
            for service in catalog["services"]:
                link = f'href="/{prefix}{service["project_path"][1:]}"'
                self.assertIn(link, home)
                self.assertIn(link, tools)
            account = (ROOT / "landing" / prefix / "account/index.html").read_text()
            for html in (home, account):
                self.assertEqual(html.count('/assets/studio/k-ribbon-v1.svg'), 1)
                self.assertNotIn('class="layers"', html)
                self.assertNotIn('class="crosses"', html)
                self.assertNotRegex(html, r'/assets/studio/k-(front|middle|back)-')


    def test_directory_and_trip_preview_load_the_visible_theme(self):
        for prefix in ("", "es/", "fr/", "de/"):
            for suffix in ("", "trippanel/"):
                path = ROOT / "landing" / prefix / "projects" / suffix / "index.html"
                with self.subTest(page=path.relative_to(ROOT)):
                    html = path.read_text()
                    self.assertIn('href="/assets/showcase/preview-v1.css"', html)
                    previews = [img.partition(">")[0] for img in html.split("<img ")[1:]
                                if 'src="/assets/showcase/trippanel-' in img.partition(">")[0]]
                    self.assertEqual(len(previews), 2)
                    for img in previews:
                        self.assertIn('loading="lazy"', img)
                        self.assertIn('fetchpriority="high"', img)
                        self.assertIn('width="1440" height="966"', img)

    def test_showcase_images_and_entry_points_are_localized(self):
        products = ("trippanel", "docdrop", "qr-forge", "secretdrop", "linkup", "pixelforge", "tabup", "statusdrop", "oneleft")
        for lang in ("en", "es", "fr", "de"):
            prefix = "" if lang == "en" else lang + "/"
            base = ROOT / "landing" / prefix / "projects"
            page = (base / "index.html").read_text()
            self.assertEqual(page.count('data-category="'), len(products))
            for key in ("tools", *products):
                html = page if key == "tools" else (base / key / "index.html").read_text()
                card = f"assets/showcase/social-{key}-{lang}-v2.jpg"
                with self.subTest(language=lang, page=key):
                    self.assertTrue((ROOT / "landing" / card).is_file())
                    self.assertIn(f'property="og:image" content="https://kaicorplabs.com/{card}"', html)
                    self.assertIn('class="magnify"', html)
                    self.assertNotIn('/assets/shots/', html)
                    self.assertNotIn('localhost', html)
                    if key == "tools":
                        continue
                    self.assertIn(f'href="/{prefix}projects/{key}/"', page)
                    self.assertIn(f'aria-controls="feature-{key}"', page)
                    self.assertIn(f'id="feature-{key}"', page)
                    self.assertIn(f'class="product-story {key}"', html)
                    self.assertEqual(html.count('class="capture capture-'), 2)
                    if key != "trippanel":
                        self.assertIn('href="#install"', html)
                    for theme in ("light", "dark"):
                        src = f"assets/showcase/{key}-{lang}-{theme}-v2.webp"
                        self.assertTrue((ROOT / "landing" / src).is_file())
                        for view in ((page, html)):
                            self.assertIn(f'src="/{src}"', view)
                            self.assertIn(f'href="/{src}"', view)
                    self.assertIn(f'href="/{prefix}for-teams/#tools={key}"', html)
                    self.assertIn(f'href="/{prefix}privacy/#{key}"', html)
                    self.assertIn(f'href="/{prefix}for-teams/"', html)
                    self.assertIn(f'href="https://github.com/Ulzuhan/{key}#readme"', html)
                    if key == "oneleft":
                        self.assertIn(f'href="https://oneleft.kaicorplabs.com/?lang={lang}"', html)
                        self.assertIn(f'/?page=directory&amp;lang={lang}"', html)
                        self.assertIn('data-category="Games"', page)
                    if key == "trippanel":
                        self.assertIn(f'/demo?lang={lang}"', html)

    def test_public_status_story(self):
        for lang in ("en", "es", "fr", "de"):
            prefix = "" if lang == "en" else lang + "/"
            text = json.loads((ROOT / f"content/{lang}.json").read_text())
            html = (ROOT / "landing" / prefix / "projects/statusdrop/index.html").read_text()
            main = html.split('<main ', 1)[1].split('</main>', 1)[0]
            self.assertIn(text["public.info"], main)
            label = text["show.zoom"] + " · " + text["preview.sample"]
            self.assertEqual(main.count(f'aria-label="{label}"'), 2)
            self.assertNotIn(text["account.info"], main)
            self.assertNotIn("docker pull", main)
            self.assertIn('href="https://status.kaicorplabs.com', main)


class CheckAssetsCoverageTests(unittest.TestCase):
    """check-assets.py cubre arveil/, los bloques <style> y las comillas simples."""

    def assert_rejected(self, rel, old, new, message):
        with tempfile.TemporaryDirectory() as tmp:
            troot = site_copy(tmp)
            edit(troot / rel, old, new)
            res = run(troot / "scripts" / "check-assets.py")
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn(f"ASSET_CHECK_FAIL {rel}: {message}", res.stderr)

    def test_single_quoted_inline_style_in_arveil(self):
        self.assert_rejected("arveil/install/index.html", "<main", "<main style='margin:0'", "inline style attribute")

    def test_double_quoted_inline_style_in_landing(self):
        self.assert_rejected("landing/about/index.html", "<main", '<main style="margin:0"', "inline style attribute")

    def test_style_block_in_both_hosts(self):
        self.assert_rejected("landing/index.html", "</head>", "<style>body{}</style></head>", "<style> block")
        self.assert_rejected("arveil/index.html", "</head>", "<STYLE media='all'>p{}</STYLE></head>", "<style> block")

    def test_single_quoted_unhashed_and_missing_assets(self):
        self.assert_rejected("landing/about/index.html", "</head>", "<link rel='stylesheet' href='/assets/site.css'></head>",
                             "unhashed reference to /assets/site.css")
        self.assert_rejected("arveil/es/index.html", "</head>", "<link rel='icon' href='/assets/img/missing-v9.png'></head>",
                             "missing referenced local asset /assets/img/missing-v9.png")

    def test_arveil_mailto_and_sitemap(self):
        self.assert_rejected("arveil/contact/index.html", "</main>", '<a href="mailto:raw@example.com">x</a></main>',
                             "mailto: must be wrapped")
        with tempfile.TemporaryDirectory() as tmp:
            troot = site_copy(tmp)
            edit(troot / "arveil" / "sitemap.xml", "<loc>https://arveil.kaicorplabs.com/install/</loc>",
                 "<loc>https://arveil.kaicorplabs.com/old/</loc>")
            res = run(troot / "scripts" / "check-assets.py")
            self.assertEqual(res.returncode, 1)
            self.assertIn("arveil/install/index.html: missing /install/ from arveil/sitemap.xml", res.stderr)

    def test_noindex_pages_stay_out_of_the_sitemap(self):
        text = (ROOT / "arveil" / "join" / "index.html").read_text(encoding="utf-8")
        self.assertIn('name="robots" content="noindex"', text)
        self.assertNotIn("/join/", (ROOT / "arveil" / "sitemap.xml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
