"""Pure request preparation. Never creates a grant or calls a provider."""
import json
from pathlib import Path
from typing import Literal
from pydantic import Field
from evaluation.contracts import Contract
from evaluation.freeze import load_frozen
from evaluation.dataset import sha256
from evaluation.live.authorization import readonly_rows
from src.llm.openai_settings import OpenAISettings
from src.semantic_extraction_v2_1.service import payload,VERSION as PROMPT
from src.final_live.providers import catalog_payload_scoped
from src.extraction import fingerprint
from .pipeline import prepare_case,verify_saved

VERSION='final-v4-evaluation-v1'
MODEL='gpt-5.4-mini-2026-03-17'
PAIRS=[('EVAL-16','result'),('EVAL-11','result'),('EVAL-24','order'),('EVAL-24','result'),('EVAL-19','result'),('EVAL-12','result'),('EVAL-05','result'),('EVAL-17','result'),('EVAL-07','result'),('EVAL-18','order'),('EVAL-04','order'),('EVAL-04','result'),('EVAL-20','result'),('EVAL-21','result'),('EVAL-02','order'),('EVAL-15','order'),('EVAL-15','result'),('EVAL-22','result'),('EVAL-08','result'),('EVAL-14','result'),('EVAL-06','result'),('EVAL-13','order'),('EVAL-10','result'),('EVAL-23','result'),('EVAL-03','result')]
OPPORTUNITIES=[('EVAL-02','order'),('EVAL-05','result'),('EVAL-09','result'),('EVAL-15','order'),('EVAL-11','result'),('EVAL-24','order')]

class Resources(OpenAISettings):
    model:Literal['gpt-5.4-mini-2026-03-17']=MODEL
    max_requests:Literal[87]=87
    max_input_tokens:Literal[16000,45000]=16000
    max_output_tokens:Literal[8000]=8000
    review_max_input_tokens:Literal[45000]=45000
    review_max_output_tokens:Literal[8000]=8000
    budget_usd:Literal[5.0]=5.
    input_usd_per_million:Literal[0.75]=.75
    output_usd_per_million:Literal[4.5]=4.5
    timeout_seconds:Literal[60.0]=60.


def resources(base,task):
    if base.model!=MODEL or base.input_usd_per_million!=.75 or base.output_usd_per_million!=4.5:
        raise ValueError('Approved model/rates differ')
    d=base.model_dump();d.update(max_requests=87,max_input_tokens=45000 if task=='E' else 16000,
        max_output_tokens=8000,review_max_input_tokens=45000,review_max_output_tokens=8000,
        budget_usd=5.,timeout_seconds=60.)
    return Resources.model_validate(d)


def ad_request(assay,settings,task):
    wire,bound,schema=payload(assay,settings,task=task)
    key=fingerprint([wire['input'],schema.model_json_schema(),settings.model,8000,wire['reasoning'],PROMPT+'-'+task])
    return wire,bound,schema,key


def e_request(catalog,settings):
    wire,bound,model,schema=catalog_payload_scoped(catalog,settings)
    canonical=catalog.wire;canonical.pop('context_id')
    key=fingerprint(['candidate_review','candidate_review_v2',canonical,wire['input'][0],schema,MODEL,8000,wire['reasoning']])
    return wire,bound,model,key


def request_slot(case_id,track,task,assay,settings,previous):
    wire,bound,schema,key=ad_request(assay,settings,task)
    if bound>16000:raise ValueError('Input exceeds bound; no truncation')
    return dict(case_id=case_id,track=track,task=task,input_sha256=fingerprint(assay),
        request_key=key,bound=bound,wire_binding=fingerprint([wire['input'],schema.model_json_schema(),8000,wire['reasoning']]),
        previous_attempts=previous,prompt_version=PROMPT+'-'+task,reservation=.048)


def prepare(root,settings):
    if settings.openai.enabled or settings.openai.live_approved:raise ValueError('Offline preparation requires disabled gates')
    manifest,cases,_=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,settings)
    proposal=json.loads((root/'evaluation/quality/proposal.json').read_text())
    assert [(x['case_id'],x['track']) for x in proposal['stages']['remaining']['slots'][::2]]==PAIRS
    assert [(x['case_id'],x['track']) for x in proposal['reviews']]==OPPORTUNITIES
    rows=readonly_rows(settings.openai.ledger_path)
    if len(rows)!=32 or sum(r['status']=='success' for r in rows)!=26 or any(r['status']=='pending' for r in rows):raise ValueError('Exact ledger32 baseline required')
    lookup={c.case_id:c for c in cases.cases};slots=[]
    for cid,track in PAIRS:
        c=prepare_case(lookup[cid],track)
        for task in ('A','D'):
            slot=request_slot(cid,track,task,c.assay,resources(settings.openai,task),32+len(slots))
            if any(r['request_key']==slot['request_key'] for r in rows):raise ValueError('Canonical duplicate in history')
            slots.append(slot)
    pins=json.loads((root/'docs/phase7b1r_application_binding.json').read_text())['pins'].copy()
    paths=[*(root/'evaluation/final_v4').glob('*.py'),root/'tests/test_final_evaluation.py',root/'docs/phase7c1_final_evaluation_protocol.md']
    pins.update({str(p.relative_to(root)):sha256(p) for p in paths})
    for n,h in pins.items():
        if sha256(root/n)!=h:raise ValueError('Application pin changed')
    return dict(version=VERSION,status='PREPARED_NOT_AUTHORIZED',condition='capstone-evidence-lanes-v4',
        freeze_id=manifest['manifest_id'],baseline32=fingerprint(rows),baseline_count=32,
        ledger_relative_path=str(settings.openai.ledger_path.relative_to(root)),pins=pins,
        slots=slots,e_opportunities=[list(p) for p in OPPORTUNITIES],e_skip='EVAL-09/result: exposed failed historical D; no current parent; no replacement',
        maximum_new_requests=55,ceiling=87,reservation_total=2.74875,AD_reservation=2.4,E_reservation=.34875,
        dataset_sha256=manifest['frozen_files']['cases.json'],reference_sha256=manifest['frozen_files']['references.json'],
        protected_data={__import__('os').path.relpath(path,root):sha256(path) for path in [settings.db_path,*settings.required_files().values()]})


def prepare_e(plan,records,settings):
    """Exact saved D only; no annotations, replacement, or newly computed extraction."""
    slots=[];skips=[]
    prior={r['request_key'] for r in readonly_rows(settings.openai.ledger_path)[:82]}
    for cid,track in OPPORTUNITIES:
        if (cid,track)==('EVAL-09','result'):
            skips.append(dict(case_id=cid,track=track,reason='EXPOSED_FAILED_PILOT_NO_CURRENT_D'));continue
        d=next((r for r in records if (r['case_id'],r['track'],r['task'])==(cid,track,'D')),None)
        if not d or d['kind']!='completed' or not d.get('saved_d'):
            skips.append(dict(case_id=cid,track=track,reason='D_UNAVAILABLE'));continue
        _,a=verify_saved(d['saved_d'],settings)
        if a.snapshot.assay.mapping_type!=track:raise ValueError('Saved D track differs from fixed opportunity')
        ctx=a.reviews[0].context
        if not ctx:
            skips.append(dict(case_id=cid,track=track,reason='NO_SUITABLE_CONTEXT'));continue
        wire,bound,schema,key=e_request(ctx.catalog,resources(settings.openai,'E'))
        if key in prior or any(x['request_key']==key for x in slots):
            skips.append(dict(case_id=cid,track=track,reason='CANONICAL_DUPLICATE_NO_REPLACEMENT'));continue
        if bound>45000:
            skips.append(dict(case_id=cid,track=track,reason='OVERSIZE_NO_TRUNCATION'));continue
        slots.append(dict(case_id=cid,track=track,task='E',request_key=key,bound=bound,
            wire_binding=fingerprint([wire['input'],catalog_payload_scoped(ctx.catalog,resources(settings.openai,'E'))[3],8000,wire['reasoning']]),
            context_binding=ctx.binding,parent_key=d['request_key'],parent_record_binding=fingerprint(d),
            input_sha256=fingerprint(a.snapshot.assay),previous_attempts=82+len(slots),
            prompt_version='candidate_review_v2',reservation=.06975))
    return dict(version=VERSION,stage='E',base_plan_binding=fingerprint(plan),slots=slots,skips=skips)
