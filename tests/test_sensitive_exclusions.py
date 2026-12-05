"""Reproducible exclusion inventory; checks paths without creating sensitive files."""
import subprocess
from pathlib import Path

SENSITIVE_PATHS=(
    '.env','.env.local','.env.production','.streamlit/secrets.toml','.venv/pyvenv.cfg',
    'runtime/openai_usage.sqlite3','runtime/openai_usage.sqlite3-wal','runtime/openai_usage.sqlite3-shm',
    'runtime/openai_usage.diagnostics/example.json','runtime/diagnostics/test.json',
    'data/loinc/loinc.sqlite3','data/loinc/loinc.sqlite3-wal','data/loinc/loinc.sqlite3-shm','data/loinc/loinc.sqlite3-journal',
    'test.db','test.db-wal','test.sqlite','test.sqlite-shm','test.sqlite3','test.sqlite3-journal',
    'Loinc.csv','MapTo.csv','SourceOrganization.csv','LoincLicense_5.8.txt','LoincLabSubmissionTemplate.xlsx',
    'Loinc_2.83.zip','output/draft.xlsx','output/review.json','data_internal/local.csv','runtime/review/private.json')


def test_sensitive_generated_paths_ignored_and_examples_trackable():
    root=Path(__file__).resolve().parents[1]
    result=subprocess.run(['git','check-ignore','--no-index','--stdin'],cwd=root,input='\n'.join(SENSITIVE_PATHS)+'\n',text=True,capture_output=True,check=True)
    assert set(result.stdout.splitlines())==set(SENSITIVE_PATHS)
    for path in ['.env.example','data/loinc/README.md','output/.gitkeep']:
        assert subprocess.run(['git','check-ignore','--no-index','-q',path],cwd=root).returncode==1
    assert not subprocess.check_output(['git','ls-files','.env','runtime/','data/loinc/loinc.sqlite3'],cwd=root).strip()
