import {describe,it,expect,vi} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import AuditEvidence,{EvidenceState} from '../components/AuditEvidence';
vi.mock('../api/hooks',()=>({useApi:(path:string)=>({loading:false,data:{run_id:'fake',generated_at:'fixture',data:path.endsWith('/failover-tests')?{rows:[{mode:'fault_injection',scenario_id:'FI-TEST',status:'PASS',description:'Fixture only'}]}:path.endsWith('/failover-events')?{rows:[],mode:'production'}:path.endsWith('/consistency')?{checks:[{check_id:'C-TEST',status:'FAIL',description:'Fixture mismatch'}],summary:{FAIL:1}}:{}}})}));
describe('audit evidence states',()=>{
 it('shows loading',()=>expect(renderToStaticMarkup(<EvidenceState loading>data</EvidenceState>)).toContain('Đang tải'));
 it('shows error',()=>expect(renderToStaticMarkup(<EvidenceState error="fault">data</EvidenceState>)).toContain('role="alert"'));
 it('shows empty',()=>expect(renderToStaticMarkup(<EvidenceState empty>data</EvidenceState>)).toContain('Chưa có bằng chứng'));
 it('shows data',()=>expect(renderToStaticMarkup(<EvidenceState><b>evidence</b></EvidenceState>)).toContain('<b>evidence</b>'));
 it('keeps fault fixtures separate from real events',()=>{const html=renderToStaticMarkup(<AuditEvidence/>);expect(html).toContain('fault_injection');expect(html).toContain('production');expect(html).toContain('Chưa có sự kiện thực');expect(html.match(/FI-TEST/g)).toHaveLength(1)});
 it('highlights FAIL with icon and text',()=>{const html=renderToStaticMarkup(<AuditEvidence/>);expect(html).toContain('audit-status FAIL');expect(html).toContain('⚠');expect(html).not.toContain('Mua ngay')});
});
