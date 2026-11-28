import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import logging
from screener.providers.chain import ProviderChain
from screener.providers.neo_provider import NEOProvider
from screener.providers.ssi_provider import SSIProvider
from screener.settings import Settings
from screener.store.db import Database
from screener.audit.guards import LockedMarketDatabase, ValidatedProvider

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s | %(message)s")


def get_settings():
    return Settings.load()


def build_chain(S: Settings) -> ProviderChain:
    c = S.get("sources.ssi"); n = S.get("sources.neo")
    ssi = SSIProvider(Settings.secret("SSI_API_KEY"), Settings.secret("SSI_API_SECRET"), c["base_url"], Settings.secret("SSI_API_VERSION") or c["api_version"], c["max_rps"], c["page_size"], c["max_pages"], c["timeout_s"], c["retries"])
    neo = NEOProvider(Settings.secret("NEO_REST_URL") or n.get("base_url", ""), Settings.secret("NEO_ACCESS_TOKEN"), n["max_rps"], n["timeout_s"], n["retries"])
    prov = {"ssi": ssi, "neo": neo}
    order = [ValidatedProvider(prov[S.get("sources.primary")]), ValidatedProvider(prov[S.get("sources.backup")])]
    return ProviderChain(order, S.get("sources.breaker_failures", 3), S.get("sources.breaker_cooldown_s", 300))


def get_db(S: Settings) -> Database:
    return LockedMarketDatabase(S.db_path)
