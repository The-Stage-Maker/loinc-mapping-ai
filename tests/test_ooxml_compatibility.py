"""Synthetic package-only experiments. No app/clinical readiness, official data edits or network."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import re,stat,warnings
from xml.etree import ElementTree as E
from zipfile import ZipFile,ZipInfo
import pytest
from openpyxl import Workbook,load_workbook
from openpyxl.comments import Comment
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.styles import PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule
from scripts.ooxml_compatibility import (MAIN,REL,OFFICE,TITLES,ProbeError,inspect_package,
    apply_probe,verify_probe,encode_text,decode_text)
from scripts.workbook_compatibility_probe import SYNTHETIC_VALUES,REJECTED_VALUES


def repack(data,changes=None,additions=None):
    result=BytesIO()
    with ZipFile(BytesIO(data)) as src,ZipFile(result,'w') as dst:
        for i in src.infolist():dst.writestr(deepcopy(i),(changes or {}).get(i.filename,src.read(i)))
        for name,value in (additions or {}).items():dst.writestr(name,value)
    return result.getvalue()


@pytest.fixture
def synthetic_package():
    # Author only a synthetic INPUT fixture. Candidate output is never saved by openpyxl.
    w=Workbook();w.active.title='Submitter Information';s=w.create_sheet('Submission');e=w.create_sheet('Example Submission')
    for col,title in zip(['F','J','K','N'],TITLES):s[col+'1']=title
    s['F1'].comment=Comment('Synthetic guidance must remain intact.','Synthetic fixture')
    e['A1']='Synthetic example, never copied';e['A2']='=2+2'  # preserved, never executed
    w.defined_names.add(DefinedName('SyntheticName',attr_text="'Submitter Information'!$B$2"))
    s['J3']='Synthetic unrelated lower row';s.column_dimensions['F'].width=31
    dv=DataValidation(type='list',formula1='"Synthetic A,Synthetic B"');dv.add('K4');s.add_data_validation(dv)
    s.conditional_formatting.add('J4',CellIsRule(operator='greaterThan',formula=['1']))
    blob=BytesIO();w.save(blob);w.close();return blob.getvalue()


def pin(data):return sha256(data).hexdigest()
def target(data):return inspect_package(data,pin(data)).target


@pytest.mark.parametrize('value',list(SYNTHETIC_VALUES.values()),ids=list(SYNTHETIC_VALUES))
def test_literal_values_and_unrelated_parts_preserved(synthetic_package,value):
    data=synthetic_package;out,r=apply_probe(data,pin(data),{'F2':value})
    assert r['gate']=='PASS' and r['inventory_identical'] and r['unrelated_target_xml_bytes_identical']
    assert r['cells']['F2']['logical_value']==value and r['cells']['F2']['type']=='s'
    assert all(x['unchanged'] for x in r['entry_hashes'] if x['entry']!=r['target_part'])
    with ZipFile(BytesIO(out)) as z:
        root=E.fromstring(z.read(r['target_part']));assert root.find('.//{'+MAIN+'}c[@r="F2"]/{'+MAIN+'}f') is None
    assert pin(data)==pin(synthetic_package)


@pytest.mark.parametrize('value',list(REJECTED_VALUES.values()),ids=list(REJECTED_VALUES))
def test_invalid_values_rejected_not_truncated(synthetic_package,value):
    with pytest.raises(ProbeError):apply_probe(synthetic_package,pin(synthetic_package),{'F2':value})


@pytest.mark.parametrize('value',['_x0041_','_x005F_','_x005F_x0041_','_x0000_','_x005f_x005F_','_x000D_\r\n','A'*32767])
def test_st_xstring_escape_boundaries(value):
    assert decode_text(encode_text(value))==value


@pytest.mark.parametrize('edits',[{'F1':'Synthetic overwrite'}, {'F3':'Synthetic overwrite'},{'A2':'Synthetic unmapped'},{'F2':12},{}])
def test_only_authorized_literal_row_two_cells(synthetic_package,edits):
    with pytest.raises(ProbeError):apply_probe(synthetic_package,pin(synthetic_package),edits)


def test_hash_binding_is_mandatory(synthetic_package):
    with pytest.raises(ProbeError,match='hash'):apply_probe(synthetic_package,'0'*64,{'F2':'Synthetic'})


@pytest.mark.parametrize('value',['Synthetic pre-existing value','=2+2'])
def test_existing_text_and_formula_never_overwritten(synthetic_package,value):
    data=synthetic_package;name=target(data)
    with ZipFile(BytesIO(data)) as z:raw=z.read(name)
    node=b'<row r="2"><c r="F2" t="inlineStr"><is><t>Synthetic pre-existing value</t></is></c></row>' if not value.startswith('=') else b'<row r="2"><c r="F2"><f>2+2</f><v/></c></row>'
    raw=raw.replace(b'<row r="3"',node+b'<row r="3"',1);data=repack(data,{name:raw})
    with pytest.raises(ProbeError,match='overwrite'):apply_probe(data,pin(data),{'F2':'Synthetic new text'})


def test_blank_cells_keep_styles_and_order(synthetic_package):
    w=load_workbook(BytesIO(synthetic_package));s=w['Submission'];s['F2'].fill=PatternFill('solid',fgColor='00FF00');s['F2'].number_format='@';s['N2'].fill=PatternFill('solid',fgColor='FFFF00');s.row_dimensions[2].height=42
    blob=BytesIO();w.save(blob);w.close();data=blob.getvalue()
    out,r=apply_probe(data,pin(data),{'J2':'Synthetic new','F2':'Synthetic styled'})
    a=load_workbook(BytesIO(data));b=load_workbook(BytesIO(out))
    try:
        assert a['Submission']['F2']._style==b['Submission']['F2']._style
        assert a['Submission']['N2']._style==b['Submission']['N2']._style
        assert b['Submission'].row_dimensions[2].height==42
    finally:a.close();b.close()
    with ZipFile(BytesIO(out)) as z:row=E.fromstring(z.read(r['target_part'])).find('.//{'+MAIN+'}row[@r="2"]');assert [c.get('r') for c in row]==['F2','J2','N2']


def test_self_closing_blank_row(synthetic_package):
    name=target(synthetic_package)
    with ZipFile(BytesIO(synthetic_package)) as z:raw=z.read(name)
    raw=raw.replace(b'<row r="3"',b'<row r="2" ht="42" customHeight="1"/><row r="3"',1)
    data=repack(synthetic_package,{name:raw});_,r=apply_probe(data,pin(data),{'F2':'Synthetic blank-row expansion'})
    assert r['gate']=='PASS'


def test_relationship_resolution_and_namespace_metadata_not_assumed(synthetic_package):
    name=target(synthetic_package);new_name='xl/worksheets/synthetic-renamed.xml'
    with ZipFile(BytesIO(synthetic_package)) as z:parts={n:z.read(n) for n in z.namelist()}
    # Change relationship IDs, filenames and prefixes in this isolated INPUT fixture.
    book='xl/workbook.xml';rels='xl/_rels/workbook.xml.rels';root=E.fromstring(parts[book]);sh=next(x for x in root.find('{'+MAIN+'}sheets') if x.get('name')=='Submission');rid=sh.get('{'+OFFICE+'}id');sh.set('{'+OFFICE+'}id','synthetic-rId99');sh.set('sheetId','72');parts[book]=E.tostring(root)
    rr=E.fromstring(parts[rels]);r=next(x for x in rr if x.get('Id')==rid);r.set('Id','synthetic-rId99');r.set('Target','/xl/worksheets/synthetic-renamed.xml'.lstrip('/').removeprefix('xl/'));parts[rels]=E.tostring(rr)
    parts['xl/worksheets/_rels/synthetic-renamed.xml.rels']=parts.pop('xl/worksheets/_rels/sheet2.xml.rels')
    raw=parts.pop(name);E.register_namespace('s',MAIN);tree=E.fromstring(raw);raw=E.tostring(tree)
    raw=raw.replace(b'<s:worksheet ',b'<s:worksheet xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:x14ac="urn:synthetic-unused" mc:Ignorable="x14ac" ',1)
    raw=raw.replace(b'</s:sheetData>',b'</s:sheetData><!--Synthetic keep--><?synthetic keep?><x14ac:metadata keep="yes">Synthetic extension payload</x14ac:metadata>',1);parts[new_name]=raw
    ct=E.fromstring(parts['[Content_Types].xml']);entry=next(x for x in ct if x.get('PartName')=='/'+name);entry.set('PartName','/'+new_name);parts['[Content_Types].xml']=E.tostring(ct)
    # Source has no worksheet relationship part for this simple synthetic sheet.
    output=BytesIO()
    with ZipFile(output,'w') as z:
        for n,content in parts.items():z.writestr(n,content)
    data=output.getvalue();out,report=apply_probe(data,pin(data),{'F2':'Synthetic prefixed worksheet'})
    assert report['target_part']==new_name and report['unrelated_target_xml_bytes_identical']
    with ZipFile(BytesIO(out)) as z:
        assert b'xmlns:x14ac="urn:synthetic-unused"' in z.read(new_name)
        assert b'<!--Synthetic keep--><?synthetic keep?>' in z.read(new_name)


@pytest.mark.parametrize('kind',['duplicate','traversal','signature','external','dangling','macro','dtd','notzip','encryption','symlink','protection'])
def test_unsupported_packages_rejected(synthetic_package,kind):
    data=synthetic_package
    if kind=='notzip':data=b'Synthetic not an unencrypted ZIP'
    elif kind=='duplicate':
        out=BytesIO(data)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with ZipFile(out,'a') as z:z.writestr('xl/workbook.xml',z.read('xl/workbook.xml'))
        data=out.getvalue()
    elif kind in {'traversal','signature','macro'}:
        names={'traversal':'../unsafe.xml','signature':'_xmlsignatures/synthetic.xml','macro':'xl/vbaProject.bin'};data=repack(data,additions={names[kind]:b'<synthetic/>'})
    elif kind in {'external','dangling'}:
        with ZipFile(BytesIO(data)) as z:root=E.fromstring(z.read('_rels/.rels'))
        if kind=='external':root[0].set('TargetMode','External')
        else:root[0].set('Target','missing.xml')
        data=repack(data,{'_rels/.rels':E.tostring(root)})
    elif kind=='dtd':
        with ZipFile(BytesIO(data)) as z:raw=z.read('xl/workbook.xml')
        data=repack(data,{'xl/workbook.xml':b'<!DOCTYPE workbook [<!ENTITY x SYSTEM "file:///synthetic-forbidden">]>'+raw})
    elif kind=='encryption':
        raw=bytearray(data);at=raw.index(b'PK\x01\x02');raw[at+8]|=1;data=bytes(raw)
    elif kind=='symlink':
        out=BytesIO(data)
        with ZipFile(out,'a') as z:
            entry=ZipInfo('synthetic-link');entry.create_system=3;entry.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(entry,'/synthetic')
        data=out.getvalue()
    else:
        name=target(data)
        with ZipFile(BytesIO(data)) as z:raw=z.read(name)
        data=repack(data,{name:raw.replace(b'<sheetData>',b'<sheetProtection sheet="1"/><sheetData>',1)})
    with pytest.raises(ProbeError):apply_probe(data,pin(data),{'F2':'Synthetic test'})


@pytest.mark.parametrize('kind',['non_target','namespace','comment','dimension','formula'])
def test_independent_verifier_rejects_unauthorized_changes(synthetic_package,kind):
    data=synthetic_package;out,r=apply_probe(data,pin(data),{'F2':'Synthetic text'});name=r['target_part']
    with ZipFile(BytesIO(out)) as z:raw=z.read(name)
    if kind=='non_target':
        with ZipFile(BytesIO(out)) as z:content=z.read('docProps/core.xml')
        out=repack(out,{'docProps/core.xml':content.replace(b'</cp:coreProperties>',b'<!--Synthetic unapproved--></cp:coreProperties>')})
    else:
        if kind=='namespace':raw=raw.replace(b'<worksheet ',b'<worksheet xmlns:synthetic="urn:unapproved" ',1)
        elif kind=='comment':raw=raw.replace(b'</sheetData>',b'</sheetData><!--Synthetic unauthorized-->')
        elif kind=='dimension':raw=raw.replace(b'ref="F1:N3"',b'ref="A1:XFD1048576"')
        elif kind=='formula':raw=raw.replace(b'<t xml:space="preserve">Synthetic text</t>',b'<t xml:space="preserve">Synthetic text<f>2+2</f></t>')
        out=repack(out,{name:raw})
    with pytest.raises(ProbeError):verify_probe(data,out,pin(data),{'F2':'Synthetic text'})


@pytest.mark.parametrize('coordinate',['XFE2','F1048577','F0','F-1'])
def test_out_of_bounds_coordinates_rejected_before_readback(synthetic_package,coordinate):
    name=target(synthetic_package)
    with ZipFile(BytesIO(synthetic_package)) as z:raw=z.read(name)
    raw=raw.replace(b'r="J3"',('r="'+coordinate+'"').encode(),1)
    data=repack(synthetic_package,{name:raw})
    with pytest.raises(ProbeError):apply_probe(data,pin(data),{'F2':'Synthetic bounded input'})
