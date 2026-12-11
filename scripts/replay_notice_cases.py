"""Offline exposed notice regressions only; never historical/final evaluation execution."""
from pathlib import Path
from dataclasses import replace
import sys,json,hashlib,socket
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
def no(*a,**k):raise AssertionError('No remote requests')
socket.socket.connect=no;socket.getaddrinfo=no
from src.config import load_settings
from src.models import AssayInput
from src.semantic_extraction_v2_1.review import Snapshot
from src.semantic_extraction_v2_1.contracts import Response,Profile
from src.semantic_extraction_v2.service import decode as old_decode
from src.semantic_extraction_v2_1.notices import dispose as old_dispose
from src.capstone import service as v6d
from src.final_review import service as v6a
from src.evidence_lanes import comparison as newer,service as current
from src.evidence_lanes.replay import case_for_snapshot,load_attempt31
s=load_settings();records=[];files=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replay(name,snapshot,source_path,projection=False):
 c=case_for_snapshot(snapshot)
 old,_,_=v6d.profile_for(c,snapshot,'result')
 report,queries=newer.discover(s,newer.profile_for(c,snapshot,'result')[0],c.assay.local_name)
 analysis=current.prepare_reviews(c,s,newer.compare_snapshot(c,s,snapshot))
 p,f,n=newer.profile_for(c,snapshot,'result')
 # Phase6A independent-evidence lane, without any manufactured confirmations.
 _,prior_f,prior_block,prior_global=v6a.evidence(v6a.start(snapshot),'result')
 record={'case':name,'source_sha256':sha(source_path),'compatibility_projection_only':projection,'mode':'OFFLINE_EXPOSED_REPLAY_NOT_LIVE_NOT_INDEPENDENT','historical6D_positive_axes':[x for x in newer.AXES if getattr(old,x).value is not None],'Phase6A_independent_withheld_axes':sorted(prior_block),'corrected_positive_axes':[x for x in newer.AXES if getattr(p,x).value is not None],'corrected_findings':[x['rule'] for x in f],'corrected_shortlist':[{'code':i.candidate.loinc_num,'points':i.weighted_score,'coverage':i.compared_axes} for i in report.shortlist],'approval_blocked':newer.material(f,n),'review_context_prepared':analysis.reviews[0].context is not None,'method_applicability':p.method_distinguishing,'raw_unchanged':True}
 records.append(record)
# Original actual31 has an exact archived versioned response, no projection.
c,a=load_attempt31(s);actual=Path('runtime/capstone_rag/attempt31_validated_response.json')
replay('actual-attempt31',a.snapshot,actual)
prep=json.loads(Path('evaluation/semantic_v2_1/development_preparation.json').read_text())
for slot in prep['slots']:
 path=Path('runtime/semantic_extraction_v2_1_development/evaluation_live_outcomes',slot['request_key']+'.json')
 before=sha(path);data=json.loads(path.read_text())['result']['snapshot'];snapshot=Snapshot(**data)
 replay(slot['case_id']+'/'+slot['task'],snapshot,path)
 assert sha(path)==before
prep=json.loads(Path('evaluation/semantic_v2/live_preparation_v1.json').read_text())
inputs={x['case_id']:AssayInput.model_validate(x['input']) for x in json.loads(Path(prep['input_file']).read_text())}
for slot in prep['slots']:
 path=Path('runtime/evaluation_live_audit',slot['request_key']+'.json');before=sha(path)
 raw=json.loads(json.loads(path.read_text())['raw_text']);assay=inputs[slot['case_id']]
 complete=old_decode(raw,assay,task=slot['task'][0])
 # Full V2 envelope accepted FIRST; only component version/projected profile is
 # adapted for explicit policy-only comparison. No old raw response is changed.
 envelope=Response(component_version='semantic-extraction-v2.1',mapping_type=assay.mapping_type,profiles=[Profile.model_validate(p.model_dump(mode='json')) for p in complete.profiles])
 snap=Snapshot(assay.model_dump_json(),envelope.model_dump_json(),'ARCHIVED V2 POLICY PROJECTION — OFFLINE','offline_replay','semantic-extraction-prompt-v2.1')
 replay(slot['case_id']+'/'+slot['task'],snap,path,True);assert sha(path)==before
out={'policy':'evidence-notice-lanes-v1','provider_calls':0,'historical_results_overwritten':False,'cases':records}
print(json.dumps(out,indent=2))
