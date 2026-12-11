"""Reuse production validators/transport, capture only bounded synthetic response text."""
from types import SimpleNamespace
from evaluation.live.capture import Capture,CaptureFactory
from src.semantic_extraction_v2_1.providers import OpenAIProviderV21
from src.final_live.providers import FinalCatalogProvider
from src.llm.openai_provider import OpenAIProvider
from src.extraction import fingerprint
from .plan import resources,ad_request,e_request


def extraction(root,slot,case,base,ledger,*,factory=None):
    settings=resources(base,slot['task']);wire,bound,schema,key=ad_request(case.assay,settings,slot['task'])
    if (key,bound,fingerprint(case.assay),fingerprint([wire['input'],schema.model_json_schema(),8000,wire['reasoning']]))!=(slot['request_key'],slot['bound'],slot['input_sha256'],slot['wire_binding']):raise ValueError('Request changed before provider construction')
    import openai
    capture=Capture(root,key)
    provider=OpenAIProviderV21(settings,root,consent=True,
        client_factory=CaptureFactory(factory or openai.OpenAI,capture),ledger=ledger,task=slot['task'])
    return provider,capture


class ReviewProvider(FinalCatalogProvider):
    def __init__(self,root,slot,base,ledger,*,factory=None):
        import openai
        self.capture=Capture(root,slot['request_key'])
        OpenAIProvider.__init__(self,resources(base,'E'),root,consent=True,
            client_factory=CaptureFactory(factory or openai.OpenAI,self.capture))
        self.ledger=ledger;self.plan=SimpleNamespace(wire_binding=slot['wire_binding'],request_key=slot['request_key'])
