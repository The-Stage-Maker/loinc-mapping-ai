"""Approved supplementary labels are separate from frozen references and raw inputs."""
import json
import sqlite3
from pathlib import Path
from src.config import load_settings,ATTRIBUTION
from src.extraction import fingerprint
from evaluation.dataset import sha256

VERSION='supplementary-fv2-reference-v1.0'
CODES={'FV2-01':(['14334-7'],['3719-2'],[]),
       'FV2-02':([],[],['2132-9']),
       'FV2-03':([],[],['5631-7','14665-4'])}


def approved_manifest(root,owner_instruction):
    settings=load_settings(root)
    inputs=json.loads((root/'evaluation/semantic_v2/validation_inputs.json').read_text())
    labels=json.loads((root/'evaluation/semantic_v2/validation_source_labels.json').read_text())
    from evaluation.freeze import load_frozen
    load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,settings)
    protocol=json.loads((root/'evaluation/semantic_v2/protocol.json').read_text())
    if fingerprint(inputs)!=protocol['fresh_validation']['input_sha256'] or fingerprint(labels)!=protocol['fresh_validation']['source_labels_sha256']:
        raise ValueError('Predeclared raw input/source facts changed')
    by_id={r['case_id']:r for r in labels['cases']}
    annotations=[]
    with sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        for case in inputs:
            cid=case['case_id'];gold,contrast,conditional=CODES[cid];records=[]
            for code in gold+contrast+conditional:
                row=db.execute('select * from loinc where LOINC_NUM=?',(code,)).fetchone()
                if row is None or row['STATUS']!='ACTIVE':raise ValueError('Approved official evidence absent')
                records.append({k:row[k] for k in ('LOINC_NUM','LONG_COMMON_NAME','COMPONENT','PROPERTY',
                    'TIME_ASPCT','SYSTEM','SCALE_TYP','METHOD_TYP','STATUS','ORDER_OBS','RELATEDNAMES2','EXTERNAL_COPYRIGHT_NOTICE')})
            facts=by_id[cid]['source_facts'];axes={}
            for axis in ('component','property','time_aspect','system','scale','method'):
                value=facts[axis]
                state='CONFLICTED' if value.startswith('CONFLICTED') else 'UNKNOWN' if value=='UNKNOWN' else 'KNOWN'
                axes[axis]={'state':state,'values':[value] if state=='KNOWN' else [],'resolved_value':value if state=='KNOWN' else None,
                            'provenance':'explicit' if state=='KNOWN' else 'unknown'}
            annotations.append({'case_id':cid,'track':'result','raw_input_sha256':fingerprint(case['input']),
                'axes':axes,'method_applicability':facts['method_applicability'],
                'method_applicability_provenance':'explicit' if cid=='FV2-01' else 'unknown',
                'method_applicability_evidence':{'source_field':'description','quote':'Method is not clinically distinguishing.'} if cid=='FV2-01' else None,
                'discovery_reference_codes':gold,'contrast_codes':contrast,'conditional_comparison_codes':conditional,
                'complete_reference_ranking_denominator':int(bool(gold)),
                'source_assertions':[{'value':'MCnc','source_field':'description','quote':'mass concentration'},
                                     {'value':'SCnc','source_field':'supporting_notes','quote':'substance concentration'}] if cid=='FV2-03' else [],
                'expected_workflow':'human-review candidate; no assignment' if cid=='FV2-01' else 'conflict preservation and clarification; eligibility withheld; no automatic draft' if cid=='FV2-03' else 'clarification; eligibility withheld; no automatic draft',
                'naming_limit':'Vitamin B12 source label is not an approved semantic alias for official Cobalamins; no target-specific alias added' if cid=='FV2-02' else None,
                'official_evidence':records})
    return {'version':VERSION,'status':'OWNER_APPROVED_SUPPLEMENTARY_ANNOTATIONS','release':settings.loinc_version,
        'adjudicated_client_date':'2026-12-06','approval_source_sha256':sha256(owner_instruction),'reviewer':'Project owner by explicit instruction; not external clinical adjudication',
        'raw_inputs_file':'evaluation/semantic_v2/validation_inputs.json','raw_inputs_file_sha256':sha256(root/'evaluation/semantic_v2/validation_inputs.json'),
        'historical_pending_source_labels_preserved':True,'original_frozen_references_modified':False,
        'annotations':annotations,'ranking_reference_tracks':1,'conditional_codes_are_not_gold':True,
        'official_csv_sha256':sha256(settings.source_dir/'Loinc.csv'),'database_sha256':sha256(settings.db_path),
        'attribution':ATTRIBUTION}
