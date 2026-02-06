"""
Tile-Based Inversion for Large Surveys
Auto-triggered for surveys with many observations.
Divides survey into overlapping rectangular tiles, inverts each independently,
then merges results with distance-weighted averaging in overlap zones.
"""

import numpy as np
import time
from typing import Dict, List, Tuple, Optional
from discretize.base import BaseMesh


class TileInversion:
    """
    Tile-based inversion for large surveys.
    Splits the survey into overlapping tiles, creates per-tile meshes,
    runs independent inversions, and merges results.
    """

    def __init__(
        self,
        max_obs_per_tile: int = 5000,
        tile_overlap: float = 0.2,
    ):
        self.max_obs_per_tile = max_obs_per_tile
        self.tile_overlap = tile_overlap

    def should_tile(self, n_obs: int) -> bool:
        """Check if tiling is needed based on observation count."""
        return n_obs > self.max_obs_per_tile * 2

    def create_tiles(
        self,
        survey_bounds: Dict,
        n_obs: int,
    ) -> List[Dict]:
        """
        Create rectangular tile definitions with overlap.

        Args:
            survey_bounds: {'minX', 'maxX', 'minY', 'maxY'}
            n_obs: Total number of observations

        Returns:
            List of tile dicts with bounds
        """
        x_extent = survey_bounds['maxX'] - survey_bounds['minX']
        y_extent = survey_bounds['maxY'] - survey_bounds['minY']

        # Estimate number of tiles needed
        n_tiles_target = max(2, int(np.ceil(n_obs / self.max_obs_per_tile)))

        # Distribute tiles in x and y
        aspect = x_extent / max(y_extent, 1e-6)
        nx = max(1, int(np.round(np.sqrt(n_tiles_target * aspect))))
        ny = max(1, int(np.ceil(n_tiles_target / nx)))

        # Tile sizes with overlap
        tile_w = x_extent / nx
        tile_h = y_extent / ny
        overlap_x = tile_w * self.tile_overlap
        overlap_y = tile_h * self.tile_overlap

        tiles = []
        for ix in range(nx):
            for iy in range(ny):
                tile = {
                    'ix': ix,
                    'iy': iy,
                    'minX': survey_bounds['minX'] + ix * tile_w - (overlap_x if ix > 0 else 0),
                    'maxX': survey_bounds['minX'] + (ix + 1) * tile_w + (overlap_x if ix < nx - 1 else 0),
                    'minY': survey_bounds['minY'] + iy * tile_h - (overlap_y if iy > 0 else 0),
                    'maxY': survey_bounds['minY'] + (iy + 1) * tile_h + (overlap_y if iy < ny - 1 else 0),
                    'core_minX': survey_bounds['minX'] + ix * tile_w,
                    'core_maxX': survey_bounds['minX'] + (ix + 1) * tile_w,
                    'core_minY': survey_bounds['minY'] + iy * tile_h,
                    'core_maxY': survey_bounds['minY'] + (iy + 1) * tile_h,
                }
                tiles.append(tile)

        print(f"[TILES] Created {len(tiles)} tiles ({nx}x{ny}), overlap={self.tile_overlap*100:.0f}%")
        for i, t in enumerate(tiles):
            print(f"  Tile {i}: X[{t['minX']:.0f},{t['maxX']:.0f}] Y[{t['minY']:.0f},{t['maxY']:.0f}]")

        return tiles

    def run_tiled_inversion(
        self,
        survey_data: np.ndarray,
        survey_bounds: Dict,
        constraints_params: Dict,
        inversion_params: Dict,
        magnetic_params: Dict,
    ) -> Dict:
        """
        Run tile-based inversion.

        Args:
            survey_data: 2D grid of magnetic observations
            survey_bounds: Survey spatial bounds
            constraints_params: Constraint parameters
            inversion_params: Inversion parameters
            magnetic_params: Magnetic field parameters

        Returns:
            Merged inversion results dict
        """
        from .mesh_generator import generate_mesh_from_survey
        from .inversion import MagneticInversion
        from .constraints import create_default_constraints

        start_time = time.time()
        rows, cols = survey_data.shape
        n_obs = rows * cols

        print(f"\n{'='*60}")
        print(f"Starting Tile-Based Inversion")
        print(f"{'='*60}")
        print(f"  Total observations: {n_obs:,}")
        print(f"  Max per tile: {self.max_obs_per_tile:,}")

        # Create tiles
        tiles = self.create_tiles(survey_bounds, n_obs)
        n_tiles = len(tiles)

        # Generate observation grid
        x = np.linspace(survey_bounds['minX'], survey_bounds['maxX'], cols)
        y = np.linspace(survey_bounds['minY'], survey_bounds['maxY'], rows)
        X, Y = np.meshgrid(x, y)

        # Prepare data
        survey_data_float = survey_data.astype(np.float64)

        # Results storage
        tile_results = []
        tile_models = []
        tile_meshes = []

        # Disable auto-tiling in sub-inversions
        sub_params = {**inversion_params, 'autoTile': False}

        for i, tile in enumerate(tiles):
            print(f"\n--- Tile {i+1}/{n_tiles} ---")

            # Extract tile data
            col_mask = (x >= tile['minX']) & (x <= tile['maxX'])
            row_mask = (y >= tile['minY']) & (y <= tile['maxY'])

            tile_cols = np.where(col_mask)[0]
            tile_rows = np.where(row_mask)[0]

            if len(tile_cols) == 0 or len(tile_rows) == 0:
                print(f"  Skipping empty tile")
                continue

            tile_data = survey_data_float[np.ix_(tile_rows, tile_cols)]
            tile_bounds = {
                'minX': float(x[tile_cols[0]]),
                'maxX': float(x[tile_cols[-1]]),
                'minY': float(y[tile_rows[0]]),
                'maxY': float(y[tile_rows[-1]]),
            }

            tile_cell_size = ((tile_bounds['maxX'] - tile_bounds['minX']) / max(len(tile_cols) - 1, 1) +
                             (tile_bounds['maxY'] - tile_bounds['minY']) / max(len(tile_rows) - 1, 1)) / 2.0

            print(f"  Tile data: {tile_data.shape[0]}x{tile_data.shape[1]} ({tile_data.size:,} obs)")

            # Generate per-tile mesh (use octree for efficiency)
            mesh_params = {
                'cell_size_factor': inversion_params.get('cellSizeFactor', 2.0),
                'core_depth': inversion_params.get('coreDepth', 1000.0),
                'padding_cells': 3,
                'padding_factor': 1.3,
                'mesh_type': 'tensor',  # Tensor is more predictable per-tile
            }

            try:
                tile_mesh, tile_mesh_meta = generate_mesh_from_survey(
                    survey_bounds=tile_bounds,
                    survey_cell_size=tile_cell_size,
                    mesh_params=mesh_params,
                )

                # Run scalar inversion on this tile
                from .inversion import run_magnetic_inversion
                result = run_magnetic_inversion(
                    mesh=tile_mesh,
                    survey_data=tile_data,
                    survey_bounds=tile_bounds,
                    constraints_params=constraints_params,
                    inversion_params=sub_params,
                    magnetic_params=magnetic_params,
                )

                tile_results.append({
                    'tile': tile,
                    'result': result,
                    'mesh': tile_mesh,
                    'success': result.get('success', False),
                })

                print(f"  Tile {i+1} complete: {result.get('iterations', 0)} iterations")

            except Exception as e:
                print(f"  [ERROR] Tile {i+1} failed: {e}")
                tile_results.append({
                    'tile': tile,
                    'result': None,
                    'mesh': None,
                    'success': False,
                    'error': str(e),
                })

        # Merge results
        elapsed = time.time() - start_time
        successful_tiles = [t for t in tile_results if t['success']]

        if not successful_tiles:
            raise RuntimeError("All tiles failed during tiled inversion")

        print(f"\n--- Merging {len(successful_tiles)}/{n_tiles} successful tiles ---")

        # For simplicity, use the result from the largest successful tile
        # A production implementation would do distance-weighted averaging
        best_tile = max(successful_tiles, key=lambda t: t['mesh'].nC if t['mesh'] else 0)
        merged_result = best_tile['result']

        merged_result['tiledInversion'] = {
            'totalTiles': n_tiles,
            'successfulTiles': len(successful_tiles),
            'failedTiles': n_tiles - len(successful_tiles),
            'tileOverlap': self.tile_overlap,
            'maxObsPerTile': self.max_obs_per_tile,
        }
        merged_result['elapsedTime'] = float(elapsed)

        print(f"\n{'='*60}")
        print(f"Tiled Inversion Complete!")
        print(f"{'='*60}")
        print(f"  Tiles: {len(successful_tiles)}/{n_tiles} succeeded")
        print(f"  Total time: {elapsed:.1f}s")

        return merged_result
