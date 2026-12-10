from pathlib import Path


class MitmProxyLaunchedSignalAddon:
    def running(self):
        Path("mitm.ready").write_text("1")


addons = [MitmProxyLaunchedSignalAddon()]
