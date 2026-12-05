"""Version 2: immutable supported options, constrained selection, v1 grounding bridge."""
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal,Union,Protocol
from pydantic import Field,create_model
from src.candidate_review import (ContextSnapshot,CandidateReviewResponse,Strict,
    validate_review,ReviewError)
from src.extraction import fingerprint
from src.grounding_diagnostics import GroundingError,sanitize_grounding
from src.scoring_models import AXES
from src.llm.base import ProviderReply

VERSION='claim_catalog_v2'
PROMPT_VERSION='candidate_review_v2'
PROMPT_PATH=Path(__file__).resolve().parents[1]/'prompts/candidate_review_v2.txt'
MAX_CONTEXT_BYTES=128000


class CandidateSelection(Strict):
    candidate_code:str
    claim_ids:list[str]=Field(min_length=1,max_length=12)


class CatalogSelection(Strict):
    context_id:str
    mapping_type:Literal['order','result']
    outcome:Literal['ELIGIBLE_FOR_HUMAN_REVIEW','INFORMATION_REQUIRED','NO_ELIGIBLE_IN_POOL']
    candidate_reviews:list[CandidateSelection]=Field(max_length=5)
    excluded_discussions:list[CandidateSelection]=Field(max_length=3)
    comparison_ids:list[str]=Field(max_length=10)
    clarification_ids:list[str]=Field(max_length=16)
    requires_human_review:Literal[True]


@dataclass(frozen=True)
class CatalogSnapshot:
    legacy_json:str
    wire_json:str
    options_json:str
    @property
    def legacy(self):return ContextSnapshot(self.legacy_json).context
    @property
    def wire(self):return json.loads(self.wire_json)
    @property
    def options(self):return json.loads(self.options_json)


class CatalogError(GroundingError):
    def __init__(self,rule,snapshot,loc,*,option_id=None,code=None,expected=None,observed=None):
        super().__init__(rule,snapshot.legacy,loc,code=code,expected=expected,observed=observed)
        selected=snapshot.options.get(option_id,{})
        self.finding=sanitize_grounding({**self.finding,'selection_id':option_id if option_id in snapshot.options else None,
            'claim_type':selected.get('kind'),'selection_role':selected.get('role')})


def build_catalog(source:ContextSnapshot)->CatalogSnapshot:
    c=source.context
    # Reuse controller-owned scoring records only. v1 catalog is local, never sent.
    canonical=c.model_dump(mode='json');canonical.pop('context_id')
    canonical['references']=list(canonical['references'].values());canonical['unresolved']=list(canonical['unresolved'].values())
    scope=('r' if c.mapping_type=='result' else 'o')+fingerprint([VERSION,canonical])[:8]
    options={};catalog={};candidates={};comparisons={};rules={};sources=[]
    counters={'c':0,'x':0,'q':0}
    def ref(kind,code=None,axis=None,index=None):
        return next(k for k,v in c.references.items() if (v.kind,v.candidate_code,v.axis,v.index)==(kind,code,axis,index))
    def add(role,codes,kind,axis,support,legacy):
        letter='x' if role=='comparison' else 'q' if role=='clarification' else 'c'
        counters[letter]+=1
        identifier=f'{scope}-{letter}{counters[letter]:03}'
        options[identifier]={'role':role,'codes':codes,'kind':kind,'axis':axis,'legacy':legacy}
        catalog[identifier]={'role':role,'candidates':codes,'kind':kind,'axis':axis,'support':support}
    for role,items in [('eligible',c.eligible),('excluded',c.excluded)]:
        for item in items:
            code=item.candidate.loinc_num
            candidates[code]={'official':item.candidate.model_dump(mode='json'),'role':role,
                'points':item.weighted_score,'maximum_points':item.score_max,'coverage':item.compared_axes,
                'eligible':item.eligible_for_shortlist,'reasons':item.review_reasons,
                'hard_conflicts':[h.model_dump(mode='json') for h in item.hard_conflicts]}
            comparisons[code]={}
            for comp in item.comparisons:
                url_ids=[]
                for url in comp.rule_sources:
                    if url not in sources:sources.append(url)
                    url_ids.append(sources.index(url))
                rule={'rule_id':comp.rule_id,'explanation':comp.explanation,'basis':comp.rule_basis,'source_indices':url_ids}
                rule_key=next((k for k,v in rules.items() if v==rule),None) or 'p'+str(len(rules)+1)
                rules[rule_key]=rule
                comparisons[code][comp.axis]={'state':comp.state,'rule':rule_key,
                    'local_axis':comp.axis,'official_axis':comp.axis}
                if role=='eligible':
                    claim={'kind':'AXIS_'+comp.state,'axis':comp.axis,'evidence_refs':[ref('axis',code,comp.axis)]}
                    add(role,[code],claim['kind'],comp.axis,['comparisons',code,comp.axis],claim)
            if role=='eligible':
                for kind in ['POINTS','COVERAGE']:
                    add(role,[code],kind,None,['candidates',code],{'kind':kind,'axis':None,'evidence_refs':[ref(kind.lower(),code)]})
                if c.profile.method_distinguishing=='no' and c.profile.method.value is None and not (item.candidate.method or '').strip():
                    add(role,[code],'METHOD_OPTIONAL',None,['profile','method_context_evidence'],
                        {'kind':'METHOD_OPTIONAL','axis':None,'evidence_refs':[ref('method')]})
            else:
                add(role,[code],'EXCLUDED',None,['candidates',code,'reasons'],{'kind':'EXCLUDED','axis':None,'evidence_refs':[ref('exclusion',code)]})
                for i,conflict in enumerate(item.hard_conflicts):
                    add(role,[code],'HARD_CONFLICT',conflict.axis,['candidates',code,'hard_conflicts',i],
                        {'kind':'HARD_CONFLICT','axis':conflict.axis,'evidence_refs':[ref('hard_conflict',code,conflict.axis,i)]})
    for i,left in enumerate(c.eligible):
        for right in c.eligible[i+1:]:
            a=left.candidate.loinc_num;b=right.candidate.loinc_num
            for axis in AXES:
                if getattr(left.candidate,axis)!=getattr(right.candidate,axis):
                    add('comparison',[a,b],'DIFFERENCE',axis,[['candidates',a,'official',axis],['candidates',b,'official',axis]],
                        {'left_code':a,'right_code':b,'axis':axis,'evidence_refs':[ref('axis',a,axis),ref('axis',b,axis)]})
    unresolved={}
    for key,text in c.unresolved.items():
        add('clarification',[],'CLARIFICATION',c.references[key].axis,['unresolved'],{'evidence_refs':[key]})
        key_id=next(reversed(options));unresolved[key_id]=text
        catalog[key_id]['support']=['unresolved',key_id]
    wire={'contract_version':VERSION,'context_id':fingerprint([VERSION,c.context_id]),'mapping_type':c.mapping_type,
        'loinc_version':c.loinc_version,'profile':c.profile.model_dump(mode='json'),'profile_origin':c.profile_origin,
        'candidates':candidates,'comparisons':comparisons,'rules':rules,'rule_sources':sources,
        'catalog':catalog,'unresolved':unresolved,'outcome':c.outcome,
        'retrieval':{'query':c.retrieval_query,'strategy':c.retrieval_strategy,'limited':c.retrieval_limited,
            'pool_count':c.supplied_pool_count,'omitted':c.omitted_from_context_count,'limitations':c.limitations},
        'policy_versions':{'rules':c.rules_version,'scoring':c.scoring_version},
        'source_semantics':'Local evidence is profile[axis]; official values are candidates[code].official[axis]. Comparisons reference shared rules; Method context is profile.method_context_evidence. Official source is the pinned local LOINC release.'}
    identity_content={k:v for k,v in wire.items() if k!='context_id'}
    wire['context_id']=fingerprint([VERSION,c.context_id,identity_content])
    text=json.dumps(wire,ensure_ascii=False,separators=(',',':'))
    if len(text.encode())>MAX_CONTEXT_BYTES:raise ReviewError('Catalog context exceeds the byte bound; nothing truncated.')
    snapshot=CatalogSnapshot(source.context_json,text,json.dumps(options,separators=(',',':')))
    # Prove each catalog option is a supported v1 claim independently of model selection.
    baseline=_all_selection(snapshot)
    expand_selection(snapshot,baseline)
    differences=[k for k,v in options.items() if v['role']=='comparison']
    for offset in range(10,len(differences),10):
        expand_selection(snapshot,baseline.model_copy(update={'comparison_ids':differences[offset:offset+10]}))
    return snapshot


def _all_selection(snapshot):
    c=snapshot.legacy;options=snapshot.options
    return CatalogSelection(context_id=snapshot.wire['context_id'],mapping_type=c.mapping_type,outcome=c.outcome,
        candidate_reviews=[CandidateSelection(candidate_code=x.candidate.loinc_num,claim_ids=[k for k,v in options.items() if v['role']=='eligible' and v['codes']==[x.candidate.loinc_num]]) for x in c.eligible],
        excluded_discussions=[CandidateSelection(candidate_code=x.candidate.loinc_num,claim_ids=[k for k,v in options.items() if v['role']=='excluded' and v['codes']==[x.candidate.loinc_num]]) for x in c.excluded],
        comparison_ids=[k for k,v in options.items() if v['role']=='comparison'][:10],
        clarification_ids=[k for k,v in options.items() if v['role']=='clarification'],requires_human_review=True)


def expand_selection(snapshot:CatalogSnapshot,response:CatalogSelection)->CandidateReviewResponse:
    c=snapshot.legacy;wire=snapshot.wire;options=snapshot.options
    def fail(rule,loc,**meta):raise CatalogError(rule,snapshot,loc,**meta)
    if response.context_id!=wire['context_id']:fail('CONTEXT_ID',['context_id'],expected='current_context',observed='different_context')
    if response.mapping_type!=c.mapping_type:fail('TRACK',['mapping_type'],expected=c.mapping_type,observed=response.mapping_type)
    if response.outcome!=c.outcome:fail('OUTCOME',['outcome'],expected=c.outcome,observed=response.outcome)
    def select(ids,role,codes,loc):
        values=[];seen=set()
        for i,key in enumerate(ids):
            if key not in options:fail('CATALOG_UNKNOWN',loc+[i],expected='present',observed='absent')
            if key in seen:fail('CATALOG_DUPLICATE',loc+[i],option_id=key,expected='unique',observed='duplicate')
            seen.add(key);option=options[key]
            if option['role']!=role or codes is not None and option['codes']!=codes:
                fail('CATALOG_SCOPE',loc+[i],option_id=key,code=codes[0] if codes else None,expected='supported',observed='unsupported')
            values.append(option['legacy'])
        return values
    groups={}
    for field,role in [('candidate_reviews','eligible'),('excluded_discussions','excluded')]:
        groups[field]=[{'candidate_code':item.candidate_code,'claims':select(item.claim_ids,role,[item.candidate_code],[field,i,'claim_ids'])} for i,item in enumerate(getattr(response,field))]
    resolved=CandidateReviewResponse(context_id=c.context_id,mapping_type=c.mapping_type,outcome=c.outcome,
        **groups,comparisons=select(response.comparison_ids,'comparison',None,['comparison_ids']),
        questions=select(response.clarification_ids,'clarification',[],['clarification_ids']),
        limitation_refs=[k for k,v in c.references.items() if v.kind=='retrieval'],requires_human_review=True)
    validate_review(c,resolved)
    return resolved


def selection_schema(snapshot):
    """Native Pydantic per-context enums; local validation is still mandatory."""
    from openai.lib._pydantic import to_strict_json_schema
    options=snapshot.options
    def literal(values):return Literal.__getitem__(tuple(values))
    def discussions(role):
        variants=[]
        for i,item in enumerate(snapshot.legacy.eligible if role=='eligible' else snapshot.legacy.excluded):
            code=item.candidate.loinc_num
            ids=[k for k,v in options.items() if v['role']==role and v['codes']==[code]]
            variants.append(create_model('CatalogV2'+role+str(i),__base__=Strict,
                candidate_code=(Literal[code],...),claim_ids=(list[literal(ids)],Field(min_length=1,max_length=12))))
        item=Union.__getitem__(tuple(variants)) if len(variants)>1 else variants[0] if variants else str
        return list[item]
    def ids(role):
        choices=[k for k,v in options.items() if v['role']==role]
        return list[literal(choices)] if choices else list[str]
    model=create_model('OpenAIClaimSelectionV2',__base__=Strict,
        context_id=(str,...),mapping_type=(Literal[snapshot.legacy.mapping_type],...),outcome=(Literal[snapshot.legacy.outcome],...),
        candidate_reviews=(discussions('eligible'),Field(min_length=len(snapshot.legacy.eligible),max_length=len(snapshot.legacy.eligible))),
        excluded_discussions=(discussions('excluded'),Field(max_length=len(snapshot.legacy.excluded))),
        comparison_ids=(ids('comparison'),Field(max_length=min(10,sum(x['role']=='comparison' for x in options.values())))),
        clarification_ids=(ids('clarification'),Field(min_length=len(snapshot.legacy.unresolved),max_length=len(snapshot.legacy.unresolved))),
        requires_human_review=(Literal[True],...))
    # Installed SDK helper removes defaults/makes objects strict recursively.
    schema=to_strict_json_schema(model)
    return model,schema


@dataclass(frozen=True)
class CatalogReviewResult:
    selection_json:str
    legacy_response_json:str
    provider_name:str
    mode:str
    metadata_json:str


class CatalogProvider(Protocol):
    def select_claims(self,snapshot:CatalogSnapshot)->ProviderReply: ...


def run_catalog_review(snapshot:CatalogSnapshot,provider:CatalogProvider,*,allow_live=False)->CatalogReviewResult:
    if not snapshot.legacy.eligible:
        response=_all_selection(snapshot);name='Deterministic empty-shortlist catalog summary';mode='deterministic';metadata='{}'
    else:
        if getattr(provider,'mode',None)=='live' and not allow_live:raise ReviewError('Live catalog selection requires explicit authorization.')
        try:
            reply=provider.select_claims(snapshot)
            if reply.mode not in ({'mock','live'} if allow_live else {'mock'}) or reply.prompt_version!=PROMPT_VERSION:raise ReviewError('Catalog task/version not authorized.')
            response=CatalogSelection.model_validate_json(reply.content);name=reply.provider_name;mode=reply.mode;metadata=reply.metadata_json
        except ReviewError:raise
        except Exception:raise ReviewError('Catalog provider failed; no retry or fallback.') from None
    resolved=expand_selection(snapshot,response)
    return CatalogReviewResult(response.model_dump_json(),resolved.model_dump_json(),name,mode,metadata)
