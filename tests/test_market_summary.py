import math
import pytest
from screener.api.market_summary import summarize
from test_historical_rank import history_client


def row(symbol, score, pct, foreign=1, **kwargs):
    result=dict(symbol=symbol,eligible=True,rank=1,composite=score,pct=pct,exchange="HOSE",sector="A",avg_value_20d=10e9,G_momentum=1,G_liquidity=1,G_foreign=foreign,G_supply_demand=1,fnet_10=.1,n_locked_20=0,flag_exrights_suspect=0)
    result.update(kwargs)
    return result


def test_comparison_denominators_thresholds_and_exclusions():
    rows=[row("A",-3,20),row("B",.7,80,foreign=None,exchange="HNX",avg_value_20d=20e9),row("C",3.2,100,avg_value_20d=100e9),dict(symbol="D",eligible=False,rank=None,exclusion_reason="insufficient_history")]
    result=summarize(rows,[rows[0]])
    assert result["total"]==4 and result["eligible"]==3 and result["top_count"]==2
    assert result["four_g"]==2 and result["three_g"]==1
    assert result["eligible_change_pct"]==200
    assert sum(r["count"] for r in result["histogram"])==3
    assert result["cutoff_80"]==.7 and result["cutoff_90"]==3.2
    assert sum(r["pct"] for r in result["coverage"])==100
    assert sum(r["all_pct"] for r in result["exchange_comparison"])==pytest.approx(100)
    assert sum(r["top_pct"] for r in result["exchange_comparison"])==pytest.approx(100)
    assert [r["all_count"] for r in result["liquidity_bucket_comparison"]]==[2,1,0]
    assert result["exclusion_breakdown"]==[dict(reason="insufficient_history",count=1,pct=100)]


def test_no_eligible_no_previous_no_division_by_zero():
    result=summarize([dict(eligible=False,exclusion_reason="missing_row")])
    assert result["median_z"] is None and result["cutoff_80"] is None
    assert result["eligible_change_pct"] is None
    assert len(result["briefing"])==3
    assert sum(r["count"] for r in result["histogram"])==0


def test_flags_are_deduplicated_and_missing_foreign_not_zero():
    result=summarize([row("A",2,100,fnet_10=None,n_locked_20=2,flag_exrights_suspect=1)])
    assert "1/1" in result["briefing"][2]
    assert "0/1" in result["briefing"][1]


def test_endpoint_historical_session_and_previous_session(history_client):
    response=history_client.get('/market-summary?date=2026-11-20')
    assert response.status_code==200
    result=response.json()
    assert result['date']=='2026-11-20' and result['previous_date']=='2026-11-19'
    assert result['eligible']==30 and result['previous_eligible']==30
    assert sum(b['count'] for b in result['histogram'])==result['eligible']
    assert all(r['trade_date']=='2026-11-20' for r in result['data'])
    old=history_client.get('/market-summary?date=2026-11-19').json()
    assert old['previous_date'] is None and old['eligible_change_pct'] is None
    assert all(r['trade_date']=='2026-11-19' for r in old['data'])


def test_endpoint_unknown_date_returns_404(history_client):
    assert history_client.get('/market-summary?date=2026-11-18').status_code==404
