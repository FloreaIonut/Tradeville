"""Constante pentru integrarea Tradeville."""
DOMAIN = "tradeville"
WS_URL = "wss://api.tradeville.ro:443"
WS_PROTOCOL = "apitv"
CONF_INTERVAL = "interval"
DEFAULT_INTERVAL = 5  # minute
CONF_SYMBOLS = "simboluri"
DEFAULT_SYMBOLS = (
    "DE.SXRV, DE.VGWD, DE.VWCE, H2O, PE, R3002A, SNP, TVBETETF, US.ANT, US.GOOGL, "
    "US.META, US.MSFT, US.MU, US.NVDA, US.NVTS, US.QNT, US.SNDKV, US.TSM"
)
MAX_SYMBOLS = 40
QUOTE_FIELDS = (
    "Symbol", "Name", "Price", "RefPrice", "Bid", "Ask", "DayMin", "DayMax",
    "DayVolume", "Ccy", "Status", "Market",
)


def parse_symbols(text: str) -> list[str]:
    """'h2o, us.nvda  snp' -> ['H2O', 'US.NVDA', 'SNP'] (fără dubluri, max MAX_SYMBOLS)."""
    out: list[str] = []
    for part in (text or "").replace(";", ",").replace("\n", ",").replace(" ", ",").split(","):
        sym = part.strip().upper()
        if sym and sym not in out:
            out.append(sym)
    return out[:MAX_SYMBOLS]
