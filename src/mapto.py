"""Bounded, direct, read-only official relationships; no chaining or equivalence inference."""
from contextlib import closing
import sqlite3
from time import perf_counter
from pydantic import Field
from src.config import Settings
from src.extraction import fingerprint
from src.human_decision import checked_report
from src.loinc_db import inspect_database, ImportManifest, SCHEMA_VERSION
from src.models import Candidate
from src.scoring import score_pool
from src.scoring_models import Contract, ScoringReport
from src.search import SearchResult, _candidate

MAX_RELATIONSHIPS = 200


class MapToRelationship(Contract):
    official_fields: dict[str, str]
    source: Candidate
    target: Candidate
    source_official_fields: dict[str,str]
    target_official_fields: dict[str,str]
    target_in_original_pool: bool


class MapToReview(Contract):
    original_report_fingerprint: str
    release: str
    source_hashes: dict[str,str]
    sources: list[Candidate]
    relationships: list[MapToRelationship]
    target_report: ScoringReport
    strategy: str = 'OFFICIAL_DIRECT_MAPTO'
    complete: bool = True
    # Empty is an observed absence of direct rows, not terminology absence.
    sources_without_relationship: list[str]

    @property
    def evidence_fingerprint(self) -> str:
        return fingerprint(self.model_dump(mode='json'))


def direct_review(settings: Settings, report: ScoringReport) -> MapToReview:
    """Inspect all non-ACTIVE records in this bounded pool, in one read transaction."""
    report=checked_report(report)
    if report.loinc_version != settings.loinc_version:
        raise ValueError('MapTo release differs from the reviewed context.')
    sources=[x.candidate for x in report.other_status]
    if len(sources)>200:raise ValueError('MapTo source pool exceeds its bound.')
    if not inspect_database(settings)['ok']:
        raise ValueError('Validated local terminology is unavailable for MapTo review.')
    relationships=[];targets={};found=set()
    original={x.candidate.loinc_num for x in report.ranked_active+report.other_status}
    try:
        with closing(sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
            manifest=ImportManifest.model_validate_json(db.execute("SELECT value FROM import_metadata WHERE key='manifest'").fetchone()[0])
            if manifest.status!='COMPLETE' or manifest.schema_version!=SCHEMA_VERSION or manifest.configured_release!=report.loinc_version:
                raise ValueError('MapTo release/schema changed; refresh the context.')
            deadline=perf_counter()+settings.retrieval_timeout_ms/1000
            db.set_progress_handler(lambda:int(perf_counter()>deadline),1000)
            for source in sources:
                official=db.execute('SELECT * FROM loinc WHERE LOINC_NUM=?',(source.loinc_num,)).fetchone()
                if official is None or _candidate(official,report.loinc_version)!=source:
                    raise ValueError('MapTo source disagrees with official local record.')
                rows=db.execute('SELECT * FROM mapto WHERE LOINC=? ORDER BY MAP_TO COLLATE BINARY LIMIT ?',
                                (source.loinc_num,MAX_RELATIONSHIPS+1)).fetchall()
                if len(relationships)+len(rows)>MAX_RELATIONSHIPS:
                    raise ValueError('Direct MapTo relationships exceed the review bound; investigate separately.')
                for row in rows:
                    target_row=db.execute('SELECT * FROM loinc WHERE LOINC_NUM=?',(row['MAP_TO'],)).fetchone()
                    if target_row is None:raise ValueError('Official MapTo target cannot be resolved.')
                    target=_candidate(target_row,report.loinc_version);targets[target.loinc_num]=target;found.add(source.loinc_num)
                    relationships.append(MapToRelationship(official_fields=dict(row),source=source,target=target,source_official_fields=dict(official),target_official_fields=dict(target_row),
                        target_in_original_pool=target.loinc_num in original))
    except (sqlite3.Error,OSError,KeyError,TypeError) as exc:
        raise ValueError('Direct MapTo review is unavailable; check local setup.') from exc
    # Stable identifier ordering, deduplication across multiple sources; score every target anew.
    ordered=[targets[k] for k in sorted(targets)]
    pool=SearchResult(report.retrieval_query,report.retrieval_query,report.profile.mapping_type,
        'OFFICIAL_DIRECT_MAPTO',report.loinc_version,MAX_RELATIONSHIPS,MAX_RELATIONSHIPS,
        active=[c for c in ordered if c.status=='ACTIVE'],inactive=[c for c in ordered if c.status!='ACTIVE'])
    target_report=score_pool(report.profile,pool,report.config)
    return MapToReview(original_report_fingerprint=fingerprint(report.model_dump(mode='json')),release=report.loinc_version,
        source_hashes={x.filename:x.sha256 for x in manifest.sources},
        sources=sources,relationships=relationships,target_report=target_report,
        sources_without_relationship=[c.loinc_num for c in sources if c.loinc_num not in found])


def validate_binding(report: ScoringReport, review: MapToReview) -> None:
    """Validate detached relationship/scoring bindings at decision/readiness boundaries."""
    report=checked_report(report);targets=checked_report(review.target_report)
    if review.original_report_fingerprint!=fingerprint(report.model_dump(mode='json')) or review.release!=report.loinc_version:
        raise ValueError('MapTo context is stale.')
    if targets.profile!=report.profile or targets.config!=report.config or targets.loinc_version!=report.loinc_version or targets.retrieval_strategy!='OFFICIAL_DIRECT_MAPTO':
        raise ValueError('Targets must be independently evaluated against the same profile/policy/release.')
    sources={x.candidate.loinc_num:x.candidate for x in report.other_status}
    if review.sources!=list(sources.values()) or not review.complete:raise ValueError('MapTo review is incomplete.')
    rows=set();target_codes=set();found=set();original={x.candidate.loinc_num for x in report.ranked_active+report.other_status}
    scored={x.candidate.loinc_num:x.candidate for x in targets.ranked_active+targets.other_status}
    for item in review.relationships:
        pair=(item.source.loinc_num,item.target.loinc_num)
        if pair in rows or sources.get(pair[0])!=item.source or scored.get(pair[1])!=item.target:
            raise ValueError('Invalid direct relationship scope or duplicate.')
        if item.official_fields.get('LOINC')!=pair[0] or item.official_fields.get('MAP_TO')!=pair[1] or 'COMMENT' not in item.official_fields:
            raise ValueError('Official relationship direction/fields differ.')
        try:
            raw_source=_candidate(item.source_official_fields,review.release)
            raw_target=_candidate(item.target_official_fields,review.release)
        except (KeyError,TypeError) as exc:
            raise ValueError('Incomplete raw official metadata.') from exc
        if raw_source!=item.source or raw_target!=item.target:
            raise ValueError('Raw official metadata disagrees with candidate snapshot.')
        if item.target_in_original_pool!=(pair[1] in original):raise ValueError('Target pool provenance differs.')
        rows.add(pair);target_codes.add(pair[1]);found.add(pair[0])
    if len(rows)>MAX_RELATIONSHIPS or target_codes!=set(scored) or review.sources_without_relationship!=[k for k in sources if k not in found]:
        raise ValueError('Relationship coverage differs from the bounded target pool.')
