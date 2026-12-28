import json
import tempfile
import unittest
from pathlib import Path

from manifest_audit import audit, main


class ManifestAuditTests(unittest.TestCase):
    def test_valid_manifest_and_local_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "icon.png").write_bytes(b"fixture")
            doc = {"name": "Demo", "start_url": "/", "display": "standalone",
                   "icons": [{"src": "icon.png", "sizes": "192x192 512x512", "purpose": "any maskable"}]}
            self.assertEqual(audit(doc, root), [])

    def test_root_relative_local_icon_resolves_under_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "icons").mkdir()
            (root / "icons" / "app.png").write_bytes(b"fixture")
            doc = {"name": "Demo", "icons": [{"src": "/icons/app.png"}]}
            self.assertEqual(audit(doc, root), [])

    def test_protocol_relative_icon_is_an_external_url(self):
        doc = {"name": "Demo", "icons": [{"src": "//icons.example.com/lowres"}]}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(audit(doc, Path(tmp)), [])

    def test_unsupported_absolute_icon_scheme_is_still_rejected(self):
        errors = audit({"name": "Demo", "icons": [{"src": "data:image/png;base64,AA=="}]})
        self.assertTrue(any("unsupported URL scheme" in error for error in errors))

    def test_root_relative_icon_still_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "public"
            root.mkdir()
            outside = Path(tmp) / "secret.png"
            outside.write_bytes(b"synthetic")
            doc = {"name": "Demo", "icons": [{"src": "/../secret.png"}]}
            self.assertTrue(any("escapes" in e for e in audit(doc, root)))

    def test_missing_name_and_bad_display(self):
        errors = audit({"display": "immersive"})
        self.assertTrue(any("name or short_name" in e for e in errors))
        self.assertTrue(any("display" in e for e in errors))

    def test_bad_start_scheme(self):
        self.assertTrue(any("dangerous" in e for e in audit({"name": "X", "start_url": "javascript:alert(1)"})))

    def test_malformed_url_authorities_are_reported(self):
        start_errors = audit({"name": "X", "start_url": "http://[::1"})
        icon_errors = audit({"name": "X", "icons": [{"src": "https://[invalid"}]})
        self.assertTrue(any("start_url must be a valid URL reference" in e for e in start_errors))
        self.assertTrue(any("icons[0].src must be a valid URL reference" in e for e in icon_errors))

    def test_icon_shape_and_tokens(self):
        errors = audit({"name": "X", "icons": [{"src": "x.png", "sizes": "0x32", "purpose": "magic"}]})
        self.assertEqual(len(errors), 2)

    def test_missing_local_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(any("does not exist" in e for e in audit({"name": "X", "icons": [{"src": "missing.png"}]}, Path(tmp))))

    def test_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(any("escapes" in e for e in audit({"name": "X", "icons": [{"src": "../secret.png"}]}, Path(tmp))))

    def test_cli_success_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps({"name": "Demo", "icons": []}), encoding="utf-8")
            self.assertEqual(main([str(path)]), 0)
            path.write_text("{", encoding="utf-8")
            self.assertEqual(main([str(path)]), 2)
            path.write_text(json.dumps({"name": "Demo", "start_url": "http://[::1"}), encoding="utf-8")
            self.assertEqual(main([str(path)]), 1)


if __name__ == "__main__":
    unittest.main()
