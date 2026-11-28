import json,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_consistency import check_numbers

@pytest.mark.tc(id='TC-CONS-01',group='Nhất quán',title='Accepted historical mismatches remain explicit WARN',expected='No FAIL; C04 and C09H are WARN with explanations')
def test_consistency_accepted_exceptions():
 n=json.loads(Path('reports/numbers.json').read_text(encoding='utf-8'));checks={r['check_id']:r for r in check_numbers(n)}
 assert checks['C-04']['status']=='WARN' and checks['C-09-H']['status']=='WARN'
 assert checks['C-09']['status']=='PASS'
 assert not [r for r in checks.values() if r['status']=='FAIL']

@pytest.mark.tc(id='TC-CONS-02',group='Nhất quán',title='Parameters in generated numbers have provenance',expected='Every key parameter has a source and missing metrics have reasons')
def test_numbers_provenance():
 n=json.loads(Path('reports/numbers.json').read_text(encoding='utf-8'))
 for key in n['spec']['parameters']:assert n['built_from']['spec.parameters.'+key]
 assert n['missing_reasons']['eval.top20_spread_vs_rest']
