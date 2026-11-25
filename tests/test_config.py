from src.config import load_settings
from src.setup_checks import check_setup


def test_env_precedence_and_root_relative_paths(tmp_path):
    (tmp_path / '.env').write_text('LOINC_VERSION=2.83\nLOINC_SOURCE_DIR=relative-source\nOPENAI_API_KEY=synthetic-secret\n')
    settings = load_settings(tmp_path, environ={'LOINC_VERSION': '9.99'})
    assert settings.loinc_version == '9.99'
    assert settings.source_dir == tmp_path / 'relative-source'
    assert 'synthetic-secret' not in repr(settings)
    assert settings.license_path.parent == settings.source_dir


def test_missing_version_and_files_are_reported(tmp_path):
    settings = load_settings(tmp_path, environ={})
    assert settings.loinc_version is None
    checks = check_setup(settings)
    assert not next(c for c in checks if c.name == 'LOINC release configuration').ok
    files = [c for c in checks if c.name in settings.required_files()]
    assert len(files) == 5
    assert all(not c.ok and 'configure paths' in c.detail for c in files)


def test_dotenv_interpolation_does_not_import_secrets(tmp_path):
    (tmp_path / '.env').write_text('LOINC_SOURCE_DIR=${OPENAI_API_KEY}\n')
    settings = load_settings(tmp_path, environ={'OPENAI_API_KEY': 'synthetic-secret'})
    assert 'synthetic-secret' not in str(settings.source_dir)
