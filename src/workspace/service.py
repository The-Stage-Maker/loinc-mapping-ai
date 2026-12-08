"""Minimal versioned adapter and case binding over the preserved project services."""
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path

from src.extraction import fingerprint
from src.models import AssayInput
from src.final_review import service as review_service
from src.semantic_extraction_v2_1.providers import development_cases, MockProvider
from src.semantic_extraction_v2_1.service import extract
from src.web_sources.contracts import SourceDocument, ImportPacket, PublishedMapping, SourceError
from src.web_sources.parser import prepare_html, prepare_manual, mapping_like
from src.web_sources.adapter import adapt, verify_packet, trace_quote
from src.web_sources.existing_mapping import investigate
from src.evidence_validation import quote_exists

VERSION='source-workspace-v1'
ROOT=Path(__file__).resolve().parents[2]
STRUCTURED=('component_hint','specimen','units','result_format','collection_timing','method','instrument','reagent_kit')


@dataclass(frozen=True)
class Bundle:
    assay_json: str
    receipt: ImportPacket
    field_sources: tuple[tuple[str,SourceDocument],...]
    workflow: str
    current_document: SourceDocument | None
    current_index: int | None
    demo_id: str | None = None
    revision: tuple[str,str,str] | None = None

    @property
    def assay(self):return AssayInput.model_validate_json(self.assay_json)
    @property
    def binding(self):return fingerprint([VERSION,asdict(self)])


def synthetic_page(name):
    if name not in ('normal','existing','missing','contradictory','components','adversarial','ambiguous'):
        raise SourceError('Unknown synthetic preview.')
    return prepare_html((ROOT/'tests/fixtures/web_sources'/(name+'.html')).read_bytes(),
                        retrieved_at='2026-12-07T00:00:00+00:00')


def prepare(data, *, page=None, selected=(), component=None, independent=False, scope=False,
            page_scope=False, rationale='', published_index=None, demo_id=None):
    selections=[]
    if page is not None and selected:selections.append((page,tuple(selected)))
    field_sources=[('local_name',prepare_manual(data['name'],source_type='independent_test_name'))] if data.get('name','').strip() else []
    for key,kind in [('directory','manual_directory'),('insert','package_insert_excerpt'),('extra','additional_technical_evidence')]:
        text=data.get(key,'')
        if text.strip():
            doc=prepare_manual(text,source_type=kind,title=kind.replace('_',' ').title())
            selections.append((doc,tuple(b.id for b in doc.blocks if b.selectable)))
            field_sources.append((key,doc))
    structured={k:data.get(k) or None for k in STRUCTURED}
    for k,v in structured.items():
        if v:
            if mapping_like(v):raise SourceError('Keep mapping codes/labels out of structured evidence.')
            field_sources.append((k,prepare_manual(v,source_type='structured_'+k)))
    if not selections and any(structured.values()):
        doc=prepare_manual('\n'.join(k+': '+v for k,v in structured.items() if v),source_type='structured_details')
        selections.append((doc,tuple(b.id for b in doc.blocks if b.selectable)))
    if not selections:raise SourceError('Provide at least one usable source; name-only manual search is still available.')
    # Empty/quarantined manual selections fail instead of silently using a code as evidence.
    receipt=adapt(tuple(selections),local_name=data.get('name',''),mapping_type=data.get('scope','result'),
                  component=component,independent_evidence_confirmed=independent,scope_confirmed=scope,
                  page_scope_confirmed=page_scope,rationale=rationale)
    assay=verify_packet(receipt).model_copy(update=structured)
    # Exact guided Mock fixtures retain their historical field identities and payload.
    # This path cannot substitute a canned result for a changed arbitrary input.
    if demo_id:
        case=next(c for c in development_cases() if c['id']==demo_id)
        expected=case['assay']
        if (page is None and data.get('name')==expected.local_name and data.get('scope')==expected.mapping_type
                and data.get('directory','')==expected.description and not data.get('insert','')
                and data.get('extra','')==(expected.supporting_notes or '')
                and all(structured[k]==getattr(expected,k) for k in STRUCTURED)):
            assay=expected
        else:demo_id=None
    current_doc=None;index=None
    if data.get('workflow')=='Existing Mapping Review':
        code=(data.get('code') or '').strip()
        if code:
            # Stored only in investigation metadata, never in AssayInput.
            from src.normalization import normalize_code
            code=normalize_code(code)
            current_doc=SourceDocument(None,None,'human-provided','manual_current_mapping','Current mapping',(),
                (PublishedMapping(code,'',component,'human entry','Human supplied current mapping; not reference truth'),),
                fingerprint(['manual mapping',code,component]),('Human supplied code is an investigation subject.',))
            index=0
        elif page is not None and published_index is not None:
            current_doc=page;index=published_index
            if page.mappings[index].component != component:
                raise SourceError('Choose a published code for this component.')
    bundle=Bundle(assay.model_dump_json(),receipt,tuple(field_sources),data.get('workflow','New Test Mapping'),
                  current_doc,index,demo_id,tuple(data.get('revision_'+k,'') for k in ('field','quote','why')) if data.get('revision_why') or data.get('revision_quote') else None)
    verify(bundle)
    return bundle


def verify(bundle):
    receipt_assay=verify_packet(bundle.receipt)
    assay=bundle.assay
    if assay.local_name!=receipt_assay.local_name or assay.mapping_type!=receipt_assay.mapping_type:
        raise SourceError('Source identity/scope changed; prepare the sources again.')
    if bundle.demo_id:
        expected=next(c['assay'] for c in development_cases() if c['id']==bundle.demo_id)
        if assay!=expected:raise SourceError('Guided fixture source has changed.')
    elif assay.description!=receipt_assay.description or assay.supporting_notes is not None:
        raise SourceError('Selected source text changed; prepare again.')
    if mapping_like(assay.local_name):raise SourceError('Use an independent test name.')
    for k in STRUCTURED:
        value=getattr(assay,k)
        if value and not any(field==k and any(b.text==value for b in doc.blocks) for field,doc in bundle.field_sources):
            raise SourceError('Structured evidence lost source identity.')
    return assay


def literal_sources(bundle,field,quote):
    verify(bundle)
    if not quote_exists(bundle.assay,field,quote):raise SourceError('Unanchored evidence.')
    if field=='description' and not bundle.demo_id:return trace_quote(bundle.receipt,field,quote)
    key={'description':'directory','supporting_notes':'extra'}.get(field,field)
    docs=[d for f,d in bundle.field_sources if f==key and any(quote in b.text for b in d.blocks)]
    if not docs:raise SourceError('Quote spans sources or lacks a literal source block.')
    return tuple(docs)


def validate_lineage(bundle, review):
    """A quote must resolve within one selected source, even inside description."""
    from src.semantic_extraction_v2_1.contracts import Known
    for profile in review.current.response.profiles:
        for reading in profile.readings:
            meaning=reading.meaning
            known=[meaning] if isinstance(meaning,Known) else list(getattr(meaning,'assertions',[]))
            for assertion in known:
                literal_sources(bundle,assertion.evidence.source_field,assertion.evidence.text)
            explanation=getattr(meaning,'explanation',None)
            quote=getattr(explanation,'evidence',None)
            if quote is not None:literal_sources(bundle,quote.source_field,quote.text)


def bind_review(bundle, review):
    verify(bundle)
    if review.current.assay != bundle.assay:raise SourceError('Review is stale for the selected sources.')
    validate_lineage(bundle,review)
    return replace(review,revision_note=VERSION+' source/component/workflow/current-mapping binding '+bundle.binding)


def analyze(bundle):
    verify(bundle)
    # No arbitrary-input Mock or live fallback.
    return bind_review(bundle,review_service.start(extract(MockProvider(bundle.demo_id),bundle.assay)))


def manual(bundle, previous=None):
    verify(bundle)
    snap=review_service.manual_snapshot(bundle.assay)
    if previous and previous.current.assay==bundle.assay:
        data=snap.response.model_dump(mode='json')
        for p in data['profiles']:
            old=next(q for q in previous.current.response.profiles if q.track==p['track'])
            p['notices']=[n.model_dump(mode='json') for n in old.notices]
        snap=replace(snap,response_json=review_service.Response.model_validate(data).model_dump_json())
        review=review_service.Review(previous.original,snap,(),previous.source_history,'',True)
    elif previous:
        if not bundle.revision:raise SourceError('Changed case evidence needs an authoritative quotation and update rationale, or an explicit new case.')
        field,quote,why=bundle.revision
        literal_sources(bundle,field,quote)
        review=review_service.revise_source(previous,bundle.assay,why,field,quote)
    else:review=review_service.start(snap,manual=True)
    return bind_review(bundle,review)


def compare(bundle,review,settings,track,confirmations,actions,query,mode='text'):
    verify(bundle)
    if review.current.assay!=bundle.assay:raise SourceError('Reviewed input no longer matches source receipt.')
    if review.revision_note!=VERSION+' source/component/workflow/current-mapping binding '+bundle.binding:
        raise SourceError('Source receipt or mapping subject changed.')
    validate_lineage(bundle,review)
    result=review_service.search(review,settings,track,confirmations,actions,query,mode=mode)
    existing=None
    if bundle.current_document is not None:
        existing=investigate(settings,bundle.current_document,bundle.current_index,component=bundle.receipt.component,
                             track=track,reviewed_profile=result['report'].profile,independent_evidence_binding=bundle.binding)
    return {'result':result,'existing':existing,'bundle_binding':bundle.binding,'review_binding':review.binding}


def downstream(bundle,review,saved,kind='alternatives'):
    if review.current.assay!=bundle.assay:raise SourceError('Reviewed input no longer matches source receipt.')
    if saved['bundle_binding']!=bundle.binding or saved['review_binding']!=review.binding:
        raise SourceError('Case/source review changed; compare again.')
    verify(bundle)
    validate_lineage(bundle,review)
    report,audit=review_service.for_downstream(saved['result'])
    if kind=='current':
        if saved['existing'] is None:raise SourceError('No current mapping to review.')
        report=saved['existing'].comparison
        from src.human_decision import checked_report
        checked_report(report)
    return report,audit
