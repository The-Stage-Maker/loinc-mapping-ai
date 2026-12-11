"""Professional wording from validated finite selections, never model prose or IDs."""
from src.capstone import presentation as view
from src.claim_catalog import CatalogSelection,expand_selection

MESSAGES={
 'unavailable':'AI candidate review is unavailable for this analysis. The characteristic comparison remains available; no AI review finding has been applied.',
 'pending':'AI candidate review is awaiting separate approval. The characteristic comparison remains available; no AI review finding has been applied.',
 'unsuitable':'AI candidate review was not requested because the current evidence does not support a suitable review context. Resolve the limitations shown below.',
 'failed':'AI candidate review could not be completed or validated. The characteristic comparison remains available; no AI review finding has been applied. No automatic retry.',
 'complete':'AI review highlights supported findings for your consideration. It does not approve a mapping or change candidate suitability.',
 'demo':'Demonstration findings use simulated selection, not Live AI. Your review and final decision are still required.'}


def findings(state,code):
    if not state or not state.result or not state.context:return []
    catalog=state.context.catalog
    selection=CatalogSelection.model_validate_json(state.result.selection_json)
    expand_selection(catalog,selection)
    group=next((x for x in selection.candidate_reviews+selection.excluded_discussions if x.candidate_code==code),None)
    if not group:return []
    item=next(x for x in catalog.legacy.eligible+catalog.legacy.excluded if x.candidate.loinc_num==code)
    lines=[]
    for identifier in group.claim_ids:
        option=catalog.options[identifier];axis=option['axis'];kind=option['kind']
        if axis:
            comp=next(c for c in item.comparisons if c.axis==axis)
            lines.append(view.explanation(comp,confirmed=any(h.axis==axis for h in item.hard_conflicts)))
        elif kind=='METHOD_OPTIONAL':lines.append('Method identity remains unknown. The source explicitly states that Method is not clinically distinguishing for this test.')
        elif kind=='POINTS':lines.append(f'The unchanged characteristic comparison gives {item.weighted_score:g}/{item.score_max:g} experimental points; these are not clinical confidence or approval.')
        elif kind=='COVERAGE':lines.append(f'{item.compared_axes}/6 characteristics were compared. Coverage does not establish mapping correctness.')
        elif kind=='EXCLUDED':lines.extend(view.limitations(item,catalog.legacy.profile))
    return list(dict.fromkeys(lines))


def differences(state):
    if not state.result or not state.context:return []
    catalog=state.context.catalog;selected=CatalogSelection.model_validate_json(state.result.selection_json)
    expand_selection(catalog,selected)
    result=[]
    for identifier in selected.comparison_ids:
        option=catalog.options[identifier];axis=option['axis']
        a,b=[next(x.candidate for x in catalog.legacy.eligible if x.candidate.loinc_num==c) for c in option['codes']]
        result.append(f'{view.LABELS[axis]} differs: {a.loinc_num} — {a.long_common_name}: {view.value(axis,getattr(a,axis),official=True)}; {b.loinc_num} — {b.long_common_name}: {view.value(axis,getattr(b,axis),official=True)}. This difference alone does not establish which code fits the test.')
    return result
