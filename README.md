# PowerShell
```
$env:PLAYWRIGHT_SKIP_BROWSER_GC=1 ; uv run playwright install
uv run pytest --browser chromium --browser firefox
```

# Normal
```
PLAYWRIGHT_SKIP_BROWSER_GC=1 uv run playwright install
uv run pytest --browser chromium --browser firefox
```
