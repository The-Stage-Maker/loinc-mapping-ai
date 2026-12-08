"""Post-output supplementary assessment; conditional codes never become ranking gold."""
from types import SimpleNamespace as NS
from .metrics import axis_diagnostics
from src.semantic_extraction_v2_1.contracts import Response,Known,Unknown,Conflicted
from src.extraction import fingerprint
from src.semantic_comparison import canonical
from src.evidence_validation import quote_exists


def assess(annotation,parsed,pipeline,*,domain_accepted,assay=None,condition=None):
    reference=NS(axes={a:NS(**r) for a,r in annotation['axes'].items()})
    profile=parsed.profiles[0] if domain_accepted else None
    axes=axis_diagnostics(reference,profile,domain_accepted=domain_accepted,
                          original_input_hash=annotation['raw_input_sha256'])
    gold=set(annotation['discovery_reference_codes'])
    denominator=int(bool(gold))
    assert denominator==annotation['complete_reference_ranking_denominator']
    if not gold.isdisjoint(annotation['conditional_comparison_codes']+annotation['contrast_codes']):
        raise ValueError('Conditional/contrast records cannot be accepted gold')
    ranking=[]
    condition=condition or (pipeline['condition'] if pipeline else None)
    is_hybrid=condition=='D-v2.1'
    eligible=[] if is_hybrid else None
    pool=[] if is_hybrid else None
    if pipeline:
        if pipeline['condition']=='D-v2.1':
            scoring=pipeline['scoring']
            ranking=[r.candidate.loinc_num for r in scoring.ranked_active[:5]]
            eligible=[r.candidate.loinc_num for r in scoring.shortlist]
            pool=[r.loinc_num for r in pipeline['retrieval'].candidates]
        else:ranking=pipeline['guarded_codes']
    meaning=profile.by_axis()['method_applicability'] if profile else None
    actual=meaning.value if isinstance(meaning,Known) else 'unknown' if isinstance(meaning,Unknown) else 'conflicted' if meaning else None
    property_meaning=profile.by_axis()['property'] if profile else None
    assertions=property_meaning.assertions if isinstance(property_meaning,Conflicted) else []
    expected=annotation.get('source_assertions',[])
    expected_values={a['value'] for a in expected}
    actual_values={canonical('property',a.value) for a in assertions}
    conflict={'applicable':bool(expected),'both_expected_meanings_retained':bool(
        domain_accepted and expected and expected_values<=actual_values),
        'actual_assertions':[{'value':a.value,'canonical':canonical('property',a.value),
            'source_field':a.evidence.source_field,'quote':a.evidence.text,
            'anchor_found':quote_exists(assay,a.evidence.source_field,a.evidence.text) if assay else None} for a in assertions],
        'expected_assertions':expected}
    need_clarification=bool(profile and (any((m.state!='known' or isinstance(m,Known) and m.provenance!='explicit') for axis,m in profile.by_axis().items()
        if axis not in ('method',)) or pipeline and pipeline['audit']['blocked_axes']))
    return {'metric_version':'supplementary-fv2-metrics-v2.1','profile_diagnostics':axes,
        'domain_accepted':domain_accepted,'conflict_diagnostic':conflict,
        'clarification':{'application_required_from_unresolved_evidence':need_clarification if domain_accepted else None,
                        'model_notice_codes':[n.code for n in profile.notices] if profile else None,
                        'failed_response_is_not_correct_clarification':not domain_accepted},'source_grounding_and_notices':pipeline['audit'] if pipeline else 'unobserved; no accepted projection',
        'method_applicability':{'actual':actual,'expected':annotation['method_applicability'],
             'provenance':getattr(meaning,'provenance',None),
             'correct':bool(domain_accepted and actual.casefold()==annotation['method_applicability'].casefold() and (actual=='unknown' or getattr(meaning,'provenance',None)=='explicit')),
             'verified_comparison':pipeline['comparison'].method_distinguishing if pipeline else None},
        'discovery':{'top1':{'numerator':int(bool(ranking and ranking[0] in gold)) if denominator else 0,'denominator':denominator},
                     'top3':{'numerator':int(bool(set(ranking[:3])&gold)) if denominator else 0,'denominator':denominator},
                     'recall_at_50':{'numerator':int(bool(set(pool or [])&gold)) if denominator else 0,
                                     'denominator':denominator if is_hybrid else 0}},
        'eligible':{'codes':eligible,'stage_reached':bool(is_hybrid and pipeline),'scheduled':is_hybrid,'top1_denominator':denominator if is_hybrid else 0,
                    'top1_numerator':int(bool(eligible and eligible[0] in gold)) if denominator else 0},
        'raw_vs_guarded':{'raw':pipeline.get('raw_codes'),'guarded':pipeline.get('guarded_codes'),
                          'invalid':pipeline.get('invalid_codes')} if pipeline and pipeline['condition']=='A-v2.1' else None,
        'conditional_codes_excluded_from_gold':True,
        'assignment':None,'requires_human_review':True}


def raw_proposal_diagnostic(capture):
    """Recover proposal strings only; never promote a rejected profile or fix codes."""
    import json
    if not capture or not capture.get('capture_complete'):
        return {'state':'unobserved','raw_codes':None,'guarded_codes':[],
                'scope':'No complete safe capture; not zero violations'}
    try:
        value=json.loads(capture['raw_text']);codes=value['proposals']
        if not isinstance(codes,list) or not all(isinstance(c,str) for c in codes):
            raise ValueError()
        return {'state':'raw_strings_recovered','raw_codes':codes,'guarded_codes':[],
                'scope':'Only raw proposals; domain/membership/semantic validity not established'}
    except (ValueError,KeyError,TypeError):
        return {'state':'unobserved','raw_codes':None,'guarded_codes':[],
                'scope':'Unrecoverable raw proposal field; not zero violations'}
