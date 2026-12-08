"""Conservative visible wire-size proxy, including every serialized request field."""
import json


def complete_bound(payload, schema_type):
    wire = {k:v for k,v in payload.items() if k != 'text_format'}
    wire['text'] = {'format': {'type':'json_schema','name':schema_type.__name__,
                             'strict':True,'schema':schema_type.model_json_schema()}}
    # An upper-bound proxy for visible UTF-8 text, not service tokenization proof.
    return len(json.dumps(wire,ensure_ascii=False,separators=(',',':')).encode('utf-8')) + 1024
