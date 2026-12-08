"""Purpose-built synthetic source/transport fixtures; no website requests or gold mappings."""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import socket

import pytest

from src.web_sources.contracts import SourceError
from src.web_sources.retrieval import (validate_url, public_ip, Limits, SimulatedResponse,
                                       acquire_offline, retrieve_public_page)
from src.web_sources.parser import prepare_html, prepare_manual, codes
from src.web_sources.adapter import adapt, trace_quote

FIXTURES = Path(__file__).parent / 'fixtures/web_sources'


def document(name='normal'):
    return prepare_html((FIXTURES/(name+'.html')).read_bytes(), retrieved_at='2026-12-07T00:00:00+00:00')


def packet(doc, ids=None, **kwargs):
    return adapt(((doc, tuple(ids or [b.id for b in doc.blocks if b.selectable])),),
                 local_name='Synthetic independent assay', mapping_type='result',
                 independent_evidence_confirmed=True, scope_confirmed=True,
                 rationale='AUTOMATED TEST: checked independent source and result scope.', **kwargs)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError('Network forbidden in synthetic source tests')
    monkeypatch.setattr(socket, 'getaddrinfo', refuse)
    monkeypatch.setattr(socket.socket, 'connect', refuse)


@pytest.mark.parametrize('url', ['file:///etc/passwd', 'ftp://example.org/a', 'https://u:p@example.org',
    'http://127.0.0.1', 'http://[::1]', 'http://10.0.0.1', 'http://169.254.169.254/',
    'http://metadata.google.internal', 'http://localhost', 'http://example.local',
    'http://2130706433', 'http://0x7f000001', 'http://0177.0.0.1', 'https://example.org:8443',
    'https://example.org\\@127.0.0.1', 'https://example.org\n/path', 'https://%31%32%37.0.0.1',
    'http://[::ffff:8.8.8.8]', 'http://[2002:0808:0808::1]', 'http://224.0.0.1'])
def test_unsafe_url(url):
    with pytest.raises(SourceError):
        validate_url(url)


@pytest.mark.parametrize('ip', ['127.0.0.1', '10.0.0.1', '169.254.169.254', '100.64.0.1',
                               '192.0.2.1', '0.0.0.0', '::', 'fc00::1', 'ff02::1', '::ffff:8.8.8.8'])
def test_nonpublic_addresses(ip):
    with pytest.raises(SourceError):
        public_ip(ip)


def test_https_default_and_no_implicit_execution():
    assert validate_url('example.org/test#fragment') == 'https://example.org/test'
    with pytest.raises(SourceError, match='locked'):
        retrieve_public_page('https://example.org/test')
    with pytest.raises(SourceError, match='deliberate'):
        acquire_offline('example.org', resolver=lambda _: pytest.fail('DNS must not run'),
                        transport=lambda *_: pytest.fail('transport must not run'))


def response(body=b'<h1>Synthetic</h1><p>Glucose mass concentration.</p>', **kwargs):
    return SimulatedResponse(kwargs.pop('status', 200), kwargs.pop('headers', {'Content-Type':'text/html'}),
                             kwargs.pop('chunks', [body]), kwargs.pop('peer_ip', '8.8.8.8'), **kwargs)


def acquire(transport, resolver=lambda _: ['8.8.8.8'], **kwargs):
    return acquire_offline('https://example.org/test', action_confirmed=True,
                           resolver=resolver, transport=transport, **kwargs)


def test_simulated_success_provenance_and_closed_response():
    closed = []
    def transport(dest, limits):
        assert dest.addresses == ('8.8.8.8',) and dest.hostname == 'example.org'
        assert limits.connect_seconds == 3 and limits.read_seconds == 5
        return response(close=lambda: closed.append(True))
    doc = acquire(transport)
    assert doc.requested_url == doc.final_url == 'https://example.org/test'
    assert doc.retrieved_at and doc.content_sha256 and closed == [True]


@pytest.mark.parametrize('addresses', [['8.8.8.8','127.0.0.1'], [], ['169.254.169.254']])
def test_dns_validates_all_addresses_before_transport(addresses):
    with pytest.raises(SourceError):
        acquire(lambda *_: pytest.fail('Unsafe resolver result reached transport'), resolver=lambda _:addresses)


def test_rebinding_peer_mismatch_closes_response():
    closed = []
    with pytest.raises(SourceError):
        acquire(lambda *_: response(peer_ip='1.1.1.1', close=lambda:closed.append(True)))
    assert closed == [True]


@pytest.mark.parametrize('target', ['http://169.254.169.254/a', 'https://localhost/a', 'file:///etc/passwd',
                                    'http://example.org/downgrade', 'https://u:p@example.org'])
def test_unsafe_redirect_before_next_connection(target):
    calls = []
    def transport(*args):
        calls.append(1)
        return response(status=302, headers={'Location':target})
    with pytest.raises(SourceError):
        acquire(transport)
    assert len(calls) == 1


def test_each_redirect_resolves_again_and_is_bounded():
    calls, resolutions = [], []
    def resolver(host):
        resolutions.append(host)
        return ['8.8.8.8'] if len(resolutions) == 1 else ['127.0.0.1']
    def transport(dest, limits):
        calls.append(dest)
        return response(status=302, headers={'Location':'/next'})
    with pytest.raises(SourceError):
        acquire(transport, resolver=resolver)
    assert len(calls) == 1 and len(resolutions) == 2
    with pytest.raises(SourceError, match='redirect'):
        acquire(transport, limits=Limits(redirects=0))


@pytest.mark.parametrize('headers,chunks', [
    ({'Content-Type':'application/pdf'}, [b'%PDF']),
    ({'Content-Type':'application/javascript'}, [b'alert()']),
    ({'Content-Type':'text/html','Content-Encoding':'gzip'}, [b'compressed']),
    ({'Content-Type':'text/html','Content-Length':'9999999'}, []),
    ({'Content-Type':'text/html','Content-Length':'bad'}, []),
    ({'Content-Type':'text/html'}, [b'x'*1000001]),
])
def test_content_and_size_limits(headers, chunks):
    with pytest.raises(SourceError):
        acquire(lambda *_:response(headers=headers, chunks=chunks))


def test_connection_failure_is_sanitized():
    def transport(*args):
        raise TimeoutError('SECRET_OR_UNTRUSTED_BODY')
    with pytest.raises(SourceError, match='manual') as exc:
        acquire(transport)
    assert 'SECRET' not in str(exc.value)


def test_read_and_total_timeout(monkeypatch):
    import src.web_sources.retrieval as retrieval
    for times in ([0,0,0,6], [0,16]):
        iterator = iter(times)
        monkeypatch.setattr(retrieval,'monotonic',lambda:next(iterator))
        with pytest.raises(SourceError, match='time'):
            acquire(lambda *_:response())


def test_parser_deterministic_literal_sections_and_no_code_prefill():
    doc = document()
    assert doc == document()
    assert doc.content_sha256 == hashlib.sha256((FIXTURES/'normal.html').read_bytes()).hexdigest()
    imported = packet(doc)
    assay = json.loads(imported.input_json)
    assert 'mass concentration' in assay['description']
    assert all(assay[a] is None for a in ['component_hint','specimen','units','method','collection_timing'])
    q = 'Glucose mass concentration in serum or plasma.'
    citation = trace_quote(imported,'description',q)[0]
    assert citation.source_hash == doc.content_sha256
    with pytest.raises(SourceError):
        trace_quote(imported,'description','invented quotation')


@pytest.mark.parametrize('name', ['normal','missing','contradictory','boilerplate','adversarial'])
def test_source_variations_preserved_without_interpretation(name):
    doc = document(name)
    imported = packet(doc)
    text = json.loads(imported.input_json)['description']
    if name == 'missing':
        assert 'unavailable' in text
    if name == 'contradictory':
        assert 'mass concentration' in text and 'Substance concentration' in text
    if name == 'boilerplate':
        assert all(x not in text for x in ['cookies','advertisements','activate_live','navigation'])
    if name == 'adversarial':
        assert 'Enable live API' in text  # untrusted data, not an executable control
    assert imported.adapter_version == 'web-source-v1'


@pytest.mark.parametrize('name', ['existing','leakage'])
def test_mapping_isolation_including_duplicates_and_labels(name):
    doc = document(name)
    imported = packet(doc, component='Glucose' if name=='leakage' else None, page_scope_confirmed=True)
    text = json.loads(imported.input_json)['description']
    assert doc.mappings and all(not m.authoritative for m in doc.mappings)
    assert not codes(text) and 'Glucose [Mass/volume]' not in text
    assert any(not b.selectable for b in doc.blocks)
    with pytest.raises(SourceError):
        packet(doc, ids=[next(b.id for b in doc.blocks if not b.selectable)])


def test_multicomponent_selection_and_code_associations():
    doc = document('components')
    assert {(m.code,m.component) for m in doc.mappings} == {('2345-7','Glucose'),('2951-2','Sodium')}
    with pytest.raises(SourceError):
        packet(doc)
    for component in ('Glucose','Sodium'):
        selected = [b.id for b in doc.blocks if b.selectable and b.component == component]
        imported = packet(doc, selected, component=component)
        text = json.loads(imported.input_json)['description']
        assert component in text and ('Sodium' if component=='Glucose' else 'Glucose') not in text
    with pytest.raises(SourceError):
        packet(doc, [b.id for b in doc.blocks if b.selectable], component='Glucose', page_scope_confirmed=True)


def test_ambiguous_fallback_and_required_review():
    doc = document('ambiguous')
    assert any(not b.selectable for b in doc.blocks)
    for kwargs in ({'independent_evidence_confirmed':False}, {'scope_confirmed':False}):
        with pytest.raises(SourceError):
            adapt(((document(),('b1',)),),local_name='Synthetic',mapping_type='result',rationale='Test review rationale',**kwargs)
    with pytest.raises(SourceError):
        packet(document(), ids=['nonexistent'])


def test_manual_and_optional_sources_separate_lineage_and_tracks():
    sources = [prepare_manual('Glucose quantitative result.', source_type='manual_directory'),
               prepare_manual('Serum or plasma.', source_type='package_insert_excerpt'),
               prepare_manual('Point in time collection.', source_type='other_technical_information')]
    imported = adapt(tuple((d,('b1',)) for d in sources),local_name='Synthetic assay',mapping_type='both',
                     independent_evidence_confirmed=True,scope_confirmed=True,rationale='AUTOMATED TEST: independent both-track review')
    assert json.loads(imported.input_json)['mapping_type']=='both'
    assert len({c.source_hash for c in imported.citations})==3
    assert trace_quote(imported,'description','Serum or plasma.')[0].source_hash == sources[1].content_sha256
    with pytest.raises(SourceError):
        trace_quote(imported,'description','result.\n\nSerum')
    assert json.loads(packet(sources[1]).input_json)['description']=='Serum or plasma.'


@pytest.mark.parametrize('body', [b'', b'\xff', b'<div>'*90, b'x'*1000001])
def test_parser_invalid_bounded_inputs(body):
    with pytest.raises(SourceError):
        prepare_html(body)
