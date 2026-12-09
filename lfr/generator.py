# -*- coding: utf-8 -*-
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

_BINARY_NAME = "benchmark.exe" if sys.platform.startswith("win") else "benchmark"
_MAX_SEED = 2_000_000_000  # the C++ random number generator accepts seeds up to 2147483398


def _binary_path():
    path = Path(__file__).resolve().parent / _BINARY_NAME
    if not path.exists():
        raise FileNotFoundError(
            f"The LFR executable was not found at {path}. "
            "Reinstall the package, or run `make` in the repository root."
        )
    return path


class NetworkGenerator:
    """A Python wrapper for the LFR benchmark network generator."""

    def generate_lfr_net(self, N, k, maxk, minc, maxc, tau, tau2, mu, seed=None):
        if seed is None:
            seed = random.randint(1, _MAX_SEED)
        seed = int(seed)
        if not 1 <= seed <= _MAX_SEED:
            raise ValueError(f"seed must be between 1 and {_MAX_SEED}")

        cmd = [
            str(_binary_path()),
            "-N", str(N),
            "-k", str(k),
            "-maxk", str(maxk),
            "-t1", str(tau),
            "-t2", str(tau2),
            "-mu", str(mu),
            "-minc", str(minc),
            "-maxc", str(maxc),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            # The executable reads its seed from time_seed.dat in the working directory.
            (tmp / "time_seed.dat").write_text(str(seed), encoding="utf-8")

            result = subprocess.run(
                cmd,
                cwd=tmp,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )

            network_file = tmp / "network.dat"
            community_file = tmp / "community.dat"
            if (
                result.returncode != 0
                or not network_file.exists()
                or not community_file.exists()
            ):
                # The executable reports invalid parameters on stdout/stderr
                # and may still exit with status 0.
                message = (result.stdout + result.stderr).strip()
                message = message.split("\n\n")[-1] if message else "(no output)"
                raise RuntimeError(
                    f"LFR generation failed (exit status {result.returncode}) "
                    f"for parameters {dict(N=N, k=k, maxk=maxk, minc=minc, maxc=maxc, tau=tau, tau2=tau2, mu=mu)}:\n"
                    f"{message}"
                )

            edges = pd.read_csv(
                network_file, sep="\t", header=None, names=["source", "target"]
            )
            communities = pd.read_csv(
                community_file,
                sep=r"\s+",
                header=None,
                names=["node_id", "community_id"],
            )

        # node ids start from 1 in the output files
        edges = edges - 1
        communities["node_id"] -= 1
        return edges, communities, seed

    def generate(
        self,
        N,  # number of nodes
        k,  # average degree
        maxk,  # maximum degree
        minc,  # minimum community size
        maxc,  # maximum community size
        tau,  # degree exponent
        tau2,  # community size exponent
        mu,  # mixing rate
        seed=None,  # random seed (random if None)
    ):
        """Generate a network with the Lancichinetti-Fortunato-Radicchi (LFR) model.

        Parameters
        ----------
        N : int
            Number of nodes.
        k : float
            Average degree.
        maxk : int
            Maximum degree.
        minc : int
            Minimum community size.
        maxc : int
            Maximum community size.
        tau : float
            Degree exponent.
        tau2 : float
            Community size exponent.
        mu : float
            Mixing rate (fraction of the links of a node that go outside its community).
        seed : int, optional
            Random seed between 1 and 2,000,000,000. Chosen at random if omitted.

        Returns
        -------
        dict
            ``net``: scipy.sparse.csr_matrix, symmetric adjacency matrix.
            ``community_table``: pandas.DataFrame with columns ``node_id`` and ``community_id``.
            ``seed``: the seed used.

        Raises
        ------
        RuntimeError
            If the parameters are infeasible and no network could be generated.
        """
        edge_table, community_table, seed = self.generate_lfr_net(
            N=N, k=k, maxk=maxk, minc=minc, maxc=maxc, tau=tau, tau2=tau2, mu=mu, seed=seed
        )

        n = community_table.shape[0]
        A = sparse.csr_matrix(
            (
                np.ones(edge_table.shape[0]),
                (edge_table["source"].values, edge_table["target"].values),
            ),
            shape=(n, n),
        )

        return {"net": A, "community_table": community_table, "seed": seed}
