# PowerShell
```
$env:PLAYWRIGHT_SKIP_BROWSER_GC=1 ; uv run playwright install
uv run -m reproduce
uv run -m reproduce proxy
```

# Normal
```
PLAYWRIGHT_SKIP_BROWSER_GC=1 uv run playwright install
uv run -m reproduce
uv run -m reproduce proxy
```
