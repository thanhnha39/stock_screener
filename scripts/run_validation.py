import _common  # noqa
from screener.factors.factors import compute_factors
from screener.pipeline import validate_and_store
from screener.store.loaders import load_index, load_panel
S = _common.get_settings(); db = _common.get_db(S)
panel = load_panel(db)
wide = compute_factors(panel, load_index(db), S.get("factors", {}))
res = validate_and_store(db, wide, panel, S.raw)
for s in res["summary"]:
    print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()})
print("on dinh hang:", round(res["rank_stability"], 3))
print(res["sensitivity"].round(4).to_string(index=False))
