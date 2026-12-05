"""Reporting preserves polygon units, physical RGB and conditional support."""
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest


@pytest.fixture
def modules(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    return importlib.import_module('build_drone_pft_report'), importlib.import_module('build_drone_qa_gallery')


def test_reducer_uses_polygon_medians_not_pixel_replication(tmp_path, modules):
    pft, _ = modules
    rows = []
    for gid, label, values in [('a', 'Evergreen', [1., 1., 9.]), ('b', 'Herbaceous', [4.])]:
        for value in values:
            rows.append(dict(GlobalID=gid, polygon_id=gid, flight_id='TEST_20230701', source_image='corrected.img',
                             cover_category=label, species=None, raw_b001_wl0444nm=value, raw_b002_wl0862nm=value + .1))
    table = pa.Table.from_pandas(pd.DataFrame(rows))
    table = table.replace_schema_metadata({b'spectralbridge.reflectance_units': b'physical_reflectance_v1'})
    source = tmp_path / 'library.parquet'
    pq.write_table(table, source)
    original = source.read_bytes()
    frame, columns = pft.prepare_observations(source, tmp_path / 'compact', 'raw')
    assert len(frame) == 2 and len(columns) == 2
    assert frame.set_index('GlobalID').loc['a', columns[0]] == 1
    assert frame.pixel_count.sum() == 4 and source.read_bytes() == original
    assert set(frame.year) == {2023}


def test_single_category_flights_do_not_supply_pooled_contrast(modules):
    pft, _ = modules
    frame = pd.DataFrame([dict(GlobalID=f'{label}{i}', cover_category=label, flight_id=label, year=2023,
                              raw_wl444nm=float(i), raw_wl862nm=float(i + 1))
                          for label in ['Evergreen', 'Herbaceous'] for i in range(4)])
    tests, effects = pft.pair_tests(frame, ['raw_wl444nm', 'raw_wl862nm'], permutations=19, minimum=2)
    assert set(tests.status) == {'insufficient_support'}
    assert tests.mixed_flights.sum() == 0 and effects.empty


def test_preview_is_wavelength_driven_and_does_not_mutate_values(modules):
    _, qa = modules
    assert qa.rgb_indices([862., 475., 668., 560.]) == [2, 3, 1]
    with pytest.raises(ValueError, match='finite'):
        qa.rgb_indices([np.nan, 560., 668.])
    with pytest.raises(ValueError, match='distinct'):
        qa.rgb_indices([444., 445.])
    values = np.array([[[0., -.2, .5], [np.nan, 1., 2.]], [[.3, .4, .5], [1., 1., 1.]]])
    original = values.copy()
    shown = qa.rgba(values, np.array([[0., 0., 0.], [1., 1., 1.]]))
    assert shown[0, 0, 3] == 1 and shown[0, 1, 3] == 0
    np.testing.assert_equal(values, original)


def test_identical_category_curves_have_no_conditional_evidence(modules):
    pft, _ = modules
    frame = pd.DataFrame([dict(GlobalID=f'{label}{i}', cover_category=label, flight_id='same', year=2023,
                              raw_wl444nm=float(i), raw_wl862nm=float(i + 1))
                          for label in ['Evergreen', 'Herbaceous'] for i in range(4)])
    tests, _ = pft.pair_tests(frame, ['raw_wl444nm', 'raw_wl862nm'], permutations=19, minimum=2)
    tested = tests[tests.status.eq('tested')]
    assert len(tested) == 1 and tested.iloc[0].n_a == tested.iloc[0].n_b == 4
    assert tested.iloc[0].p_npc_holm == 1
