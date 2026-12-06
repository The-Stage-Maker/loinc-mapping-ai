"""ONE synthetic owner-review example using actual guards/service; no API or policy bypass."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.config import load_settings
from src.scoring_models import ComparisonProfile,SemanticValue
from src.scoring import score_pool,load_scoring_config
from src.search import search_candidates
from src.mapto import direct_review
from src.human_decision import context_for,DecisionHistory,DecisionInput,Outcome
from src.draft_readiness import DraftFacts,InvestigationConfirmation,ReadinessHistory,inspect_template
from src.submission import DraftRequest,DraftSession,save_demonstration


def main():
    settings=load_settings()
    marker=settings.project_root/'runtime'/'demonstrations'/'phase4b_demonstration_manifest.json'
    if marker.exists():raise SystemExit('Demonstration already exists; inspect its manifest. No duplicate created.')
    def evidence(value):return SemanticValue(value=value,provenance='explicit',source='Purpose-built synthetic classroom protocol',supporting_text='Synthetic protocol explicitly defines '+value+'.')
    profile=ComparisonProfile(mapping_type='result',component=evidence('Synthetic Capstone Marker Zeta'),property=evidence('MCnc'),time_aspect=evidence('Pt'),system=evidence('Ser/Plas'),scale=evidence('Qn'),
        method_distinguishing='no',method_context_evidence='For this fictional classroom case, the protocol explicitly defines Method as not clinically distinguishing; no method identity is supplied.')
    queries=['Synthetic Capstone Marker Zeta','Synthetic Capstone Marker Zeta serum plasma']
    searches=[search_candidates(settings,q,'result') for q in queries]
    report=score_pool(profile,searches[0],load_scoring_config(settings.scoring_config_path));review=direct_review(settings,report)
    context=context_for(report,origin='synthetic_demo',related_evidence_fingerprint=review.evidence_fingerprint,related_evidence_json=review.model_dump_json())
    decisions=DecisionHistory();decisions.observe(context)
    decisions.record(context,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='AUTOMATED SIMULATED reviewer action: reviewed the bounded synthetic searches; consider only a protected classroom draft, without asserting global terminology absence.'))
    facts=DraftFacts(local_name='Synthetic Capstone Marker Zeta',description='Purpose-built fictional classroom result case. The synthetic protocol defines the confirmed semantic profile; no clinical indication, manufacturer, instrument, reagent, normal range or literature claim is supplied.',units='mg/L')
    confirmation=InvestigationConfirmation(investigation_reviewed=True,mapto_reviewed=True,draft_appropriate=True,rationale='AUTOMATED SIMULATED reviewer confirmation, not owner or clinical approval: reviewed available searches and direct MapTo findings; this fictional case is appropriate only for a protected educational draft.')
    template=inspect_template(settings.template_path);readiness=ReadinessHistory();readiness.approve(context,decisions,review,facts,template,confirmation)
    request=DraftRequest(settings,context,decisions,readiness,review,facts,template,confirmation)
    session=DraftSession();item=session.generate(request);workbook,companion=save_demonstration(item,request,session)
    manifest={'purpose':'ONE synthetic DRAFT for owner native Excel review; automated simulated reviewer actions, not owner/clinical approval',
        'workbook':str(workbook),'companion':str(companion),'original_template':str(settings.template_path),
        'searches':[{'query':q,'count':len(s.candidates),'limited':s.limited,'strategy':s.strategy} for q,s in zip(queries,searches)],
        'request_packet':json.loads(item.packet_json),'human_decision':decisions.records[0].model_dump(mode='json'),
        'readiness_approval':readiness.records[0].model_dump(mode='json'),'programmatic_verification':'PASS','overall_compatibility':'PARTIAL','native_excel_verified':False,'submission_ready':False}
    with marker.open('x') as f:json.dump(manifest,f,indent=2)
    print(json.dumps({'workbook':str(workbook),'companion':str(companion),'manifest':str(marker)},indent=2))
    return 0
if __name__=='__main__':raise SystemExit(main())
