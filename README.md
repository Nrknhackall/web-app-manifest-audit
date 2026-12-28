# web-app-manifest-audit

Offline CLI for checking the core structure of a Progressive Web App manifest and verifying local icon references without opening or modifying a website.

## Requirements

Python 3.11 or newer. No dependencies or network access are required.

## Usage

```powershell
python manifest_audit.py public/manifest.json
python manifest_audit.py public/manifest.json --root public
```

The tool checks `name`/`short_name`, `start_url` scheme, display mode, icon entry structure, size and purpose tokens, and local icon existence. Relative and origin-root-relative icon paths are resolved beneath the selected root; traversal outside that root is rejected. Absolute HTTP(S) and protocol-relative icon URLs are allowed and are not fetched. Exit codes: 0 valid, 1 manifest findings, 2 unreadable or invalid JSON.

## Tests

```powershell
python -m unittest -v
```

## License

MIT. See [LICENSE](LICENSE).
