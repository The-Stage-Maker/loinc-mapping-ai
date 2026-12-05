"""Controller-owned grounding errors. Never retain arbitrary response values/text."""
import re

RULE_IDS=frozenset('''CONTEXT_ID TRACK OUTCOME REFERENCE_UNKNOWN REFERENCE_TRACK REFERENCE_KIND
REFERENCE_CANDIDATE REFERENCE_AXIS CANDIDATE_DUPLICATE CANDIDATE_ALLOWLIST ELIGIBLE_COVERAGE
CLAIM_DUPLICATE EXCLUDED_AXIS COMPARISON_STATE EXCLUDED_SCORE UNEXPECTED_AXIS METHOD_OPTIONAL
EXCLUSION HARD_CONFLICT PAIR_ALLOWLIST PAIR_DIFFERENCE QUESTION_SET CONTEXT_AXIS'''.split())
CATALOG_RULE_IDS=frozenset({'CATALOG_UNKNOWN','CATALOG_SCOPE','CATALOG_DUPLICATE'})
ALL_RULE_IDS=RULE_IDS|CATALOG_RULE_IDS
CLAIMS=frozenset('AXIS_MATCH AXIS_COMPATIBLE AXIS_UNKNOWN AXIS_CONFLICT POINTS COVERAGE METHOD_OPTIONAL EXCLUDED HARD_CONFLICT'.split())
AXES=frozenset('component property time_aspect system scale method'.split())
KINDS=frozenset('profile method axis points coverage exclusion hard_conflict unresolved retrieval'.split())
CONTROLLED=CLAIMS|AXES|KINDS|frozenset('''order result MATCH COMPATIBLE UNKNOWN CONFLICT
ELIGIBLE_FOR_HUMAN_REVIEW INFORMATION_REQUIRED NO_ELIGIBLE_IN_POOL
current_context different_context eligible excluded unapproved present absent unique duplicate complete incomplete supported unsupported'''.split())
FIELDS=frozenset('claim_ids comparison_ids clarification_ids selection_id context_id mapping_type outcome candidate_reviews excluded_discussions candidate_code claims kind axis evidence_refs comparisons left_code right_code questions limitation_refs references index'.split())
CODE=re.compile(r'(?:[0-9]{1,8}-[0-9]|SYNTHETIC-[A-Z0-9-]{1,32})\Z')
AXIS_PATTERN='(?:component|property|time_aspect|system|scale|method)'
SUFFIX=rf'(?:profile:{AXIS_PATTERN}|method|retrieval|unresolved:(?:{AXIS_PATTERN}|panel|relationship:{AXIS_PATTERN})|(?:[0-9]{{1,8}}-[0-9]|SYNTHETIC-[A-Z0-9-]{{1,32}}):(?:{AXIS_PATTERN}|points|coverage|excluded|hard:[0-9]{{1,3}}))'
REF=re.compile(rf'(?:order|result):[0-9a-f]{{32}}:{SUFFIX}\Z')


class ReviewError(ValueError):
    pass


def sanitize_grounding(value):
    """Last-mile allowlist, also used before persistence. No exception messages/ctx."""
    if not isinstance(value,dict) or not isinstance(value.get('rule_id'),str) or value['rule_id'] not in {'GR.'+x for x in ALL_RULE_IDS}:
        return None
    def member(key,allowed):
        x=value.get(key);return x if isinstance(x,str) and x in allowed else None
    def identifier(key,pattern):
        x=value.get(key);return x if isinstance(x,str) and pattern.fullmatch(x) else None
    location=value.get('location');location=location if isinstance(location,list) else []
    result={'stage':'evidence_validation','rule_id':value['rule_id'],
        'claim_type':member('claim_type',CLAIMS),'candidate_id':identifier('candidate_id',CODE),
        'mapping_type':member('mapping_type',{'order','result'}),'reference_id':identifier('reference_id',REF),
        'location':[x if type(x) is int and 0<=x<=10000 or isinstance(x,str) and x in FIELDS else '[redacted]' for x in location[:16]],
        'expected':member('expected',CONTROLLED),'observed':member('observed',CONTROLLED),
        'disposition':'WITHHELD'}
    if 'selection_id' in value:
        identifier_value=value.get('selection_id')
        result['selection_id']=identifier_value if isinstance(identifier_value,str) and re.fullmatch(r'[ro][a-f0-9]{8}-[cxq][0-9]{3}',identifier_value) else None
    if 'selection_role' in value:
        result['selection_role']=member('selection_role',{'eligible','excluded','comparison','clarification'})
    return result


class GroundingError(ReviewError):
    def __init__(self,rule,context,location,*,claim=None,code=None,reference=None,expected=None,observed=None):
        if rule not in ALL_RULE_IDS:raise ValueError('Unknown controller grounding rule.')
        allowed={x.candidate.loinc_num for x in context.eligible+context.excluded}
        self.finding=sanitize_grounding({'rule_id':'GR.'+rule,'mapping_type':context.mapping_type,
            'location':location,'claim_type':claim,'candidate_id':code if code in allowed else None,
            'reference_id':reference if reference in context.references else None,
            'expected':expected,'observed':observed})
        super().__init__('Candidate review withheld: '+self.finding['rule_id'])
