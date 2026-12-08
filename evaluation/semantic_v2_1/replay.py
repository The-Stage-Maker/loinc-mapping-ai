"""Exposed policy regressions only; no provider, raw mutation or live V2.1 claim."""
import json
from types import SimpleNamespace as NS
from pathlib import Path
from src.models import AssayInput
from src.llm.base import ProviderReply
from src.semantic_extraction_v2.service import decode as old_decode
from src.semantic_extraction_v2_1.service import decode
from src.semantic_extraction_v2_1.contracts import Response,Profile
from src.semantic_extraction_v2_1.review import Snapshot,source_only_comparison
from src.semantic_extraction_v2_1.workflow import compare,audit_identifiers
from src.extraction import fingerprint
from src.config import load_settings
from evaluation.dataset import sha256
from .pipeline import process


def run(root):
    settings=load_settings(root)
    if settings.openai.enabled or settings.openai.live_approved:raise ValueError('Offline only')
    prep=json.loads((root/'evaluation/semantic_v2/live_preparation_v1.json').read_text())
    source={c['case_id']:AssayInput.model_validate(c['input']) for c in json.loads((root/prep['input_file']).read_text())}
    out=[]
    for slot in prep['slots']:
        capture=root/'runtime/evaluation_live_audit'/(slot['request_key']+'.json')
        before=sha256(capture);raw=json.loads(json.loads(capture.read_text())['raw_text']);assay=source[slot['case_id']]
        accepted_old=old_decode(raw,assay,task=slot['task'][0]) # COMPLETE prior envelope first; no partial salvage.
        try:decode(raw,assay,task=slot['task'][0]);strict_v21=True
        except ValueError:strict_v21=False
        # Explicit compatibility projection for POLICY testing only; not a model
        # response/version migration or accepted V2.1 live observation.
        profile=Profile.model_validate(accepted_old.profiles[0].model_dump(mode='json'))
        envelope=Response(component_version='semantic-extraction-v2.1',mapping_type=assay.mapping_type,profiles=[profile])
        snap=Snapshot(assay.model_dump_json(),envelope.model_dump_json(),'EXPOSED V2 POLICY REPLAY; not V2.1 generation','toy','semantic-extraction-prompt-v2.1')
        result=compare(snap,settings,'result',simulated=True)
        report=result['scoring']
        if slot['task']=='A-v2':
            projected={**envelope.model_dump(mode='json'),'proposals':raw['proposals'],'abstain':raw['abstain']}
            replay_reply=ProviderReply(json.dumps(projected),'EXPOSED V2 POLICY REPLAY','toy','semantic-extraction-prompt-v2.1')
            a_result=process(NS(input=assay,case_id=slot['case_id'],synthetic=True),replay_reply,settings,task='A',track='result')
            report=a_result['post_generation_comparisons'] # Original proposals only, no retrieval backfill.
        ref=['14334-7'] if slot['case_id']=='FV2-01' else []
        out.append({'case_id':slot['case_id'],'task':slot['task'],'exposed_regression_only':True,
            'unchanged_raw_sha256':before,'original_v2_envelope_accepted':True,'unchanged_raw_is_v21_wire_accepted':strict_v21,
            'compatibility_projection':'Complete accepted V2 profile revalidated structurally for policy-only V2.1 checks; not actual V2.1 output',
            'positive_axes':[a for a in ('component','property','time_aspect','system','scale','method') if getattr(result['comparison'],a).value is not None],
            'method_applicability':result['comparison'].method_distinguishing,'audit':result['audit'],
            'shortlist':[x.candidate.loinc_num for x in report.shortlist],
            'reference_diagnostic':[{'code':x.candidate.loinc_num,'points':x.weighted_score,'coverage':x.compared_axes,'eligible':x.eligible_for_shortlist} for x in report.ranked_active if x.candidate.loinc_num in ref],
            'raw_A_proposals':raw.get('proposals'),'raw_identifier_diagnostics':audit_identifiers(raw.get('proposals',[]),settings),
            'no_assignment':True})
        assert sha256(capture)==before
    return {'version':'v2.1-exposed-policy-replay-v1','provider_calls':0,'not_independent_or_live_v21':True,'cases':out}

if __name__=='__main__':
    root=Path(__file__).resolve().parents[2];print(json.dumps(run(root),indent=2))
