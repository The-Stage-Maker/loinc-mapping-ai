"""Read-only verified replay of actual attempt31; never a new Live success/receipt."""
from pathlib import Path
import json,hashlib
from src.capstone.demo import data
from src.capstone_scope.live import plan as original_plan
from src.semantic_extraction_v2_1.review import Snapshot
from src.extraction import fingerprint
from evaluation.live.authorization import readonly_rows
from . import service as svc
from .comparison import compare_snapshot


def load_attempt31(settings):
    folder=settings.project_root/'runtime/capstone_rag'
    record=json.loads((folder/'attempt31_verification.json').read_text())
    preparation=json.loads((folder/'phase7b1_preparation.json').read_text())
    raw=(folder/'attempt31_validated_response.json').read_text()
    if fingerprint(raw)!=record['actual_response_binding']:raise ValueError('Saved actual response changed')
    case=svc.prepare({**data(),'workflow':'Review an Existing Mapping','code':'2345-7'})
    p,_=original_plan(case,settings.openai)
    if p['request_key']!=record['ledger_row']['request_key'] or p['source_content_binding']!=preparation['plan']['source_content_binding']:raise ValueError('Replay source differs from actual request')
    rows=readonly_rows(settings.openai.ledger_path)
    if len(rows)!=31 or fingerprint(rows[:30])!=preparation['baseline_30_sha256'] or rows[30]!=record['ledger_row']:raise ValueError('Saved execution provenance differs')
    diag=json.loads((settings.openai.ledger_path.with_suffix('.diagnostics')/(p['request_key']+'.json')).read_text())
    if diag!=record['diagnostics'] or diag['stage']!='complete':raise ValueError('Actual validation diagnostics differ')
    # A fresh automatic replay receipt is explicitly distinct from the original
    # owner's receipt. Original case/response/request identities remain preserved.
    metadata=json.dumps({'requested_model':rows[30]['requested_model'],'returned_model':rows[30]['returned_model'],'usage':diag['usage'],'latency_seconds':rows[30]['latency_seconds'],'request_key':p['request_key'],'diagnostics':diag})
    parent=svc.Parent(case.binding,p['request_key'],fingerprint(raw),p['source_content_binding'],metadata,False,record['actual_owner_case_binding'],True)
    snap=Snapshot(case.assay_json,raw,'Archived actual attempt31 — OFFLINE REPLAY','offline_replay','semantic-extraction-prompt-v2.1-D',None,raw)
    return case,svc.prepare_reviews(case,settings,compare_snapshot(case,settings,snap),parent)


def case_for_snapshot(snapshot):
    """Fresh automatic offline case; preserve original archived fields exactly."""
    from dataclasses import replace
    from src.web_sources.parser import prepare_manual
    assay=snapshot.assay
    raw={'name':assay.local_name,'directory':assay.description,'scope':assay.mapping_type}
    raw.update({k:getattr(assay,k) for k in svc.STRUCTURED if getattr(assay,k)})
    c=svc.prepare(raw)
    if assay.supporting_notes:
        c=replace(c,documents=(*c.documents,prepare_manual(assay.supporting_notes,title='Archived supporting notes',source_type='archived_supporting_notes')))
    c=replace(c,assay_json=assay.model_dump_json())
    svc.verify(c)
    return c
