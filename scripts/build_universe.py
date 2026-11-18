import _common  # noqa
S = _common.get_settings(); db = _common.get_db(S)
from screener.ingest.collector import Collector
syms = Collector(db, _common.build_chain(S)).build_universe(
    S.get("universe.index_code"), S.get("universe.fallback_symbols"), S.get("universe.exchanges"))
print(f"Universe {S.get('universe.index_code')}: {len(syms)} ma")
