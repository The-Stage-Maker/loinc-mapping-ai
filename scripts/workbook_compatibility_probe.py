"""Offline synthetic package-preservation experiment. NOT an approved submission generator."""
import argparse,json,sys,tempfile
from hashlib import sha256
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.config import load_settings
from scripts.ooxml_compatibility import apply_probe,inspect_package,ProbeError

SYNTHETIC_VALUES={
    'ordinary':'Synthetic ordinary compatibility text',
    'unicode':'Synthetic α β 日本語 🧪',
    'whitespace':'  Synthetic leading and trailing whitespace  ',
    'multiline':'Synthetic first line\nsecond line\r\nthird line',
    'xml_sensitive':'Synthetic <tag> & "quotes" and apostrophe\'',
    'equals':'=1+1','plus':'+SYNTHETIC','minus':'-SYNTHETIC','at':'@SYNTHETIC',
    'leading_tab':'\t=1+1','leading_space':'  +SYNTHETIC',
    'ooxml_literal':'Synthetic _x0041_ _x005F_ _x0000_ _x005F_x0041_',
}
REJECTED_VALUES={'nul':'Synthetic\x00text','control':'Synthetic\x01text','c1':'Synthetic\x85text',
    'surrogate':'Synthetic\ud800text','noncharacter':'Synthetic\ufffftext','length':'S'*32768,'utf16_length':'🧪'*16384}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path,required=True,help='New JSON report; workbook probes are disposable temporary files.')
    args=parser.parse_args();settings=load_settings()
    if args.report.exists() or args.report.suffix!='.json' or args.report.resolve().is_relative_to(settings.source_dir):
        parser.error('Choose a new JSON report outside official sources.')
    before=settings.template_path.read_bytes();expected=json.loads((settings.project_root/'docs/workbook_template_inspection.json').read_text())['template_sha256']
    package=inspect_package(before,expected)
    edits={package.allowed['Local Test Name']:'Synthetic compatibility probe — NOT a submission',
        package.allowed['Test Description']:'  Synthetic α & <β>\nLiteral text  ',
        package.allowed['Local Units Of Measure']:'=SYNTHETIC()',
        package.allowed['Answers']:'Synthetic literal _x0041_ and _x005F_'}
    output,result=apply_probe(before,expected,edits)
    # Disposable output, not persistent output/, app state, readiness or a downloadable DRAFT.
    with tempfile.TemporaryDirectory(prefix='loinc-ooxml-probe-') as task_dir:
        path=Path(task_dir)/'SYNTHETIC_COMPATIBILITY_ONLY.xlsx';path.write_bytes(output)
        if sha256(path.read_bytes()).digest()!=sha256(output).digest():raise ProbeError('Temporary probe differs.')
        cases=[]
        for name,value in SYNTHETIC_VALUES.items():
            _,check=apply_probe(before,expected,{package.allowed['Local Test Name']:value})
            cases.append({'case':name,'synthetic':True,'result':check['gate'],'cell':check['cells'][package.allowed['Local Test Name']]})
        for name,value in REJECTED_VALUES.items():
            try:apply_probe(before,expected,{package.allowed['Local Test Name']:value})
            except ProbeError:cases.append({'case':name,'synthetic':True,'result':'SAFE_REJECTION'})
            else:raise ProbeError('Invalid string unexpectedly accepted.')
    if sha256(settings.template_path.read_bytes()).hexdigest()!=expected:raise ProbeError('Original changed.')
    result.update({'purpose':'Phase4A compatibility experiment only; no approved submission DRAFT/generator/UI',
        'template_sha256':expected,'original_unchanged':True,'literal_cases':cases,'temporary_probe_deleted':True,
        'programmatic_gate':'PASS','native_excel_gate':'NOT_VERIFIED',
        'overall_gate':'PARTIAL','remaining_uncertainty':'No native Excel rendering, repair-dialog, comment-display or print-layout verification.',
        'openpyxl_note':'3.1.5 does not decode ST_Xstring escape sequences in inline cells; raw encoded read-back and independent single-pass logical decoding both checked.'})
    args.report.write_text(json.dumps(result,indent=2,ensure_ascii=True)+'\n')
    print('Programmatic preservation PASS; overall compatibility PARTIAL (native Excel unverified).')
    print('One target part;',len(result['entry_hashes'])-1,'non-target entries byte-identical;',len(cases),'literal/rejection cases.')
    return 0
if __name__=='__main__':raise SystemExit(main())
