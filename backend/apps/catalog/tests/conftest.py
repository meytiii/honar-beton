import pytest


@pytest.fixture(autouse=True)
def isolated_import_dir(settings, tmp_path):
    settings.CATALOG_IMPORT_DIR = str(tmp_path / "catalog-imports")
