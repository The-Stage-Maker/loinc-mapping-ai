"""Versioned provisional envelope around the unchanged finite-claim catalog engine."""
from dataclasses import dataclass,asdict
from typing import Literal
import json
from src.candidate_review import ReviewContext,build_review_context,ContextSnapshot
from src.claim_catalog import CatalogSnapshot,build_catalog,expand_selection,_all_selection
from src.extraction import fingerprint
from . import comparison as scope
from src.capstone_scope import ranking
from src.candidate_review import ReviewContext,Reference
from .policy import VERSION as NOTICE_POLICY

VERSION='source-resolution-catalog-context-v1'
ORIGIN='machine_validated_provisional'

class ProvisionalContext(ReviewContext):
    profile_origin:Literal['machine_validated_provisional']=ORIGIN

@dataclass(frozen=True)
class ProvisionalCatalog(CatalogSnapshot):
    @property
    def legacy(self):return ProvisionalContext.model_validate_json(self.legacy_json)

@dataclass(frozen=True)
class BoundContext:
    version:str
    case_binding:str
    clinical_binding:str
    track:str
    ranked_codes:tuple[str,...]
    legacy_json:str
    wire_json:str
    options_json:str
    @property
    def catalog(self):return ProvisionalCatalog(self.legacy_json,self.wire_json,self.options_json)
    @property
    def binding(self):return fingerprint(asdict(self))


def prepare(case,analysis,settings,index)->BoundContext|None:
    report,current,findings,notes,_=scope.validate_current(case,analysis,settings,index)
    if any(n['integrity_failure'] for n in notes):return None
    items=ranking.suitable(report)
    if not items:return None
    # A detached catalog projection selects the existing scope-ranked suitable set;
    # the original scoring report and original lexical ranks remain untouched.
    projection=report.model_copy(update={'shortlist':items})
    # Legacy builder's extraction_review enum is a structural compatibility label,
    # not a confirmation. No human tokens/attestations are created. Before storage
    # or transmission BOTH the context and wire receive the honest new origin.
    shape=build_review_context(projection,profile_origin='extraction_review')
    value=shape.context.model_dump(mode='json')
    # Advisory discovery is allowed with explicit unresolved concerns. No finite
    # claim can resolve them, and the final decision guard rechecks them separately.
    for note in notes:
        if not note['approval_blocked']:continue
        key='concern:'+fingerprint([NOTICE_POLICY,note['notice_index'],note['evidence_json']])
        axis=note['axis'] if note['axis'] in ('component','property','time_aspect','system','scale','method') else None
        value['references'][key]=Reference(kind='unresolved',mapping_type=report.profile.mapping_type,axis=axis).model_dump(mode='json')
        detail=json.loads(note['evidence_json'])['notice'].get('detail')
        value['unresolved'][key]='Unresolved model comment; not a verified laboratory fact and blocks final approval: '+(detail or 'Investigate the stated concern against the source.')
    shape=ContextSnapshot(ReviewContext.model_validate(value).model_dump_json())
    built=build_catalog(shape)
    value=shape.context.model_dump(mode='json');value['profile_origin']=ORIGIN
    value['context_id']=fingerprint([VERSION,value])
    provisional=ProvisionalContext.model_validate(value)
    wire=built.wire
    wire.update(profile_origin=ORIGIN,provisional_context_version=VERSION,ranking_policy=ranking.VERSION,
                ranked_codes=[x.candidate.loinc_num for x in items],notice_policy=NOTICE_POLICY,approval_blocked=scope.material(findings,notes),human_confirmed=False)
    # No receipt timestamps or UI revisions in canonical paid-request identity.
    wire['context_id']=fingerprint([VERSION,{k:v for k,v in wire.items() if k!='context_id'}])
    catalog=ProvisionalCatalog(provisional.model_dump_json(),json.dumps(wire,ensure_ascii=False,separators=(',',':')),built.options_json)
    expand_selection(catalog,_all_selection(catalog)) # unchanged grounding validator
    return BoundContext(VERSION,case.binding,analysis.clinical_binding,report.profile.mapping_type,
                        tuple(x.candidate.loinc_num for x in items),catalog.legacy_json,catalog.wire_json,catalog.options_json)
