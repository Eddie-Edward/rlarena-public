"""Global seeding helpers for reproducible runs."""

from __future__ import annotations

import random

import numpy as np


def set_global_seed(seed: int) -> None:
    """Seed Python, NumPy, and (if available) PyTorch RNGs.

    PyTorch is imported lazily so modules that only need NumPy reproducibility do not
    pull in torch.
    """
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch

        torch.manual_seed(seed)
    except ImportError:  # pragma: no cover - torch always present in the worker image
        pass
