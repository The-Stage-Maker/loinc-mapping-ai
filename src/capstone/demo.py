"""Fresh synthetic development fixture. NOT the actual attempt-30 response or held-out data."""
from src.llm.base import ProviderReply,UnsupportedMockInput
from src.models import AssayInput
from src.semantic_extraction_v2_1.contracts import Response
from src.semantic_extraction_v2_1.service import VERSION
TEXT='Synthetic development test. Component is Glucose. Property is mass concentration. Timing is point in time. Specimen is serum or plasma. Scale is quantitative. Units are mg/dL. Method is unspecified. For this synthetic case, Method is explicitly not clinically distinguishing.'

def data():return dict(workflow='Find a LOINC Code',name='Synthetic glucose development control',scope='result',code='',directory=TEXT,insert='',extra='',link='')

def response():
    readings=[]
    for axis,value,quote in [('component','Glucose','Glucose'),('property','mass concentration','Property is mass concentration.'),('time_aspect','point in time','Timing is point in time.'),('system','serum or plasma','Specimen is serum or plasma.'),('scale','quantitative','Scale is quantitative.'),('method_applicability','no','For this synthetic case, Method is explicitly not clinically distinguishing.')]:
        readings.append(dict(axis=axis,meaning=dict(state='known',value=value,provenance='explicit',evidence=dict(track='result',source_field='description',text=quote,item_index=None),rationale=None)))
    readings.append(dict(axis='method',meaning=dict(state='unknown',value=None,provenance='unknown',explanation=dict(kind='absence',track='result',source_field='method'))))
    notices=[dict(code='preserve_specimen_scope',axis='system',proposed_severity='advisory',stage='extraction',detail='Preserve the stated combined specimen scope.'),dict(code='method_identity_unspecified',axis='method',proposed_severity='advisory',stage='extraction',detail='Method identity is unspecified; do not infer an analytical method.')]
    return Response.model_validate(dict(component_version='semantic-extraction-v2.1',mapping_type='result',profiles=[dict(track='result',readings=readings,notices=notices)]))

class DemoProvider:
    def extract_semantics(self,assay):
        expected=AssayInput(local_name=data()['name'],mapping_type='result',description=TEXT)
        if assay!=expected:raise UnsupportedMockInput('Demo supports the exact synthetic example only. Use test-name discovery or await separately approved Live analysis; no canned substitute for your evidence.')
        return ProviderReply(response().model_dump_json(),'Synthetic development fixture — NOT attempt30','mock',VERSION)
