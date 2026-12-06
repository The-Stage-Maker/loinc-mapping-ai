"""Small offline adapters and safe export. Live conditions have no executable adapter."""
import csv
import hashlib
import json
import re
from pathlib import Path
from time import perf_counter
from evaluation.contracts import RawCase, Reference, Inputs, References
from evaluation.metrics import Observation
from evaluation.dataset import require_frozen
from src.config import Settings, PROJECT_ROOT
from src.scoring_models import ComparisonProfile, SemanticValue


def raw_query(case: RawCase) -> str:
    """Fixed raw-only rule. No reference codes, axis inference or result tuning."""
    return (case.input.component_hint or case.input.local_name).strip()


def run_offline(case: RawCase, ref: Reference, settings: Settings, condition: str,
                *, dataset: Inputs, references: References, trace: dict | None = None) -> Observation:
    if dataset.status=='toy':
        if references.status!='toy' or any(not c.case_id.startswith('TOY-') for c in dataset.cases):
            raise ValueError('Toy bypass accepts isolated toy cases only')
    else: require_frozen(dataset,references)
    if condition not in ('B','C'): raise ValueError('Only offline B/C adapters are implemented')
    if case not in dataset.cases or ref not in references.annotations or case.case_id!=ref.case_id:
        raise ValueError('Case/reference membership mismatch')
    # Lazy imports keep loading and annotation verification free of pipeline calls.
    from src.search import search_candidates
    from src.scoring import load_scoring_config, score_pool
    start=perf_counter()
    if trace is not None:
        trace.update(case_id=case.case_id,track=ref.track,condition=condition,query=raw_query(case),oracle_input=condition=='C')
    try:
        found=search_candidates(settings,raw_query(case),ref.track)
        if trace is not None:
            trace['retrieval']={'query':found.original_query,'normalized_query':found.normalized_query,
                'strategy':found.strategy,'release':found.loinc_version,'limit':found.limit,
                'limited':found.limited,'runtime_seconds':found.runtime_seconds,'warnings':found.warnings,
                'active':[c.model_dump(mode='json') for c in found.active],
                'inactive':[c.model_dump(mode='json') for c in found.inactive]}
        ranked=[c.loinc_num for c in found.active[:5]]
        escalate=False
        eligible=None
        investigate=False
        if condition=='C':
            axes={k:SemanticValue(value=a.values[0],provenance=a.provenance,
                    source=a.source_field,supporting_text=a.quote) if a.state=='KNOWN' else SemanticValue()
                  for k,a in ref.axes.items()}
            profile=ComparisonProfile(mapping_type=ref.track,**axes,
                method_distinguishing=ref.method_applicability,method_context_evidence=ref.method_evidence)
            scored=score_pool(profile,found,load_scoring_config(settings.scoring_config_path))
            if trace is not None: trace['scoring']=scored.model_dump(mode='json')
            ranked=[c.candidate.loinc_num for c in scored.ranked_active[:5]]
            eligible=[c.candidate.loinc_num for c in scored.shortlist]
            escalate=any(getattr(profile,a).provenance=='unknown' for a in ('component','property','time_aspect','system','scale')) or profile.method_distinguishing=='unknown'
            investigate=not bool(scored.shortlist) and not escalate
        return Observation(case_id=case.case_id,track=ref.track,condition=condition,
            mode='toy' if dataset.status=='toy' else 'offline',status='completed',
            pool=[c.loinc_num for c in found.candidates],ranked=ranked,eligible_ranked=eligible,semantic_escalation=escalate,investigation_escalation=investigate,
            latency_seconds=perf_counter()-start,input_tokens=0,output_tokens=0)
    except (ValueError,OSError) as exc:
        if trace is not None: trace['failure']={'exception_type':type(exc).__name__,'message':'Execution failed; no reference fallback'}
        return Observation(case_id=case.case_id,track=ref.track,condition=condition,
            mode='toy' if dataset.status=='toy' else 'offline',status='failed',
            eligible_ranked=[] if condition=='C' else None,failure_withholding=True,latency_seconds=perf_counter()-start,input_tokens=0,output_tokens=0)


def export_result(root: Path, run_id: str, result: dict, *, project_root: Path = PROJECT_ROOT) -> Path:
    """Caller supplies runtime/evaluation root; never overwrite or follow symlinks.

    Export schema is numeric summary only. Raw input, credentials and arbitrary
    model prose are deliberately excluded, avoiding CSV formula interpretation.
    """
    if not re.fullmatch(r'[a-f0-9]{16,64}',run_id): raise ValueError('Run ID must be a digest')
    root=root.absolute()
    # Restrict to an ignored runtime/evaluation directory, including toy temp roots.
    if root != project_root.absolute()/'runtime'/'evaluation': raise ValueError('Use runtime/evaluation')
    if any(p.is_symlink() for p in (root,*root.parents)): raise ValueError('Symlink export path refused')
    if set(result) != {'metrics','condition','mode'}: raise ValueError('Summary-only export')
    from evaluation.contracts import CONDITIONS
    if result['condition'] not in CONDITIONS or result['mode'] not in ('offline','toy','mock','live','replay'):
        raise ValueError('Unknown condition/mode')
    for key,v in result['metrics'].items():
        if not re.fullmatch('[a-z0-9_]+',key) or set(v)!={'numerator','denominator','value'}:
            raise ValueError('Unsafe summary field')
        if any(x is not None and (not isinstance(x,(float,int)) or not __import__('math').isfinite(x)) for x in v.values()):
            raise ValueError('Numeric metrics only')
    root.mkdir(parents=True,exist_ok=True)
    target=root/run_id;target.mkdir(exist_ok=False)
    (target/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with (target/'results.csv').open('x',newline='') as f:
        writer=csv.writer(f);writer.writerow(['metric','numerator','denominator','value'])
        for k,v in sorted(result['metrics'].items()): writer.writerow([k,v['numerator'],v['denominator'],v['value']])
    return target


def run_identifier(manifest: dict, condition: str, mode: str) -> str:
    return hashlib.sha256(json.dumps({'manifest':manifest,'condition':condition,'mode':mode},sort_keys=True,separators=(',',':')).encode()).hexdigest()
