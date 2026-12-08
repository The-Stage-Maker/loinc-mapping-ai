"""Version-bound SDK provider and explicit synthetic fixture playback."""
import json
from src.llm.base import ProviderReply,UnsupportedMockInput
from src.llm.openai_provider import OpenAIProvider
from src.llm.openai_schema import validate_wire_shape
from src.models import AssayInput
from src.extraction import fingerprint
from .contracts import Response
from .service import VERSION,payload,decode
from .validation import validate_profile


def development_cases():
    """Purpose-built synthetic examples, not independent evaluation or official data."""
    result=[]
    for name in ('normal','missing','contradictory'):
        desc='Zinc mass concentration, point in time, quantitative.'
        if name!='missing':desc+=' Method is not clinically distinguishing.'
        assay=AssayInput(local_name='Synthetic Zinc '+name,mapping_type='result',description=desc,
            component_hint='Zinc',units='mg/L' if name=='normal' else None,specimen=None if name=='missing' else 'serum or plasma',
            collection_timing='point in time',result_format='quantitative',
            supporting_notes='The reported property is substance concentration.' if name=='contradictory' else None)
        def known(axis,value,field,quote):return {'axis':axis,'meaning':{'state':'known','value':value,'provenance':'explicit','evidence':{'track':'result','source_field':field,'text':quote,'item_index':None},'rationale':None}}
        def unknown(axis,field):return {'axis':axis,'meaning':{'state':'unknown','value':None,'provenance':'unknown','explanation':{'kind':'absence','track':'result','source_field':field}}}
        readings=[known('component','Zinc','component_hint','Zinc'),known('property','mass concentration','description',desc),known('time_aspect','point in time','collection_timing','point in time'),unknown('system','specimen') if name=='missing' else known('system','serum or plasma','specimen','serum or plasma'),known('scale','quantitative','result_format','quantitative'),unknown('method','method'),unknown('method_applicability','method') if name=='missing' else known('method_applicability','no','description','Method is not clinically distinguishing.')]
        if name=='contradictory':
            a=readings[1]['meaning'];b=known('property','substance concentration','supporting_notes',assay.supporting_notes)['meaning']
            readings[1]={'axis':'property','meaning':{'state':'conflicted','value':None,'provenance':'unknown','assertions':[a,b]}}
        notices=[{'code':'method_identity_unspecified','axis':'method','proposed_severity':'advisory','stage':'extraction','detail':'Method is not provided; do not infer an analytical identity from the absence.'}]
        if name!='missing':notices.append({'code':'preserve_specimen_scope','axis':'system','proposed_severity':'advisory','stage':'extraction','detail':'Preserve the stated combined specimen scope.'})
        response=Response.model_validate({'component_version':'semantic-extraction-v2.1','mapping_type':'result','profiles':[{'track':'result','readings':readings,'notices':notices}]})
        result.append({'id':name,'assay':assay,'response':response})
    return result


class MockProvider:
    def __init__(self,case_id):self.case_id=case_id
    def extract_semantics(self,assay):
        case=next((c for c in development_cases() if c['id']==self.case_id),None)
        if not case or fingerprint(case['assay'])!=fingerprint(assay):raise UnsupportedMockInput('Unsupported edited Mock input; use manual fallback or reload an exact fixture.')
        return ProviderReply(case['response'].model_dump_json(),'V2.1 synthetic fixture playback','mock',VERSION)


class OpenAIProviderV21:
    def __init__(self,settings,root,*,consent=False,client_factory=None,ledger=None,task='D'):
        self.settings=settings;self.root=root;self.consent=consent;self.factory=client_factory;self.ledger=ledger;self.task=task
    def extract_semantics(self,assay):
        wire,bound,schema=payload(assay,self.settings,task=self.task)
        shared=OpenAIProvider(self.settings,self.root,consent=self.consent,client_factory=self.factory)
        if self.ledger is not None:shared.ledger=self.ledger
        def validate(value,d,key):
            if key in json.dumps(value):raise ValueError('Credential output')
            d['stage']='schema_validation';validate_wire_shape(value,schema.model_json_schema())
            d['stage']='domain_validation';out=decode(value,assay,task=self.task)
            if d['returned_model']!=self.settings.model:raise ValueError('Wrong returned model')
            d['evidence_findings']=[{'axis':f.axis,'rule_id':f.rule,'severity':'blocked'} for p in out.profiles for f in validate_profile(assay,p)]
            d['stage']='evidence_validation' if d['evidence_findings'] else 'complete'
            return out
        reply=shared._execute_structured(wire,bound,VERSION+'-'+self.task,schema,validate)
        if self.factory is not None:
            from dataclasses import replace
            reply=replace(reply,mode='toy',provider_name='INTERCEPTED V2.1 SDK; not live model output')
        return reply
