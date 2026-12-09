import numpy as np
import pytest

import lfr

PARAMS = dict(N=1000, k=50, maxk=100, minc=20, maxc=100, tau=3.0, tau2=2.0, mu=0.5)


def test_generate():
    data = lfr.NetworkGenerator().generate(**PARAMS)
    A = data["net"]
    table = data["community_table"]

    assert A.shape == (1000, 1000)
    assert (A != A.T).nnz == 0  # undirected
    assert A.diagonal().sum() == 0  # no self loops
    assert A.max() == 1  # no multi-edges
    assert list(table.columns) == ["node_id", "community_id"]
    assert sorted(table["node_id"]) == list(range(1000))
    assert 40 < A.sum() / 1000 < 60  # average degree is close to k


def test_mixing_rate():
    data = lfr.NetworkGenerator().generate(**PARAMS)
    A = data["net"].tocoo()
    c = data["community_table"].sort_values("node_id")["community_id"].values
    mu = np.mean(c[A.row] != c[A.col])
    assert abs(mu - PARAMS["mu"]) < 0.05


def test_seed_is_reproducible():
    ng = lfr.NetworkGenerator()
    a = ng.generate(**PARAMS, seed=123)
    b = ng.generate(**PARAMS, seed=123)
    c = ng.generate(**PARAMS, seed=124)
    assert a["seed"] == 123
    assert (a["net"] != b["net"]).nnz == 0
    assert (a["net"] != c["net"]).nnz > 0


def test_invalid_parameters_raise():
    with pytest.raises(RuntimeError, match="average degree"):
        lfr.NetworkGenerator().generate(**{**PARAMS, "N": 100, "maxk": 10})


def test_path_with_spaces(tmp_path, monkeypatch):
    monkeypatch.setenv("TMPDIR", str(tmp_path / "dir with space"))
    (tmp_path / "dir with space").mkdir()
    import tempfile

    tempfile.tempdir = None
    lfr.NetworkGenerator().generate(**PARAMS)
