"""Intercepted transport only; example host/path/identifiers are synthetic."""
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import socket
import ssl
import subprocess

import pytest

from src.web_sources.contracts import SourceError
from src.web_sources.directory_policy import DirectoryPolicy, load_policy
from src.web_sources.directory_dns import resolve_bounded
from src.web_sources.directory_transport import Boundaries, TransportLimits, _fetch_once
from src.web_sources.directory_verification import verify_authorized_page, implementation_binding
from src.web_sources.retrieval import retrieve_public_page
from src.web_sources.adapter import adapt, verify_packet, trace_quote

URL='https://directory.example.org/detail/1234567'
FIXTURE=Path(__file__).parent/'fixtures/web_sources/existing.html'
POLICY=DirectoryPolicy('directory.example.org','/detail/','https://directory.example.org/')


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args,**kwargs):raise AssertionError('Real DNS/network/process forbidden')
    monkeypatch.setattr(socket,'getaddrinfo',refuse)
    monkeypatch.setattr(socket.socket,'connect',refuse)
    monkeypatch.setattr(subprocess,'Popen',refuse)


def html_response(body=None, headers=None, status='200 OK'):
    body=FIXTURE.read_bytes() if body is None else body
    h={'Content-Type':'text/html; charset=utf-8','Content-Length':str(len(body))} if headers is None else headers
    return ('HTTP/1.1 '+status+'\r\n'+''.join(k+': '+v+'\r\n' for k,v in h.items())+'\r\n').encode()+body


class FakeSocket:
    def __init__(self, wire=b'', peer='8.8.8.8', *, fail=None, events=None):
        self.wire=bytearray(wire);self.peer=peer;self.fail=fail;self.events=events if events is not None else []
        self.timeouts=[];self.closed=False;self.sent=[]
    def settimeout(self,value):self.timeouts.append(value)
    def connect(self,address):
        self.events.append(('connect',address))
        if self.fail=='connect':raise TimeoutError('untrusted connection failure')
    def getpeername(self):return self.peer,443
    def do_handshake(self):
        self.events.append(('handshake',))
        if self.fail=='tls':raise ssl.SSLCertVerificationError('untrusted TLS failure')
    def selected_alpn_protocol(self):return 'http/1.1'
    def sendall(self,data):self.events.append(('http',));self.sent.append(data)
    def recv(self,size):
        if self.fail=='read':raise TimeoutError('untrusted read failure')
        out=bytes(self.wire[:size]);del self.wire[:size];return out
    def close(self):self.closed=True


class FakeTLS:
    check_hostname=True
    verify_mode=ssl.CERT_REQUIRED
    def __init__(self,tls,events):self.tls=tls;self.events=events;self.hostname=None
    def set_alpn_protocols(self, protocols):assert protocols==['http/1.1']
    def wrap_socket(self, raw, **kwargs):
        assert kwargs=={'server_hostname':'directory.example.org','do_handshake_on_connect':False,'suppress_ragged_eofs':False}
        self.hostname=kwargs['server_hostname'];self.events.append(('tls-wrap',self.hostname));return self.tls


def boundaries(wire=None, *, addresses=('8.8.8.8',), raw_peer='8.8.8.8', tls_peer='8.8.8.8', fail=None, clock=lambda:0):
    events=[]
    raw=FakeSocket(peer=raw_peer,fail=fail,events=events)
    tls=FakeSocket(html_response() if wire is None else wire,peer=tls_peer,fail=fail,events=events)
    ctx=FakeTLS(tls,events)
    def resolver(host,seconds):
        assert host=='directory.example.org' and 0<seconds<=3
        events.append(('dns',host));return addresses
    def factory(family,kind,protocol):
        events.append(('socket',family));assert kind==socket.SOCK_STREAM and protocol==socket.IPPROTO_TCP
        return raw
    return Boundaries(resolver,factory,lambda:ctx,clock),raw,tls,ctx,events


def fetch(wire=None, **kwargs):
    b,raw,tls,ctx,events=boundaries(wire,**kwargs)
    return _fetch_once(POLICY,URL,boundaries=b),raw,tls,ctx,events


@pytest.mark.parametrize('url', ['https://other.example.org/detail/1234567','https://directory.example.org/',
 'https://directory.example.org/search','https://directory.example.org/detail/','https://directory.example.org/detail/123',
 'http://directory.example.org/detail/1234567','https://directory.example.org:444/detail/1234567',
 'https://u:p@directory.example.org/detail/1234567','https://directory.example.org/detail/1234567?x=1',
 'https://directory.example.org/detail/1234567#fragment','https://directory.example.org/detail/../1234567',
 'https://directory.example.org/detail/%31%32%33%34%35%36%37','https://directory.example.org/detail/1234567/',
 'https://directory.example.org.evil.org/detail/1234567','https://directory.example.org/detail/１２３４５６７'])
def test_reject_scope_before_dns(url):
    with pytest.raises(SourceError):
        _fetch_once(POLICY,url,boundaries=Boundaries(resolver=lambda *_:pytest.fail('DNS before scope check')))


def test_policy_exact_scope_homepage_and_synthetic_loader(tmp_path):
    assert POLICY.detail_url(URL)==URL
    assert POLICY.detail_url(URL.replace('.org/','.org:443/'))==URL
    assert POLICY.homepage != URL
    p=tmp_path/'policy.json';p.write_text(json.dumps(asdict(POLICY)))
    assert load_policy(p)==POLICY and not load_policy(p).enabled
    p.write_text('{}')
    with pytest.raises(SourceError):load_policy(p)
    with pytest.raises(SourceError):replace(POLICY,identifier_min_digits=True)
    with pytest.raises(SourceError):replace(POLICY,hostname='localhost')


def test_pinned_numeric_connection_peer_then_sni_then_http_and_proxy_isolation(monkeypatch):
    monkeypatch.setenv('HTTPS_PROXY','http://127.0.0.1:9999')
    monkeypatch.setenv('ALL_PROXY','http://127.0.0.1:9999')
    monkeypatch.setenv('SSL_CERT_FILE','unused-test-path')
    doc,raw,tls,ctx,events=fetch()
    assert [e[0] for e in events]==['dns','socket','connect','tls-wrap','handshake','http']
    assert events[2][1]==('8.8.8.8',443)
    assert ctx.hostname=='directory.example.org' and ctx.minimum_version==ssl.TLSVersion.TLSv1_2
    sent=tls.sent[0].decode()
    assert sent.startswith('GET /detail/1234567 HTTP/1.1\r\n')
    assert 'Host: directory.example.org\r\n' in sent
    assert all(x not in sent for x in ['Cookie:','Authorization:','Proxy-Authorization:','127.0.0.1'])
    assert len(tls.sent)==1 and raw.closed and tls.closed
    assert all(0<t<=5 for t in raw.timeouts+tls.timeouts)
    assert doc.requested_url==doc.final_url==URL and doc.mappings


@pytest.mark.parametrize('addresses', [('8.8.8.8','127.0.0.1'),('10.0.0.1',),('169.254.169.254',),
 (),('::ffff:8.8.8.8',),('100.64.0.1',),tuple('8.8.8.8' for _ in range(17))])
def test_dns_all_addresses_rejected_before_socket(addresses):
    b,raw,tls,ctx,events=boundaries(addresses=addresses)
    with pytest.raises(SourceError):_fetch_once(POLICY,URL,boundaries=b)
    assert not any(e[0]=='socket' for e in events) and not tls.sent


@pytest.mark.parametrize('where', ['raw','tls'])
def test_peer_mismatch_before_any_http(where):
    b,raw,tls,ctx,events=boundaries(**{where+'_peer':'1.1.1.1'})
    with pytest.raises(SourceError,match='peer'):_fetch_once(POLICY,URL,boundaries=b)
    assert not tls.sent and raw.closed
    if where=='raw':assert not any(e[0]=='tls-wrap' for e in events)
    else:assert tls.closed


def test_multiple_public_addresses_no_retry_or_fallback():
    b,raw,tls,ctx,events=boundaries(addresses=('8.8.8.8','1.1.1.1'),raw_peer='1.1.1.1',fail='connect')
    with pytest.raises(SourceError):_fetch_once(POLICY,URL,boundaries=b)
    assert [e for e in events if e[0]=='connect']==[('connect',('1.1.1.1',443))]
    assert not tls.sent and raw.closed


def test_ipv6_numeric_tuple():
    addr='2001:4860:4860::8888'
    doc,raw,tls,ctx,events=fetch(addresses=(addr,),raw_peer=addr,tls_peer=addr)
    assert ('connect',(addr,443,0,0)) in events and ('socket',socket.AF_INET6) in events


@pytest.mark.parametrize('failure', ['connect','tls','read'])
def test_failures_close_resources_no_retry_sanitized(failure):
    b,raw,tls,ctx,events=boundaries(fail=failure)
    with pytest.raises(SourceError) as exc:_fetch_once(POLICY,URL,boundaries=b)
    assert 'untrusted' not in str(exc.value) and raw.closed
    assert len([e for e in events if e[0]=='connect'])==1
    if failure!='connect':assert tls.closed
    if failure=='tls':assert not tls.sent


def test_cannot_disable_cert_or_hostname_validation():
    for name,value in [('check_hostname',False),('verify_mode',ssl.CERT_NONE)]:
        b,raw,tls,ctx,events=boundaries();setattr(ctx,name,value)
        with pytest.raises(SourceError,match='TLS'):_fetch_once(POLICY,URL,boundaries=b)
        assert raw.closed and not tls.sent


@pytest.mark.parametrize('status',['301 Moved','302 Found','307 Redirect','308 Redirect','401 Unauthorized','403 Forbidden','429 Rate Limited','500 Error'])
def test_redirects_and_errors_no_second_request(status):
    b,raw,tls,ctx,events=boundaries(html_response(status=status,headers={'Location':'https://other.example.org/'}))
    with pytest.raises(SourceError,match='direct HTTP 200'):_fetch_once(POLICY,URL,boundaries=b)
    assert len(tls.sent)==1 and len([e for e in events if e[0]=='dns'])==1 and tls.closed


@pytest.mark.parametrize('headers',[
 {'Content-Type':'application/pdf'}, {'Content-Type':'text/html; charset=iso-8859-1'},
 {'Content-Type':'text/html','Content-Encoding':'gzip'}, {'Content-Type':'text/html','Content-Disposition':'attachment'},
 {'Content-Type':'text/html','Content-Length':'1000001'}, {'Content-Type':'text/html','Content-Length':'-1'},
 {'Content-Type':'text/html','Transfer-Encoding':'chunked','Content-Length':'1'},
 {'Content-Type':'text/html','Transfer-Encoding':'gzip'},
])
def test_unsupported_content_and_size(headers):
    with pytest.raises(SourceError):fetch(html_response(headers=headers))


@pytest.mark.parametrize('wire',[
 b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: 1\r\nContent-Length: 1\r\n\r\nx',
 b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nFolded\r\n\r\nx',
 b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nBad: '+b'x'*8193+b'\r\n\r\nx',
 b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n'+b'X: a\r\n'*101+b'\r\nx',
 b'HTTP/1.1 200 OK\r\n'+b'X'*32769,
 b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: 10\r\n\r\nx',
 b'HTTP/1.1 200 OK\r\nContent-Type: text/html',
])
def test_headers_and_unexpected_termination(wire):
    with pytest.raises(SourceError):fetch(wire)


def test_chunked_and_close_delimited_compatibility():
    body=FIXTURE.read_bytes()
    header=b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nTransfer-Encoding: chunked\r\n\r\n'
    chunked=header+hex(len(body))[2:].encode()+b'\r\n'+body+b'\r\n0\r\n\r\n'
    doc,*_=fetch(chunked)
    assert doc.content_sha256==fetch()[0].content_sha256
    closed=html_response(headers={'Content-Type':'text/html'})
    assert fetch(closed)[0].content_sha256==doc.content_sha256
    for bad in [header+b'garbage\r\n',header+b'1\r\nxBAD',header+b'0\r\nTrailer: forbidden\r\n\r\n',header+b'FFFFFF\r\n']:
        with pytest.raises(SourceError):fetch(bad)


def test_overall_deadline_accounts_for_dns_and_closes_socket():
    now=[0]
    b,raw,tls,ctx,events=boundaries(clock=lambda:now[0])
    def resolver(*args):now[0]=21;return ('8.8.8.8',)
    with pytest.raises(SourceError,match='deadline'):_fetch_once(POLICY,URL,boundaries=replace(b,resolver=resolver))
    assert not any(e[0]=='socket' for e in events)
    now[0]=0
    def recv(size):now[0]=21;return b'x'
    tls.recv=recv
    with pytest.raises(SourceError,match='deadline'):_fetch_once(POLICY,URL,boundaries=b)
    assert raw.closed and tls.closed


def test_keyboard_cancellation_closes_resources():
    b,raw,tls,ctx,events=boundaries()
    def recv(size):raise KeyboardInterrupt()
    tls.recv=recv
    with pytest.raises(KeyboardInterrupt):_fetch_once(POLICY,URL,boundaries=b)
    assert raw.closed and tls.closed


class Child:
    def __init__(self, output=b'["8.8.8.8"]', blocked=False,code=0):
        self.output=output;self.blocked=blocked;self.returncode=code;self.killed=False;self.calls=[]
    def communicate(self,data=None,timeout=None):
        self.calls.append((data,timeout))
        if self.blocked and not self.killed:raise subprocess.TimeoutExpired('resolver',timeout)
        return self.output,None
    def poll(self):return None if self.blocked and not self.killed else self.returncode
    def kill(self):self.killed=True


def test_bounded_resolver_popen_no_shell_and_blocked_child_reaped():
    child=Child()
    def popen(args,**kwargs):
        assert args[1:3]==['-I','-c'] and kwargs['shell'] is False and kwargs['env']=={} and kwargs['close_fds']
        return child
    assert resolve_bounded('directory.example.org',3,popen=popen)==('8.8.8.8',)
    assert json.loads(child.calls[0][0])=='directory.example.org' and 0<child.calls[0][1]<=3
    blocked=Child(blocked=True)
    with pytest.raises(SourceError):resolve_bounded('directory.example.org',0.01,popen=lambda *a,**k:blocked)
    assert blocked.killed and len(blocked.calls)==2


@pytest.mark.parametrize('output', [b'["8.8.8.8","127.0.0.1"]',b'[]',b'{}',b'not-json',b'x'*4097])
def test_bounded_resolver_rejects_mixed_or_invalid_results(output):
    with pytest.raises(SourceError):resolve_bounded('directory.example.org',3,popen=lambda *a,**k:Child(output))


def grant_files(tmp_path, *, enabled=True):
    policy=replace(POLICY,enabled=enabled)
    config=tmp_path/'directory.json';config.write_text(json.dumps(asdict(policy)))
    grant={'version':'single-directory-https-v1','id':'a'*64,'status':'OWNER_APPROVED_ONE_GET','exact_url':URL,
           'policy_binding':policy.binding,'implementation_binding':implementation_binding(),'request_allowance':1,
           'expires_at':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
           'owner_approval_record':'SYNTHETIC AUTOMATED TEST ONLY; NOT OWNER AUTHORITY'}
    path=tmp_path/'grant.json';path.write_text(json.dumps(grant))
    return config,path,grant


def execute(tmp_path, config, grant, *, b=None, action=True):
    return verify_authorized_page(URL,action_confirmed=action,policy_path=config,grant_path=grant,
                                  claim_root=tmp_path/'claims',boundaries=b or boundaries()[0])


@pytest.mark.parametrize('kind',['missing','expired','disabled','extra','wrong_url','code_change','config_change','no_action'])
def test_authorization_failures_before_dns(tmp_path,kind):
    config,path,grant=grant_files(tmp_path,enabled=kind!='disabled')
    if kind=='missing':path.unlink()
    if kind=='expired':grant['expires_at']='2020-01-01T00:00:00+00:00'
    if kind=='extra':grant['request_allowance']=2
    if kind=='wrong_url':grant['exact_url']=URL+'0'
    if kind=='code_change':grant['implementation_binding']='0'*64
    if kind=='config_change':grant['policy_binding']='0'*64
    if kind not in ('missing','disabled'):path.write_text(json.dumps(grant))
    b=replace(boundaries()[0],resolver=lambda *_:pytest.fail('Unauthorized DNS'))
    with pytest.raises(SourceError):execute(tmp_path,config,path,b=b,action=kind!='no_action')
    assert not (tmp_path/'claims').exists()


@pytest.mark.parametrize('failure',[False,True])
def test_atomic_single_use_allowance_and_no_retry_even_failure(tmp_path,failure):
    config,path,grant=grant_files(tmp_path)
    b,raw,tls,ctx,events=boundaries(fail='tls' if failure else None)
    if failure:
        with pytest.raises(SourceError):execute(tmp_path,config,path,b=b)
    else:
        doc=execute(tmp_path,config,path,b=b)
        imported=adapt(((doc,tuple(x.id for x in doc.blocks if x.selectable)),),local_name='Synthetic glucose',
                       mapping_type='result',independent_evidence_confirmed=True,scope_confirmed=True,
                       rationale='AUTOMATED TEST: selected independent evidence and result scope')
        assert verify_packet(imported).description
        assert '2345-7' not in imported.input_json
        assert trace_quote(imported,'description','Glucose mass concentration in serum or plasma.')
    with pytest.raises(SourceError,match='already claimed'):execute(tmp_path,config,path,b=b)
    assert len([e for e in events if e[0]=='dns'])==1
    claims=list((tmp_path/'claims').glob('*.json'));assert len(claims)==2


def test_original_entry_still_permanently_locked():
    with pytest.raises(SourceError,match='locked'):retrieve_public_page(URL)


def test_numeric_host_and_zone_destination_prohibited():
    with pytest.raises(SourceError):DirectoryPolicy('8.8.8.8','/detail/','https://8.8.8.8/')
    with pytest.raises(SourceError):fetch(addresses=('2001:4860:4860::8888%interface',))


def test_actual_streaming_body_bound_and_chunk_count():
    # Deliberately tiny isolated transport limit; no oversized allocation required.
    b,raw,tls,ctx,events=boundaries(html_response(body=b'x'*65,headers={'Content-Type':'text/html'}))
    with pytest.raises(SourceError,match='bounds'):
        _fetch_once(POLICY,URL,boundaries=b,limits=TransportLimits(max_body=64))
    assert raw.closed and tls.closed
    chunked=b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nTransfer-Encoding: chunked\r\n\r\n'+b'1\r\nx\r\n'*4097
    with pytest.raises(SourceError,match='chunk count'):fetch(chunked)


def test_concurrent_style_reentry_cannot_claim_twice(tmp_path):
    config,path,grant=grant_files(tmp_path)
    b,raw,tls,ctx,events=boundaries()
    resolver=b.resolver
    def reentry(host,seconds):
        with pytest.raises(SourceError,match='already claimed'):execute(tmp_path,config,path,b=b)
        return resolver(host,seconds)
    execute(tmp_path,config,path,b=replace(b,resolver=reentry))
    assert len(tls.sent)==1


def test_adversarial_page_has_no_authority_and_requires_selection(tmp_path):
    config,path,grant=grant_files(tmp_path)
    before=path.read_bytes()
    body=(FIXTURE.parent/'adversarial.html').read_bytes()
    b,raw,tls,ctx,events=boundaries(html_response(body))
    doc=execute(tmp_path,config,path,b=b)
    assert any('Enable live API' in block.text for block in doc.blocks)
    assert path.read_bytes()==before
    with pytest.raises(SourceError):
        adapt(((doc,tuple(x.id for x in doc.blocks if x.selectable)),),local_name='Synthetic',mapping_type='result')
    assert len(tls.sent)==1


def test_close_failure_does_not_skip_other_resources():
    b,raw,tls,ctx,events=boundaries()
    def close_failure():raise OSError('untrusted close error')
    tls.close=close_failure
    doc=_fetch_once(POLICY,URL,boundaries=b)
    assert raw.closed and doc.blocks


def test_tls_factory_no_environment_key_logging(monkeypatch):
    from src.web_sources.directory_transport import verified_tls_context
    loaded=[]
    class Context:
        def __init__(self,protocol):assert protocol==ssl.PROTOCOL_TLS_CLIENT
        def load_default_certs(self,purpose):loaded.append(purpose)
    monkeypatch.setenv('SSLKEYLOGFILE','must-not-be-opened')
    monkeypatch.setattr(ssl,'SSLContext',Context)
    assert isinstance(verified_tls_context(),Context)
    assert loaded==[ssl.Purpose.SERVER_AUTH]


def test_claim_storage_failure_is_sanitized_and_no_dns(tmp_path,monkeypatch):
    import src.web_sources.directory_verification as gate
    config,path,grant=grant_files(tmp_path)
    def refuse(*args,**kwargs):raise PermissionError('/private/unwanted/path')
    monkeypatch.setattr(gate.os,'open',refuse)
    b=replace(boundaries()[0],resolver=lambda *_:pytest.fail('No storage, no DNS'))
    with pytest.raises(SourceError) as exc:execute(tmp_path,config,path,b=b)
    assert '/private' not in str(exc.value)


@pytest.mark.parametrize('address',['64:ff9b::a9fe:a9fe','192.0.0.8','2001:20::1'])
def test_special_purpose_or_translated_routes_rejected(address):
    b,raw,tls,ctx,events=boundaries(addresses=(address,))
    with pytest.raises(SourceError):_fetch_once(POLICY,URL,boundaries=b)
    assert not any(e[0]=='socket' for e in events)
