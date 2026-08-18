from tesla_dislocation.multi_asset_scanner import calculate_10d_gap_z, scan_all_leveraged_pairs
import pandas as pd
import numpy as np


def test_calculate_10d_gap_z():
    idx = pd.bdate_range("2026-01-01", periods=35)
    under = pd.Series(100.0 * (1.01 ** np.arange(35)), index=idx)
    # Derivative tracking exactly 2x
    deriv = pd.Series(10.0 * (1.02 ** np.arange(35)), index=idx)
    z = calculate_10d_gap_z(under, deriv)
    assert z is not None
    # If perfectly matching 2x with constant drift, gap is zero/near zero
    assert np.isfinite(z)
