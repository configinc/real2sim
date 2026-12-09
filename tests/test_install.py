"""Archive installation must preserve immutable release identity."""
import hashlib
import json
import sys
import tarfile

import pytest

from config_sim_bench.cli import main
from test_contracts import seal


def install(monkeypatch, archive):
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    monkeypatch.setattr(sys, 'argv', ['simbench', 'install', str(archive), '--sha256', digest])
    main()


def pack(bundle, dest):
    with tarfile.open(dest, 'w:gz') as archive:
        for path in bundle.iterdir():
            archive.add(path, arcname=path.name)


from test_contracts import bundle  # shared sealed fixture


def test_install_rejects_changed_assets_under_same_version(bundle, tmp_path, monkeypatch):
    archive = tmp_path / 'original.tar.gz'
    pack(bundle, archive)
    install(monkeypatch, archive)
    (bundle / 'extra.txt').write_text('new runtime asset under the same version')
    seal(bundle)
    changed = tmp_path / 'changed.tar.gz'
    pack(bundle, changed)
    with pytest.raises(ValueError, match='Version content conflict'):
        install(monkeypatch, changed)


def test_install_rejects_path_traversal(tmp_path, monkeypatch):
    archive = tmp_path / 'unsafe.tar.gz'
    with tarfile.open(archive, 'w:gz') as stream:
        stream.addfile(tarfile.TarInfo('../escape'))
    with pytest.raises(ValueError, match='Unsafe archive member'):
        install(monkeypatch, archive)
    assert not (tmp_path / 'escape').exists()
