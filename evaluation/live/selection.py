"""Source-only frozen selection; never imports B/C result artifacts."""
import hashlib
from src.extraction import fingerprint

def select_subset(cases,references,rules):
    seed=rules['live_subset']['seed'];refs={(r.case_id,r.track):r for r in references.annotations}
    groups={'pair1':[],'pair2':[]};exclusions=[]
    for c in cases.cases:
        if c.input.mapping_type!='result':
            exclusions.append({'case_id':c.case_id,'reason':'Not result-only; no silent extra tracks'});continue
        r=refs[(c.case_id,'result')]
        if not r.acceptable_codes:
            exclusions.append({'case_id':c.case_id,'reason':'No established reference'});continue
        h=hashlib.sha256((seed+c.case_id).encode()).hexdigest()
        row={'case_id':c.case_id,'track':'result','hash':h,'stratum':r.stratum,'raw_sha256':fingerprint(c.input),'expected_escalation':r.expected_escalation}
        if r.stratum=='straightforward' and not r.expected_escalation:groups['pair1'].append(row)
        elif r.stratum in ('distinctions','missing','contradictory'):groups['pair2'].append(row)
        else:exclusions.append({'case_id':c.case_id,'reason':'Outside predeclared strata/clarification filters'})
    groups={k:sorted(v,key=lambda x:(x['hash'],x['case_id'])) for k,v in groups.items()}
    if not all(groups.values()):raise ValueError('Original rules do not produce both pairs; owner resolution required')
    selected=[groups['pair1'][0],groups['pair2'][0]]
    if selected[0]['case_id']==selected[1]['case_id']:raise ValueError('Nonunique pairs')
    optional=sorted((x for x in selected if not x['expected_escalation']),key=lambda x:(x['hash'],x['case_id']))
    return {'seed':seed,'algorithm':'SHA256(seed+case_id), ascending hex/case_id; source annotations only',
            'eligible_order':groups,'selected':selected,'exclusions':exclusions,
            'optional_E':optional[0] if optional else None,
            'status':'preselected; E disabled; no execution approval'}
