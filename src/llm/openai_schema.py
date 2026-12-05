"""API transport schema derived from the domain contract, without duplicate fields."""
from src.extraction import ExtractionResponse


class OpenAIExtractionResponse(ExtractionResponse):
    @classmethod
    def model_json_schema(cls, **kwargs):
        schema = super().model_json_schema(**kwargs)

        def strict(node):
            if isinstance(node, dict):
                node.pop('default', None)
                if node.get('type') == 'object':
                    node['additionalProperties'] = False
                    node['required'] = list(node.get('properties', {}))
                for value in node.values():
                    strict(value)
            elif isinstance(node, list):
                for value in node:
                    strict(value)
        strict(schema)
        return schema


class WireSchemaError(ValueError):
    def __init__(self, location, error_type):
        self.location=location
        self.error_type=error_type
        super().__init__('Structured content does not satisfy the strict transport schema.')


def validate_wire_shape(value, schema=None):
    """Check the generated schema's structural subset before unchanged domain validators.

    This diagnostic layer is not a replacement for Pydantic. Fail closed if a
    future generated schema needs an assertion this small walker cannot enforce.
    """
    schema=OpenAIExtractionResponse.model_json_schema() if schema is None else schema
    assertions={'$ref','type','properties','required','additionalProperties','items','anyOf',
                'enum','const','minItems','maxItems','minLength','maxLength'}
    annotations={'$defs','title','description'}
    def check(v,node,loc):
        if set(node)-assertions-annotations:raise WireSchemaError(loc,'schema_unsupported')
        if '$ref' in node:
            if set(node)-annotations-{'$ref'}:raise WireSchemaError(loc,'schema_unsupported')
            return check(v,schema['$defs'][node['$ref'].split('/')[-1]],loc)
        if 'anyOf' in node:
            if set(node)-annotations-{'anyOf'}:raise WireSchemaError(loc,'schema_unsupported')
            for branch in node['anyOf']:
                try:check(v,branch,loc);return
                except WireSchemaError:pass
            raise WireSchemaError(loc,'schema_type')
        kind=node.get('type')
        if kind and not {'object':isinstance(v,dict),'array':isinstance(v,list),'string':isinstance(v,str),
                         'null':v is None,'integer':type(v) is int,'number':type(v) in (int,float),
                         'boolean':type(v) is bool}.get(kind,False):raise WireSchemaError(loc,'schema_type')
        if 'enum' in node and v not in node['enum'] or 'const' in node and v!=node['const']:raise WireSchemaError(loc,'schema_enum')
        if isinstance(v,dict):
            properties=node.get('properties',{})
            for name in node.get('required',[]):
                if name not in v:raise WireSchemaError(loc+[name],'schema_required')
            for name,child in v.items():
                if name not in properties:raise WireSchemaError(loc+['[extra]'],'schema_extra')
                check(child,properties[name],loc+[name])
        if isinstance(v,(list,str)):
            for key,valid in [('minItems',len(v)>=node.get('minItems',0)),('maxItems',len(v)<=node.get('maxItems',len(v))),
                              ('minLength',len(v)>=node.get('minLength',0)),('maxLength',len(v)<=node.get('maxLength',len(v)))]:
                if key in node and not valid:raise WireSchemaError(loc,'schema_length')
        if isinstance(v,list):
            for index,child in enumerate(v):check(child,node['items'],loc+[index])
    check(value,schema,[])
