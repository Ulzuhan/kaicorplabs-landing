"""Pruebas de build-site.py, check-assets.py y guardas en session.js."""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
