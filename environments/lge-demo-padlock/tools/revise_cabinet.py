"""Derive an immutable cabinet-clearance revision from a verified source bundle.

Moves the cabinet and its visible front backward in world X; preserves lock/hasp,
controller, per-episode placement, friction and success criteria.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
import xml.etree.ElementTree as ET


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--version', required=True)
    p.add_argument('--offset-mm', type=float, required=True)
    a = p.parse_args()
    assert 0 < a.offset_mm <= 6, 'Expected a calibrated candidate within 0..6 mm'
    offset = a.offset_mm / 1000
    source = a.source.resolve()
    lock = json.loads((source / 'files.sha256.json').read_text())
    assert all(sha(source / name) == digest for name, digest in lock.items()), 'Source hash mismatch'
    manifest = json.loads((source / 'manifest.json').read_text())
    assert manifest['id'] == 'lge-demo-padlock' and manifest['version'] == '0.1.0'
    assert not a.output.exists(), 'Never overwrite an existing version'
    a.output.mkdir(parents=True)
    for name in lock:
        dest = a.output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, dest)
    scene = a.output / 'environment/scene.xml'
    tree = ET.parse(scene)
    for node in (tree.find('.//body[@name="cabinet"]'), tree.find('.//geom[@name="cabinet_front_tex"]')):
        pos = list(map(float, node.get('pos', '0 0 0').split()))
        pos[0] += offset
        node.set('pos', ' '.join(map(str, pos)))
    tree.write(scene, encoding='unicode')
    manifest['version'] = a.version
    manifest['geometry_revision'] = {
        'name': f'cabinet-back-{a.offset_mm:g}mm', 'parent_version': '0.1.0',
        'parent_manifest_sha256': sha(source / 'manifest.json'),
        'parent_file_lock_sha256': sha(source / 'files.sha256.json'),
        'cabinet_translation_world_m': [offset, 0, 0],
        'front_texture_translation_world_m': [offset, 0, 0],
        'lock_and_hasp_placement_changed': False,
        'basis': 'Reduce excessive left-gripper cabinet contact; calibrated hypothesis, not a physical measurement.',
    }
    (a.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    updated = {name: sha(a.output / name) for name in lock}
    (a.output / 'files.sha256.json').write_text(json.dumps(updated, indent=2) + '\n')
    print(json.dumps({'bundle': str(a.output), 'changed_files': [n for n in lock if lock[n] != updated[n]]}))


if __name__ == '__main__':
    main()
