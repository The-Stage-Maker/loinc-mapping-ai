"""Professional communication only. No comparisons, eligibility or decisions are changed."""
from src.workspace.presentation import category,ELIGIBLE,NON_ACTIVE,INCOMPATIBLE

LABELS={'component':'Component','property':'Property','time_aspect':'Time','system':'System / specimen','scale':'Scale','method':'Method','method_applicability':'Method applicability',
        'mapping_type':'Mapping scope (Order / Result)','component_hint':'Component','specimen':'Specimen','units':'Units','result_format':'Result format','collection_timing':'Collection timing','instrument':'Instrument','reagent_kit':'Reagent kit','local_name':'Test name','description':'Test information','supporting_notes':'Additional information','typical_answers':'Possible answers'}
STATES={'MATCH':'Same meaning','COMPATIBLE':'Compatible','UNKNOWN':'Not established','CONFLICT':'Disagrees'}
WORDS={'property':{'MCnc':'mass concentration','SCnc':'substance concentration'},'time_aspect':{'Pt':'Point in time','Stdy^mean':'Mean over a study period','point in time':'Single-point measurement'},'system':{'Ser/Plas':'serum or plasma','Ser':'serum','Plas':'plasma'},'scale':{'Qn':'quantitative','Ord':'ordinal','Nom':'nominal'}}


def value(axis,raw,*,official=False):
    if raw is None or raw=='':return 'Not specified in this code' if official else 'Not supplied'
    expanded=WORDS.get(axis,{}).get(raw)
    return expanded[0].upper()+expanded[1:]+' ('+raw+')' if expanded else raw


def rows(item):
    return [{'Characteristic':LABELS[c.axis],'Supplied test':value(c.axis,c.local.value)+(' (inferred)' if c.local.provenance=='inferred' else ''),'LOINC definition':value(c.axis,c.candidate_value,official=True),'Comparison':STATES[c.state]} for c in item.comparisons]


def explanation(c,*,confirmed=False):
    label=LABELS[c.axis];local=value(c.axis,c.local.value);official=value(c.axis,c.candidate_value)
    if c.state=='MATCH':return f'Both the supplied test information and this LOINC code describe {label.lower()} as {official}.'
    if c.state=='COMPATIBLE':return f'{label}: the supplied description ({local}) is compatible with the code definition ({official}) in this comparison. The descriptions are not identical; check that the definition applies to this test.'
    if c.state=='CONFLICT':return f'{label} disagrees: the supplied test describes {local}, while the code describes {official}. '+('This confirmed difference prevents accepting the code.' if confirmed else 'Resolve this difference before selecting the code.')
    if c.local.value is None:return f'{label} is not established from the supplied information. Clarify it if it distinguishes the candidate codes.'
    if c.candidate_value in (None,''):return f'{label}: the supplied test describes {local}, but this code does not specify a value. Agreement is not established; no re-entry of the supplied information is needed.'
    return f'{label}: the supplied test describes {local}, while this code describes {official}. The current system has not established their compatibility, despite both values being available. No additional test information is requested for this comparison limitation. This is not a confirmed incompatibility, and the unresolved candidate is not treated as suitable.'


def limitations(item,profile=None):
    messages=[]
    status=category(item,verified=True,approval_blocked=False)
    if status==NON_ACTIVE:messages.append(f'This code has status {item.candidate.status}. It cannot be accepted here; review its official status and any MapTo information.')
    for h in item.hard_conflicts:
        c=next(c for c in item.comparisons if c.axis==h.axis)
        messages.append(explanation(c,confirmed=True))
    for c in item.comparisons:
        if c.axis!='method' and c.state=='UNKNOWN':messages.append(explanation(c))
    inferred=[LABELS[c.axis] for c in item.comparisons if c.axis!='method' and c.local.provenance=='inferred']
    if inferred:messages.append('Source confirmation is still needed for inferred '+', '.join(inferred)+'.')
    optional=profile is not None and profile.method_distinguishing=='no' and profile.method.value is None and not item.candidate.method
    if item.comparisons[-1].state=='UNKNOWN' and not optional:
        messages.append(explanation(item.comparisons[-1]))
        if profile is not None and profile.method_distinguishing=='unknown':messages.append('Whether Method distinguishes this test has not been established. This can affect which code is appropriate.')
    if any('Panel/' in x for x in item.review_reasons):messages.append('Panel membership needs separate supporting evidence before this code can be selected.')
    if not item.eligible_for_shortlist and not messages:messages.append('This code is not ready for selection. Review the remaining differences and requirements before deciding.')
    return list(dict.fromkeys(messages))


def assessment(item,*,blocked=False):
    if blocked:return 'The supplied evidence needs clarification before the current mapping can be judged. Review the issues below.'
    state=category(item,verified=True,approval_blocked=False)
    if state==ELIGIBLE:return 'The supplied information provisionally supports retaining this mapping. Review the definition and evidence before your final decision.'
    if state==NON_ACTIVE:return f'The current mapping is {item.candidate.status}. Investigate its status and official MapTo information before deciding.'
    if state==INCOMPATIBLE:return 'The current mapping has confirmed differences from the supplied test information. Review those differences and any supported alternatives.'
    missing=any(c.state=='UNKNOWN' and c.local.value is None for c in item.comparisons if c.axis!='method')
    return 'There is not enough established agreement to judge the current mapping. '+('Clarify the characteristics that were not established from the source.' if missing else 'The supplied and official descriptions differ; the system has not established their compatibility. No re-entry of the same information is needed.')+' The questioned mapping is not necessarily incorrect.'


def finding_message(finding):
    axis=LABELS.get(finding['axis'],'Test information');rule=finding.get('rule','')
    if 'CONSISTENCY' in rule or 'CONTRADICTION' in rule:return axis+': the supplied information is contradictory. Reconcile the source descriptions before using this characteristic.'
    if rule.startswith(('TRACK.','SOURCE.','QUOTE.')):return axis+': the supporting passage or its Order / Result scope could not be verified. Check the original evidence before deciding.'
    return axis+': the interpretation is not adequately supported by its source. Clarify the test information before using it.'


def concern_message(note):
    axes=note['blocked_axes']
    if 'all' in axes or len(axes)>=7:return 'A concern about the overall interpretation remains unresolved. Check the original evidence and the full concern before making a decision.'
    names=', '.join(dict.fromkeys(LABELS.get(a,a) for a in axes))
    return names+': a concern remains unresolved and may change which code is appropriate. Review its full explanation and obtain source evidence that resolves it.'


def missing_message(axis):
    name=LABELS.get(axis,{'method applicability (clinically distinguishing or not)':'whether Method is clinically distinguishing','clinically distinguishing method':'the clinically distinguishing Method'}.get(axis,axis))
    return 'Clarify '+name+': this information can distinguish candidate codes. Supply supporting test information; missing information is not a confirmed mismatch or justification for a new term.'


def readiness_message(blocker):
    prefix,_,detail=blocker.partition(':')
    if prefix=='ESSENTIAL_INFORMATION_MISSING':
        labels=[]
        for item in detail.strip().split(', '):labels.append(LABELS.get(item,{'local test name (template F)':'Test name','test description (template J)':'Test description','supported Method applicability/identity':'whether Method distinguishes the test and, if so, which Method','confirm inferred Method':'source evidence establishing Method','independent panel membership investigation':'panel membership evidence','units or explicit supported non-applicability (template K)':'reported units or evidence that units do not apply','resolve contradictory units applicability':'whether units apply','resolve draft units/profile evidence inconsistency':'agreement between reported units and Property'}.get(item,'the remaining test information')))
        return 'Before preparing a draft, supply or resolve: '+', '.join(labels)+'.'
    return {'EXISTING_ELIGIBLE_CANDIDATE':'A sufficiently supported existing code is available. Review it before considering a new-term request.',
        'INVESTIGATION_REQUIRED':'Review the remaining candidate differences and explain why the closest terms do not fit before preparing a draft.',
        'MAPTO_REVIEW_REQUIRED':'Review the official MapTo relationships and the target-code comparisons before preparing a draft. A relationship is not an automatic replacement.',
        'HUMAN_REVIEW_REQUIRED':'Record your new-term investigation decision and confirm that draft preparation is appropriate, with a reason.',
        'TEMPLATE_REVIEW_REQUIRED':'The official submission template could not be verified. Resolve the template issue before creating a draft.'}.get(prefix,'Draft preparation is blocked by an unresolved requirement. Check the evidence and outstanding requirements before continuing.')


def decision_message(outcome,code,current_code):
    if outcome=='ACCEPT_EXISTING_CANDIDATE':return ('Your decision to retain the current mapping ' if code==current_code else 'Your selection of ')+(code or '')+' has been recorded. No code was assigned automatically.'
    return {'REQUEST_CLARIFICATION':'Your request for additional information has been recorded.',
        'INVESTIGATE_FURTHER':'Your decision to continue investigating has been recorded.',
        'CONSIDER_NEW_TERM':'Your decision to investigate a new-term request has been recorded. A draft still requires the checks below.'}.get(outcome,'Your decision has been recorded.')

ANALYSIS_FAILURE='Analysis could not be completed; no mapping was selected. Check the supplied information or use test-name search. In Demo mode, load the sample before analyzing; other tests need approved Live analysis. The request will not retry automatically.'


def source_error(error):
    text=str(error)
    if 'test name' in text:return 'Enter a test name without a LOINC code and choose Order, Result or Both.'
    if 'component' in text and ('Select' in text or 'selected' in text):return 'Choose the resultable component being mapped and provide the information that applies to that component.'
    if 'mapping identifier' in text or 'mapping label' in text:return 'Keep currently assigned LOINC codes and proposed mappings separate from the laboratory evidence. Put the current code in its own field and supply the independent test characteristics below.'
    if 'usable evidence' in text:return 'Add laboratory test information, an insert excerpt or supporting technical information. With only a name, use test-name search.'
    if 'excerpt' in text:return 'The supplied information is too long. Choose a shorter relevant passage without omitting important limitations.'
    if 'current LOINC' in text:return 'Enter the current LOINC code for the mapping you want to review.'
    if 'URL' in text or 'directory' in text.lower():return 'Check the Test Page Link. Only a detail page from the configured Test Directory is supported; manual information can be used without a link.'
    return 'The test information could not be used. Check the name, selected scope and evidence, or load the Demo sample. No mapping was selected.'


SCOPE_LABELS={'order':'Order Code','result':'Component Code (Result)','both':'Both — Order and Component'}
INTENDED_USE={'Order':'Order Code','Observation':'Component Code (Result)','Both':'Order and Result'}


def scope_label(scope):return SCOPE_LABELS.get(scope,scope)


def intended_use(raw):
    return INTENDED_USE.get(raw,raw+' (official value; alignment not established)' if raw else 'Not supplied in this release')


def scope_assessment(requested,raw):
    """Intended-use display only; never an eligibility, ordering or score rule."""
    if raw not in INTENDED_USE:return 'Intended-use alignment is not established from this metadata. No interpretation is inferred; semantic suitability must be assessed separately.'
    if requested in ('order','result'):
        aligns=raw=='Both' or raw=={'order':'Order','result':'Observation'}[requested]
        if aligns:return 'Consistent with the requested '+('order' if requested=='order' else 'result')+'-mapping scope. This does not establish agreement on the six clinical characteristics.'
        return 'The official intended use differs from the requested mapping scope. This alone does not exclude the code; consider it alongside the clinical characteristics before deciding.'
    return 'Order and Result must be assessed independently. Intended-use metadata alone does not establish suitability for both.'


def draft_rows(profile):
    return [{'Characteristic':LABELS[a],'Proposed value':value(a,getattr(profile,a).value)} for a in ('component','property','time_aspect','system','scale','method')]


def draft_units(assay,track):
    """Literal display prefill from the existing scope validator, never another track."""
    import re
    from src.semantic_extraction_v2_1.validation import scope_ok
    if assay.units and scope_ok(assay,track,'units',assay.units):return assay.units
    units=list(dict.fromkeys(m[1] for m in re.finditer(r'\bUnits are ([A-Za-z0-9/µμ.%]+)\.',assay.description)
                             if scope_ok(assay,track,'description',m[0])))
    return units[0] if len(units)==1 else ''
