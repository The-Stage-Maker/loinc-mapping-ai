from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_foundation_screen_displays_release_and_disclaimer(monkeypatch):
    monkeypatch.setenv('LOINC_VERSION', '2.83')
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run(timeout=15)
    assert not app.exception
    assert app.title[0].value == 'LOINC Mapping & Submission Copilot'
    assert any('qualified human review' in warning.value for warning in app.warning)
    assert any('Configured LOINC release: 2.83' in item.value for item in app.markdown)
    assert len(app.table) == 1


def test_missing_files_do_not_crash_app(monkeypatch, tmp_path):
    monkeypatch.setenv('LOINC_SOURCE_DIR', str(tmp_path / 'absent'))
    monkeypatch.setenv('LOINC_LICENSE_PATH', str(tmp_path / 'absent-license'))
    monkeypatch.setenv('LOINC_TEMPLATE_PATH', str(tmp_path / 'absent-template'))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run(timeout=15)
    assert not app.exception
    assert any('ACTION NEEDED' in item.value for item in app.warning)
