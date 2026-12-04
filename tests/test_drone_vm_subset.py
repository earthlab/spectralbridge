"""Explicit successful-subset selection and immutable delivery-copy contracts."""
import importlib
import json
from pathlib import Path

import pytest


@pytest.fixture
def subset(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    return importlib.import_module('drone_vm_subset')


def source_report(tmp_path, subset):
    configuration = {'contracts': {'good': {}, 'bad': {}}}
    (tmp_path / 'run_configuration.json').write_text(json.dumps(configuration))
    return dict(scope='campaign', status='incomplete', run_root=str(tmp_path),
                signature=subset._identity(configuration),
                flights={'good': {'status': 'complete'},
                         'bad': {'status': 'blocked_or_failed', 'error': 'unsupported model'}})


def test_subset_requires_exact_explicit_failed_population(tmp_path, subset):
    report = source_report(tmp_path, subset)
    _, selected, excluded = subset.select_completed_cohort(report, ['bad'], 'User chose successful flights')
    assert set(selected) == {'good'}
    assert excluded['bad']['error'] == 'unsupported model'
    assert report['status'] == 'incomplete' and set(report['flights']) == {'good', 'bad'}
    for keys in [[], ['bad', 'bad'], ['good'], ['missing'], ['bad', 'good']]:
        with pytest.raises(ValueError):
            subset.select_completed_cohort(report, keys, 'User selection')
    with pytest.raises(ValueError, match='reason'):
        subset.select_completed_cohort(report, ['bad'], '')
    report['flights']['good']['status'] = 'running'
    with pytest.raises(ValueError, match='must be complete'):
        subset.select_completed_cohort(report, ['bad'], 'User selection')


def test_subset_rejects_changed_source_population(tmp_path, subset):
    report = source_report(tmp_path, subset)
    (tmp_path / 'run_configuration.json').write_text('{"contracts": {}}')
    with pytest.raises(ValueError, match='integrity'):
        subset.select_completed_cohort(report, ['bad'], 'User selection')


def test_subset_delivery_copy_reuses_valid_and_repairs_corruption(tmp_path, subset):
    source, destination = tmp_path / 'source', tmp_path / 'delivery'
    source.mkdir()
    path = source / 'product.img'
    path.write_bytes(b'original scientific bytes')
    subset._copy_delivery_tree(source, destination)
    target = destination / path.name
    assert target.read_bytes() == path.read_bytes()
    assert target.stat().st_ino != path.stat().st_ino
    stamp = target.stat().st_mtime_ns
    subset._copy_delivery_tree(source, destination)
    assert target.stat().st_mtime_ns == stamp
    target.write_bytes(b'corrupt')
    subset._copy_delivery_tree(source, destination)
    assert target.read_bytes() == path.read_bytes() == b'original scientific bytes'
    (source / 'link.img').symlink_to(path)
    with pytest.raises(ValueError, match='symlink'):
        subset._copy_delivery_tree(source, destination)
