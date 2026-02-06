"""
Regional-Residual Separation for Magnetic Data
Provides polynomial, bandpass, and equivalent source methods.
"""

import numpy as np
from typing import Dict, Tuple, Optional


def polynomial_separation(
    grid: np.ndarray,
    metadata: Dict,
    order: int = 2
) -> Tuple[np.ndarray, np.ndarray, Dict]:
    """
    Fit and remove a polynomial surface from the grid.

    Args:
        grid: 2D array of magnetic values
        metadata: Dataset metadata with bounds info
        order: Polynomial order (1-6)

    Returns:
        (residual_grid, regional_grid, info_dict)
    """
    order = max(1, min(order, 6))
    rows, cols = grid.shape

    bounds = metadata.get('bounds', {})
    x = np.linspace(bounds.get('minX', 0), bounds.get('maxX', cols), cols)
    y = np.linspace(bounds.get('minY', 0), bounds.get('maxY', rows), rows)
    X, Y = np.meshgrid(x, y)

    mask = np.isfinite(grid)
    xv = X[mask]
    yv = Y[mask]
    zv = grid[mask]

    # Normalize coordinates for numerical stability
    x_mean, x_std = xv.mean(), max(xv.std(), 1.0)
    y_mean, y_std = yv.mean(), max(yv.std(), 1.0)
    xn = (xv - x_mean) / x_std
    yn = (yv - y_mean) / y_std

    # Build Vandermonde matrix
    from numpy.polynomial.polynomial import polyvander2d
    deg = np.array([order, order])
    V = polyvander2d(xn, yn, deg)

    # Solve least squares
    coeffs, residuals_ls, rank, sv = np.linalg.lstsq(V, zv, rcond=None)

    # Evaluate on full grid
    Xn = (X - x_mean) / x_std
    Yn = (Y - y_mean) / y_std
    V_full = polyvander2d(Xn.ravel(), Yn.ravel(), deg)
    regional_flat = V_full @ coeffs
    regional_grid = regional_flat.reshape(rows, cols)

    residual_grid = grid - regional_grid
    # Preserve NaN
    residual_grid[~mask] = np.nan
    regional_grid[~mask] = np.nan

    info = {
        'method': 'polynomial',
        'order': order,
        'n_coefficients': len(coeffs),
        'regional_range': [float(np.nanmin(regional_grid)), float(np.nanmax(regional_grid))],
        'residual_range': [float(np.nanmin(residual_grid)), float(np.nanmax(residual_grid))],
        'residual_mean': float(np.nanmean(residual_grid)),
        'residual_std': float(np.nanstd(residual_grid)),
    }

    print(f"[SEPARATION] Polynomial order={order}: regional [{info['regional_range'][0]:.1f}, {info['regional_range'][1]:.1f}] nT")
    print(f"[SEPARATION] Residual range: [{info['residual_range'][0]:.1f}, {info['residual_range'][1]:.1f}] nT, mean={info['residual_mean']:.2f}")

    return residual_grid, regional_grid, info


def bandpass_separation(
    grid: np.ndarray,
    metadata: Dict,
    low_cutoff_km: float = 10.0,
    high_cutoff_km: float = 100.0,
    butterworth_order: int = 4
) -> Tuple[np.ndarray, np.ndarray, Dict]:
    """
    2D FFT bandpass filter to separate regional from residual.

    Args:
        grid: 2D array of magnetic values
        metadata: Dataset metadata with cellSize info
        low_cutoff_km: Wavelengths shorter than this are residual (km)
        high_cutoff_km: Wavelengths longer than this are regional (km)
        butterworth_order: Butterworth filter order

    Returns:
        (residual_grid, regional_grid, info_dict)
    """
    from scipy.fft import fft2, ifft2, fftfreq

    rows, cols = grid.shape
    cell_size = metadata.get('cellSize', {})
    dx = cell_size.get('dx', 1.0)
    dy = cell_size.get('dy', 1.0)

    # Replace NaN with mean for FFT
    mask = np.isfinite(grid)
    grid_filled = grid.copy()
    grid_filled[~mask] = np.nanmean(grid)

    # FFT
    F = fft2(grid_filled)

    # Frequency axes
    freq_x = fftfreq(cols, d=dx)
    freq_y = fftfreq(rows, d=dy)
    FX, FY = np.meshgrid(freq_x, freq_y)
    wavelength_map = np.zeros_like(FX)
    radial_freq = np.sqrt(FX**2 + FY**2)
    nonzero = radial_freq > 0
    wavelength_map[nonzero] = 1.0 / radial_freq[nonzero]

    # Convert cutoffs from km to same units as cell size (meters)
    low_cutoff = low_cutoff_km * 1000.0
    high_cutoff = high_cutoff_km * 1000.0

    # Butterworth high-pass (removes regional = long wavelengths)
    # Residual filter: passes wavelengths < low_cutoff
    n = butterworth_order
    residual_filter = np.ones_like(wavelength_map)
    residual_filter[nonzero] = 1.0 / (1.0 + (wavelength_map[nonzero] / low_cutoff) ** (2 * n))
    residual_filter[~nonzero] = 0.0  # DC component goes to regional

    # Apply filter
    F_residual = F * residual_filter
    F_regional = F * (1.0 - residual_filter)

    residual_grid = np.real(ifft2(F_residual))
    regional_grid = np.real(ifft2(F_regional))

    # Restore NaN
    residual_grid[~mask] = np.nan
    regional_grid[~mask] = np.nan

    info = {
        'method': 'bandpass',
        'low_cutoff_km': low_cutoff_km,
        'high_cutoff_km': high_cutoff_km,
        'butterworth_order': butterworth_order,
        'regional_range': [float(np.nanmin(regional_grid)), float(np.nanmax(regional_grid))],
        'residual_range': [float(np.nanmin(residual_grid)), float(np.nanmax(residual_grid))],
        'residual_mean': float(np.nanmean(residual_grid)),
        'residual_std': float(np.nanstd(residual_grid)),
    }

    print(f"[SEPARATION] Bandpass: low={low_cutoff_km}km, high={high_cutoff_km}km")
    print(f"[SEPARATION] Residual range: [{info['residual_range'][0]:.1f}, {info['residual_range'][1]:.1f}] nT")

    return residual_grid, regional_grid, info


def equivalent_source_separation(
    grid: np.ndarray,
    metadata: Dict,
    depth_regional: float = 5000.0,
    depth_residual: float = 500.0
) -> Tuple[np.ndarray, np.ndarray, Dict]:
    """
    Equivalent source layer separation.
    Deep layer captures regional, shallow layer captures residual.

    This is a simplified version using damped least-squares on a deep source layer.

    Args:
        grid: 2D array of magnetic values
        metadata: Dataset metadata
        depth_regional: Depth of regional source layer (m)
        depth_residual: Depth of residual source layer (m)

    Returns:
        (residual_grid, regional_grid, info_dict)
    """
    rows, cols = grid.shape
    bounds = metadata.get('bounds', {})
    cell_size = metadata.get('cellSize', {})
    dx = cell_size.get('dx', 1.0)
    dy = cell_size.get('dy', 1.0)

    mask = np.isfinite(grid)

    # For large grids, use subsampled approach
    max_pts = 5000
    total = rows * cols
    if total > max_pts:
        # Subsample and use polynomial as proxy for equivalent source
        print(f"[SEPARATION] Grid too large ({total} pts) for full equivalent source, using polynomial order=3 proxy")
        return polynomial_separation(grid, metadata, order=3)

    x = np.linspace(bounds.get('minX', 0), bounds.get('maxX', cols * dx), cols)
    y = np.linspace(bounds.get('minY', 0), bounds.get('maxY', rows * dy), rows)
    X, Y = np.meshgrid(x, y)

    obs_x = X.ravel()
    obs_y = Y.ravel()
    obs_z = np.zeros(total)
    data_flat = grid.ravel()

    # Replace NaN for computation
    nan_mask = ~np.isfinite(data_flat)
    data_flat[nan_mask] = 0.0

    # Build kernel for deep sources (smooth regional)
    src_x = obs_x.copy()
    src_y = obs_y.copy()
    src_z = np.full(total, -depth_regional)

    # Green's function: 1/r for potential field
    DX = obs_x[:, None] - src_x[None, :]
    DY = obs_y[:, None] - src_y[None, :]
    DZ = obs_z[:, None] - src_z[None, :]
    R = np.sqrt(DX**2 + DY**2 + DZ**2)
    R = np.maximum(R, 1.0)  # avoid zero
    G = 1.0 / R

    # Damped least squares for regional
    damping = 1e-2 * np.eye(total)
    coeffs = np.linalg.solve(G.T @ G + damping, G.T @ data_flat)
    regional_flat = G @ coeffs
    regional_grid = regional_flat.reshape(rows, cols)

    residual_grid = grid - regional_grid
    residual_grid[~mask] = np.nan
    regional_grid[~mask] = np.nan

    info = {
        'method': 'equivalent_source',
        'depth_regional': depth_regional,
        'depth_residual': depth_residual,
        'regional_range': [float(np.nanmin(regional_grid)), float(np.nanmax(regional_grid))],
        'residual_range': [float(np.nanmin(residual_grid)), float(np.nanmax(residual_grid))],
        'residual_mean': float(np.nanmean(residual_grid)),
        'residual_std': float(np.nanstd(residual_grid)),
    }

    print(f"[SEPARATION] Equivalent source: depth={depth_regional}m")
    print(f"[SEPARATION] Residual range: [{info['residual_range'][0]:.1f}, {info['residual_range'][1]:.1f}] nT")

    return residual_grid, regional_grid, info
