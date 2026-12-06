"""Package-preserving row-2 XML core; callers must independently enforce authorization.

No app imports, disk writers, providers or download actions. ZIP contents are never extracted.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass,field
from hashlib import sha256
from io import BytesIO
import posixpath
import re
import stat
import warnings
from xml.parsers import expat
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape,quoteattr
from zipfile import ZipFile,BadZipFile,ZIP_STORED,ZIP_DEFLATED
from openpyxl import load_workbook
from openpyxl.utils.cell import coordinate_to_tuple,get_column_letter,range_boundaries

MAIN='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
OFFICE='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
TITLES=('Local Test Name','Test Description','Local Units Of Measure','Answers')
MAX_PACKAGE=32*1024*1024
MAX_PART=8*1024*1024
ESCAPE_LIKE=re.compile(r'_x[0-9A-Fa-f]{4}_')


class ProbeError(ValueError):pass


@dataclass
class Node:
    name:str
    attrs:dict[str,str]
    start:int
    start_end:int
    self_closing:bool
    children:list['Node']=field(default_factory=list)
    end_start:int=0
    end:int=0


def parse_xml(data:bytes) -> Node:
    """Bounded Expat parse with byte spans; reject DTD/entities instead of resolving them."""
    if len(data)>MAX_PART or data.startswith((b'\xff\xfe',b'\xfe\xff')):raise ProbeError('Unsupported XML size/encoding.')
    declaration=re.match(br'\s*<\?xml[^?]*encoding=[\"\']([^\"\']+)',data)
    if declaration and declaration.group(1).lower() not in {b'utf-8',b'utf8'}:raise ProbeError('Only UTF-8 XML is supported.')
    p=expat.ParserCreate(namespace_separator='|');stack=[];roots=[];count=0
    def forbidden(*_):raise ProbeError('DTD/entity declarations are unsupported.')
    p.StartDoctypeDeclHandler=forbidden;p.EntityDeclHandler=forbidden;p.ExternalEntityRefHandler=forbidden
    def tag_end(at):
        quote=None
        for i in range(at,len(data)):
            c=data[i]
            if c in (34,39):
                if quote is None:quote=c
                elif quote==c:quote=None
            if c==62 and quote is None:return i+1
        raise ProbeError('Unterminated XML tag.')
    def start(name,attrs):
        nonlocal count
        count+=1
        if count>100000 or len(stack)>128:raise ProbeError('XML structural bound exceeded.')
        at=p.CurrentByteIndex;end=tag_end(at);node=Node(name,dict(attrs),at,end,data[at:end].rstrip().endswith(b'/>'))
        if stack:stack[-1].children.append(node)
        else:roots.append(node)
        stack.append(node)
    def end(name):
        node=stack.pop();node.end_start=node.start_end if node.self_closing else p.CurrentByteIndex
        node.end=node.start_end if node.self_closing else tag_end(p.CurrentByteIndex)
    p.StartElementHandler=start;p.EndElementHandler=end
    try:p.Parse(data,True)
    except (expat.ExpatError,UnicodeError) as exc:raise ProbeError('Malformed XML.') from exc
    if len(roots)!=1:raise ProbeError('One XML root required.')
    return roots[0]


def children(node:Node,local:str):return [n for n in node.children if n.name==MAIN+'|'+local]
def one(node:Node,local:str):
    found=children(node,local)
    if len(found)!=1:raise ProbeError('Expected a unique '+local+' element.')
    return found[0]


def safe_name(name:str):
    if not name or name.startswith('/') or any(c in name for c in '\\:%?#') or any(ord(c)<32 for c in name) or any(p in {'','.','..'} for p in name.split('/')):
        raise ProbeError('Unsafe or unsupported package path.')


def resolve(owner:str,target:str) -> str:
    if not target or target.startswith('//') or any(c in target for c in '\\:%?#'):raise ProbeError('Unsupported relationship URI.')
    name=posixpath.normpath(target[1:] if target.startswith('/') else posixpath.join(posixpath.dirname(owner),target));safe_name(name);return name


def relationship_part(owner:str):
    return posixpath.join(posixpath.dirname(owner),'_rels',posixpath.basename(owner)+'.rels') if owner else '_rels/.rels'


@dataclass
class Package:
    data:bytes
    parts:dict[str,bytes]
    target:str
    allowed:dict[str,str]


def inspect_package(data:bytes,expected_sha256:str,*,headers:tuple[str,...]=TITLES) -> Package:
    if sha256(data).hexdigest()!=expected_sha256:raise ProbeError('Template hash changed.')
    if len(data)>MAX_PACKAGE:raise ProbeError('Package byte bound exceeded.')
    try:
        with ZipFile(BytesIO(data)) as z:
            infos=z.infolist();names=[i.filename for i in infos]
            if not infos or len(infos)>256 or len(set(n.lower() for n in names))!=len(names):raise ProbeError('Duplicate/ambiguous or excessive ZIP entries.')
            total=0
            for i in infos:
                safe_name(i.filename);total+=i.file_size
                if i.flag_bits&1 or i.compress_type not in {ZIP_STORED,ZIP_DEFLATED} or i.file_size>MAX_PART or total>MAX_PACKAGE:
                    raise ProbeError('Encrypted, unsupported or excessive ZIP entry.')
                if stat.S_ISLNK(i.external_attr>>16):raise ProbeError('ZIP symlinks unsupported.')
                low=i.filename.lower()
                if any(x in low for x in ['signature','vbaproject','externallinks','embeddings/','activex/','connections','calcchain','charts/','customxml/','threadedcomment','pivot','querytable']):
                    raise ProbeError('Unsupported signed/executable/linked/complex package.')
            if z.testzip() is not None:raise ProbeError('ZIP CRC integrity failed.')
            parts={i.filename:z.read(i) for i in infos}
    except (BadZipFile,RuntimeError,NotImplementedError) as exc:raise ProbeError('Not a supported unencrypted XLSX ZIP.') from exc
    for name,content in parts.items():
        if name.endswith(('.xml','.rels','.vml')):
            node=parse_xml(content)
            if node.name==MAIN+'|worksheet':
                pending=[node]
                while pending:
                    item=pending.pop();pending.extend(item.children)
                    if item.name==MAIN+'|row':
                        if not item.attrs.get('r','').isdigit() or not 1<=int(item.attrs['r'])<=1048576:raise ProbeError('Unsupported row coordinate.')
                    if item.name==MAIN+'|c':
                        ref=item.attrs.get('r','')
                        if not re.fullmatch(r'[A-Z]{1,3}[1-9][0-9]{0,6}',ref):raise ProbeError('Unsupported cell coordinate.')
                        row,col=coordinate_to_tuple(ref)
                        if row>1048576 or col>16384:raise ProbeError('Cell coordinate exceeds Excel bounds.')
    if '[Content_Types].xml' not in parts:raise ProbeError('Missing OPC content types.')
    if b'macroenabled' in parts['[Content_Types].xml'].lower() or b'digital-signature' in parts['[Content_Types].xml'].lower():raise ProbeError('Unsupported package content type.')
    content_types=ET.fromstring(parts['[Content_Types].xml'])
    ct_ns='http://schemas.openxmlformats.org/package/2006/content-types'
    if content_types.tag!='{'+ct_ns+'}Types':raise ProbeError('Unsupported OPC content-types namespace.')
    overrides={};defaults={}
    for entry in content_types:
        if entry.tag=='{'+ct_ns+'}Override':
            key=entry.get('PartName','')
            if not key.startswith('/') or key in overrides:raise ProbeError('Ambiguous OPC override.')
            safe_name(key[1:]);overrides[key]=entry.get('ContentType')
        elif entry.tag=='{'+ct_ns+'}Default':
            key=entry.get('Extension','')
            if not key or key in defaults:raise ProbeError('Ambiguous OPC default.')
            defaults[key]=entry.get('ContentType')
        else:raise ProbeError('Unsupported OPC content-types structure.')
    def content_type(name):return overrides.get('/'+name,defaults.get(name.rsplit('.',1)[-1]))
    def rels(owner):
        part=relationship_part(owner)
        if part not in parts:raise ProbeError('Missing package relationships.')
        root=ET.fromstring(parts[part]);result={}
        if root.tag!='{'+REL+'}Relationships':raise ProbeError('Unsupported relationship namespace.')
        for r in root:
            if r.tag!='{'+REL+'}Relationship':raise ProbeError('Unsupported relationship structure.')
            rid=r.get('Id')
            if not rid or rid in result or r.get('TargetMode','Internal')!='Internal':raise ProbeError('Duplicate IDs or external relationship.')
            dest=resolve(owner,r.get('Target',''))
            if dest not in parts:raise ProbeError('Dangling package relationship.')
            result[rid]=(r.get('Type'),dest)
        return result
    # Validate every relationship file, including printer/comment relationships.
    for name in parts:
        if name.endswith('.rels'):
            if name=='_rels/.rels':owner=''
            else:
                directory,basename=posixpath.split(name)
                if not directory.endswith('_rels'):raise ProbeError('Unsupported relationship part path.')
                owner=posixpath.join(posixpath.dirname(directory),basename[:-5])
                if owner not in parts:raise ProbeError('Orphan relationship part.')
            rels(owner)
    main=[dest for kind,dest in rels('').values() if kind==OFFICE+'/officeDocument']
    if len(main)!=1:raise ProbeError('Unique workbook relationship required.')
    workbook=main[0]
    if content_type(workbook)!='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml':raise ProbeError('Only ordinary XLSX workbook content is supported.')
    root=ET.fromstring(parts[workbook])
    if root.tag!='{'+MAIN+'}workbook':raise ProbeError('Unsupported workbook namespace.')
    sheets=root.find('{'+MAIN+'}sheets')
    chosen=[s for s in (sheets if sheets is not None else []) if s.get('name')=='Submission']
    if len(chosen)!=1 or chosen[0].get('state','visible')!='visible':raise ProbeError('Unique visible Submission sheet required.')
    kind,target=rels(workbook).get(chosen[0].get('{'+OFFICE+'}id'),(None,None))
    if kind!=OFFICE+'/worksheet':raise ProbeError('Submission must resolve to a worksheet.')
    if content_type(target)!='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml':raise ProbeError('Worksheet content type mismatch.')
    sheet=parse_xml(parts[target])
    if sheet.name!=MAIN+'|worksheet' or children(sheet,'sheetProtection'):raise ProbeError('Protected/unsupported submission worksheet.')
    if children(sheet,'mergeCells') or children(sheet,'tableParts'):raise ProbeError('Merged/table submission layout unsupported.')
    # Verify field locations from real headers; never guess ZIP filenames or sheet IDs.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');book=load_workbook(BytesIO(data),data_only=False,keep_links=False)
        try:
            discovered={}
            for c in book['Submission'][1]:
                if c.value in headers:
                    if c.value in discovered:raise ProbeError('Ambiguous data-entry header.')
                    discovered[c.value]=get_column_letter(c.column)+'2'
        except ProbeError:raise
        except (ValueError,KeyError,IndexError,TypeError) as exc:raise ProbeError('Independent reader rejected package structure.') from exc
        finally:book.close()
        if caught:raise ProbeError('Reader reported unsupported workbook features.')
    if set(discovered)!=set(headers):raise ProbeError('Verified submission headers missing.')
    return Package(data,parts,target,discovered)


def encode_text(value:str) -> str:
    if not isinstance(value,str):raise ProbeError('Only literal strings are supported.')
    if any((ord(c)<32 and c not in '\t\n\r') or 0x7f<=ord(c)<=0x9f or 0xd800<=ord(c)<=0xdfff or ord(c)&0xffff in {0xfffe,0xffff} for c in value):
        raise ProbeError('Unsupported control/noncharacter in cell text.')
    if len(value.encode('utf-16-le'))//2>32767:raise ProbeError('Excel cell text limit exceeded.')
    # Escape original escape-like underscores FIRST; do not recursively decode/re-escape.
    encoded=ESCAPE_LIKE.sub(lambda m:'_x005F_'+m.group()[1:],value).replace('\r','_x000D_')
    if len(encoded.encode('utf-16-le'))//2>32767:raise ProbeError('Encoded cell text limit exceeded.')
    return encoded


def decode_text(value:str) -> str:
    # An escaped underscore followed by xHHHH_ is a literal escape token, consumed
    # atomically. A plain regex unescape would accidentally decode overlapping tails.
    pattern=r'_x005[Ff]_(x[0-9A-Fa-f]{4}_)|_x([0-9A-Fa-f]{4})_'
    return re.sub(pattern,lambda m:'_'+m.group(1) if m.group(1) else chr(int(m.group(2),16)),value)


def lexical_name(data:bytes,node:Node) -> str:
    match=re.match(br'<([A-Za-z_][A-Za-z0-9_.:-]*)',data[node.start:node.start_end])
    if not match:raise ProbeError('Unsupported XML lexical tag.')
    return match.group(1).decode('ascii')


def apply_probe(data:bytes,expected_sha256:str,edits:dict[str,str],*,headers:tuple[str,...]=TITLES) -> tuple[bytes,dict]:
    package=inspect_package(data,expected_sha256,headers=headers);raw=package.parts[package.target];root=parse_xml(raw)
    if not edits or len(edits)>len(headers) or not set(edits)<=set(package.allowed.values()):raise ProbeError('Only verified row-2 probe cells may be edited.')
    encoded={ref:encode_text(value) for ref,value in edits.items()}
    sd=one(root,'sheetData');dimension=one(root,'dimension')
    if sd.self_closing:raise ProbeError('Empty self-closing sheetData unsupported.')
    rows=children(sd,'row');numbers=[int(r.attrs.get('r','0')) for r in rows]
    if numbers!=sorted(set(numbers)) or any(i<1 for i in numbers):raise ProbeError('Invalid row ordering.')
    row=next((r for r in rows if r.attrs.get('r')=='2'),None)
    prefix=lexical_name(raw,sd).removesuffix('sheetData')
    def cell(ref):
        existing=next((c for c in children(row,'c') if c.attrs.get('r')==ref),None) if row else None
        if existing:
            # Only blank, value-free cells with ordinary style/coordinate/type attrs are safe.
            if existing.children or set(existing.attrs)-{'r','s','t'} or existing.attrs.get('t','n') not in {'n','s','inlineStr'}:
                raise ProbeError('Do not overwrite existing values, formulas or unsupported cells.')
            for k,v in existing.attrs.items():
                if k=='s' and not v.isdigit():raise ProbeError('Invalid existing cell style.')
        attrs=dict(existing.attrs) if existing else {'r':ref};attrs['t']='inlineStr'
        attributes=''.join(' '+k+'='+quoteattr(v) for k,v in attrs.items())
        text=escape(encoded[ref])
        return (f'<{prefix}c{attributes}><{prefix}is><{prefix}t xml:space="preserve">{text}</{prefix}t></{prefix}is></{prefix}c>').encode()
    patches=[]
    if row is None:
        newrow=(f'<{prefix}row r="2">'.encode()+b''.join(cell(ref) for ref in sorted(edits,key=coordinate_to_tuple))+f'</{prefix}row>'.encode())
        location=next((r.start for r in rows if int(r.attrs['r'])>2),sd.end_start)
        patches.append((location,location,newrow))
    else:
        if row.self_closing:
            opening=raw[row.start:row.start_end];opening=opening[:opening.rfind(b'/')]+b'>'
            body=b''.join(cell(ref) for ref in sorted(edits,key=coordinate_to_tuple))
            patches.append((row.start,row.end,opening+body+f'</{lexical_name(raw,row)}> '.rstrip().encode()))
        else:
            cells=children(row,'c');positions=[coordinate_to_tuple(c.attrs.get('r','')) for c in cells]
            if positions!=sorted(set(positions)) or any(r!=2 for r,c in positions):raise ProbeError('Invalid cell ordering.')
            insertions={}
            for ref in sorted(edits,key=coordinate_to_tuple):
                old=next((c for c in cells if c.attrs.get('r')==ref),None)
                if old:patches.append((old.start,old.end,cell(ref)))
                else:
                    location=next((c.start for c in cells if coordinate_to_tuple(c.attrs['r'])>coordinate_to_tuple(ref)),row.end_start)
                    insertions[location]=insertions.get(location,b'')+cell(ref)
            patches.extend((at,at,content) for at,content in insertions.items())
    old_range=dimension.attrs.get('ref','')
    try:left,top,right,bottom=range_boundaries(old_range)
    except ValueError as exc:raise ProbeError('Unsupported dimension reference.') from exc
    if not all(isinstance(x,int) for x in (left,top,right,bottom)) or not (1<=left<=right<=16384 and 1<=top<=bottom<=1048576):raise ProbeError('Unsupported dimension bounds.')
    cols=[coordinate_to_tuple(ref)[1] for ref in edits]
    new_range=f'{get_column_letter(min(left,*cols))}{min(top,2)}:{get_column_letter(max(right,*cols))}{max(bottom,2)}'
    dimension_tag=raw[dimension.start:dimension.start_end]
    pattern=br'(?<![\w:])ref\s*=\s*([\"\'])([^\"\']*)\1'
    if len(re.findall(pattern,dimension_tag))!=1:raise ProbeError('Ambiguous dimension attribute.')
    if new_range!=old_range:
        match=re.search(pattern,dimension_tag)
        patches.append((dimension.start+match.start(2),dimension.start+match.end(2),new_range.encode()))
    # Patches originate only from parser-identified exact spans; no global worksheet replacement.
    result=raw
    for start,end,content in sorted(patches,reverse=True):result=result[:start]+content+result[end:]
    parse_xml(result)
    output=BytesIO()
    with ZipFile(BytesIO(data)) as source,ZipFile(output,'w') as dest:
        dest.comment=source.comment
        for info in source.infolist():dest.writestr(deepcopy(info),result if info.filename==package.target else source.read(info))
    probe=output.getvalue();report=verify_probe(data,probe,expected_sha256,edits,headers=headers)
    report['patch_spans']=[{'start':a,'end':b,'new_bytes':len(c)} for a,b,c in sorted(patches)]
    return probe,report


def verify_probe(original:bytes,probe:bytes,expected_hash:str,edits:dict[str,str],*,headers:tuple[str,...]=TITLES) -> dict:
    package=inspect_package(original,expected_hash,headers=headers)
    if not edits or len(edits)>len(headers) or not set(edits)<=set(package.allowed.values()):raise ProbeError('Unauthorized verification cell set.')
    other=inspect_package(probe,sha256(probe).hexdigest(),headers=headers)
    if package.target!=other.target or set(package.parts)!=set(other.parts):raise ProbeError('Package inventory/target changed.')
    hashes=[]
    for name,content in package.parts.items():
        after=other.parts[name];same=content==after
        if name!=package.target and not same:raise ProbeError('Non-target part changed.')
        hashes.append({'entry':name,'before':sha256(content).hexdigest(),'after':sha256(after).hexdigest(),'unchanged':same})
    original_tree=ET.fromstring(package.parts[package.target]);changed=ET.fromstring(other.parts[package.target])
    def find(tree,ref):return tree.find('.//{'+MAIN+'}c[@r="'+ref+'"]')
    row2=changed.find('./{'+MAIN+'}sheetData/{'+MAIN+'}row[@r="2"]')
    readback={}
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');a=load_workbook(BytesIO(original),data_only=False,keep_links=False);b=load_workbook(BytesIO(probe),data_only=False,keep_links=False)
        try:
            if a.sheetnames!=b.sheetnames or dict(a.defined_names)!=dict(b.defined_names):raise ProbeError('Sheet order or named ranges changed.')
            for sh in a:
                target=b[sh.title]
                if sh.sheet_state!=target.sheet_state or sh.protection!=target.protection:raise ProbeError('Visibility/protection changed.')
                # Inspect explicitly loaded cells, avoiding expansion of a sparse grid.
                for c in list(sh._cells.values()):
                    if sh.title=='Submission' and c.coordinate in edits:continue
                    d=target[c.coordinate]
                    if (c.value,c.data_type,c._style,c.comment)!=(d.value,d.data_type,d._style,d.comment):raise ProbeError('Unrelated cell/value/style/comment changed.')
            for ref,value in edits.items():
                c=b['Submission'][ref];node=find(changed,ref)
                if node is None or node.get('t')!='inlineStr' or node.find('{'+MAIN+'}f') is not None or c.data_type!='s':raise ProbeError('Probe cell is not literal inline text.')
                is_node=node.find('{'+MAIN+'}is')
                wire=node.find('{'+MAIN+'}is/{'+MAIN+'}t')
                if len(node)!=1 or is_node is None or len(is_node)!=1 or wire is None or len(wire) or wire.attrib!={'{http://www.w3.org/XML/1998/namespace}space':'preserve'}:
                    raise ProbeError('Unsupported inline-string structure.')
                if wire is None or (wire.text or '')!=encode_text(value) or decode_text(wire.text or '')!=value or c.value!=encode_text(value):
                    raise ProbeError('Literal string value changed.')
                old=find(original_tree,ref)
                expected_attrs=dict(old.attrib) if old is not None else {'r':ref};expected_attrs['t']='inlineStr'
                if node.attrib!=expected_attrs:raise ProbeError('Existing cell attributes changed.')
                readback[ref]={'input':value,'openpyxl_raw':c.value,'logical_value':decode_text(c.value or ''),'type':c.data_type,'style_id':c.style_id,'has_formula':False}
                # Restore only authorized edits for independent structural comparison.
                index=list(row2).index(node)
                if old is not None:row2[index]=deepcopy(old)
                else:row2.remove(node)
        finally:a.close();b.close()
        if caught:raise ProbeError('Independent reader emitted warnings.')
    original_row=original_tree.find('./{'+MAIN+'}sheetData/{'+MAIN+'}row[@r="2"]')
    if original_row is None:
        if row2 is None or len(row2) or row2.attrib!={'r':'2'}:raise ProbeError('Unauthorized row content.')
        changed.find('{'+MAIN+'}sheetData').remove(row2)
    old_dim=original_tree.find('{'+MAIN+'}dimension');new_dim=changed.find('{'+MAIN+'}dimension')
    if new_dim is None or set(new_dim.attrib)!=set(old_dim.attrib):raise ProbeError('Unexpected dimension structure.')
    new_dimension=new_dim.get('ref')
    l,top,r,bottom=range_boundaries(old_dim.get('ref'));cols=[coordinate_to_tuple(ref)[1] for ref in edits]
    expected_dimension=f'{get_column_letter(min(l,*cols))}{min(top,2)}:{get_column_letter(max(r,*cols))}{max(bottom,2)}'
    if new_dimension!=expected_dimension:raise ProbeError('Nonminimal dimension update.')
    new_dim.set('ref',old_dim.get('ref'))
    # Independent byte-mask comparison also detects namespace-declaration, comment, PI,
    # extension, whitespace or attribute changes that ElementTree may normalize/ignore.
    old_raw=package.parts[package.target];new_raw=other.parts[package.target]
    def mask(raw,is_new):
        tree=parse_xml(raw);dim=one(tree,'dimension');sd=one(tree,'sheetData')
        span=raw[dim.start:dim.start_end]
        match=re.search(br'(?<![\w:])ref\s*=\s*([\"\'])([^\"\']*)\1',span)
        if not match:raise ProbeError('Missing lexical dimension reference.')
        replacements=[(dim.start+match.start(2),dim.start+match.end(2),b'DIMENSION')]
        target_row=next((r for r in children(sd,'row') if r.attrs.get('r')=='2'),None)
        source_row=next((r for r in children(one(parse_xml(old_raw),'sheetData'),'row') if r.attrs.get('r')=='2'),None)
        if is_new and source_row is None:
            body=raw[target_row.start_end:target_row.end_start]
            for node in sorted(children(target_row,'c'),key=lambda n:n.start,reverse=True):
                body=body[:node.start-target_row.start_end]+body[node.end-target_row.start_end:]
            if body:raise ProbeError('Unexpected inserted-row content.')
            replacements.append((target_row.start,target_row.end,b''))
        elif is_new and source_row.self_closing:
            body=raw[target_row.start_end:target_row.end_start]
            for node in sorted(children(target_row,'c'),key=lambda n:n.start,reverse=True):
                body=body[:node.start-target_row.start_end]+body[node.end-target_row.start_end:]
            if body:raise ProbeError('Unexpected content in expanded blank row.')
            replacements.append((target_row.start,target_row.end,old_raw[source_row.start:source_row.end]))
        elif target_row is not None:
            for ref in edits:
                node=next((c for c in children(target_row,'c') if c.attrs.get('r')==ref),None)
                old_node=find(original_tree,ref)
                if node:replacements.append((node.start,node.end,('CELL:'+ref).encode() if old_node is not None else b''))
        for a,b,content in sorted(replacements,reverse=True):raw=raw[:a]+content+raw[b:]
        return raw
    if mask(old_raw,False)!=mask(new_raw,True):raise ProbeError('Unrelated worksheet XML bytes changed.')
    if ET.tostring(original_tree)!=ET.tostring(changed):raise ProbeError('Unauthorized worksheet structural change.')
    return {'gate':'PASS','target_part':package.target,'authorized_cells':sorted(edits,key=coordinate_to_tuple),
        'dimension_before':old_dim.get('ref'),'dimension_after':new_dimension,'entry_hashes':hashes,
        'inventory_identical':True,'zip_crc':'PASS','xml_well_formed':'PASS','all_non_target_bytes_identical':True,'target_structural_comparison':'PASS','unrelated_target_xml_bytes_identical':True,
        'openpyxl_readback':'PASS','cells':readback,'native_excel_verified':False,
        'zip_binary_identity_claimed':False,'purpose':'Synthetic compatibility experiment only; NOT an approved submission DRAFT'}
