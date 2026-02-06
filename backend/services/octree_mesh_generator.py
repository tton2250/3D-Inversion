"""
OcTree Mesh Generator for Magnetic Inversion
Adaptive mesh with finest cells near observations and topography, coarser at depth.
Uses discretize.TreeMesh with mesh_builder_xyz and refine_tree_xyz utilities.
"""

import numpy as np
from typing import Dict, Tuple, Optional


class OcTreeMeshGenerator:
    """
    Generate OcTree (TreeMesh) meshes for magnetic inversion.
    Provides 10-100x fewer cells than an equivalent TensorMesh.
    """

    def __init__(self):
        self.mesh = None

    def generate_octree_mesh(
        self,
        survey_bounds: Dict,
        cell_size: Tuple[float, float, float],
        core_depth: float,
        max_refinement_level: int = 4,
        padding_distance: float = 0.0,
        refine_method: str = 'surface',
        survey_locations: Optional[np.ndarray] = None,
    ) -> Dict:
        """
        Generate an OcTree mesh for magnetic inversion.

        Args:
            survey_bounds: {'minX', 'maxX', 'minY', 'maxY'}
            cell_size: (dx, dy, dz) finest cell dimensions
            core_depth: Maximum depth of core mesh in meters
            max_refinement_level: Maximum octree refinement level (2-6)
            padding_distance: Distance of padding (0 = auto)
            refine_method: 'surface' | 'radial'
            survey_locations: Optional (n, 3) array of observation points

        Returns:
            Dictionary with mesh metadata
        """
        from discretize import TreeMesh
        from discretize.utils import mesh_builder_xyz, refine_tree_xyz, active_from_xyz

        dx, dy, dz = cell_size
        max_refinement_level = max(2, min(max_refinement_level, 6))

        print(f"Generating OcTree mesh...")
        print(f"  Survey bounds: ({survey_bounds['minX']:.0f}, {survey_bounds['minY']:.0f}) to ({survey_bounds['maxX']:.0f}, {survey_bounds['maxY']:.0f})")
        print(f"  Finest cell: {dx} x {dy} x {dz} m")
        print(f"  Core depth: {core_depth} m")
        print(f"  Max refinement level: {max_refinement_level}")

        # Build observation points for mesh generation
        x_extent = survey_bounds['maxX'] - survey_bounds['minX']
        y_extent = survey_bounds['maxY'] - survey_bounds['minY']

        if survey_locations is None:
            # Create a grid of observation locations at surface
            nx_obs = max(10, int(x_extent / dx))
            ny_obs = max(10, int(y_extent / dy))
            # Limit to reasonable number
            nx_obs = min(nx_obs, 200)
            ny_obs = min(ny_obs, 200)

            x = np.linspace(survey_bounds['minX'], survey_bounds['maxX'], nx_obs)
            y = np.linspace(survey_bounds['minY'], survey_bounds['maxY'], ny_obs)
            X, Y = np.meshgrid(x, y)
            survey_locations = np.column_stack([X.ravel(), Y.ravel(), np.zeros(X.size)])

        # Auto padding
        if padding_distance <= 0:
            padding_distance = max(x_extent, y_extent) * 0.5

        # Define mesh domain
        h = [dx, dy, dz]

        # Build base mesh using mesh_builder_xyz
        try:
            self.mesh = mesh_builder_xyz(
                survey_locations,
                h,
                padding_distance=padding_distance,
                depth_core=core_depth,
                mesh_type='TREE',
            )
        except Exception as e:
            print(f"  [WARN] mesh_builder_xyz failed ({e}), building TreeMesh manually")
            self.mesh = self._build_manual_treemesh(
                survey_bounds, cell_size, core_depth, padding_distance
            )

        # Refine near observations
        try:
            self.mesh = refine_tree_xyz(
                self.mesh,
                survey_locations,
                octree_levels=[max_refinement_level, max_refinement_level - 1, max_refinement_level - 2],
                method=refine_method,
                finalize=False,
            )
        except Exception as e:
            print(f"  [WARN] refine_tree_xyz failed ({e}), using base mesh")

        # Finalize mesh
        try:
            self.mesh.finalize()
        except Exception:
            pass  # May already be finalized

        print(f"[OK] OcTree mesh created")
        print(f"  Total cells: {self.mesh.nC:,}")
        print(f"  Max level: {max_refinement_level}")

        # Compare to equivalent tensor mesh
        tensor_cells = int(x_extent / dx) * int(y_extent / dy) * int(core_depth / dz)
        if tensor_cells > 0:
            ratio = tensor_cells / max(self.mesh.nC, 1)
            print(f"  Equivalent tensor would be: ~{tensor_cells:,} cells ({ratio:.1f}x more)")

        return self._mesh_to_dict(max_refinement_level)

    def _build_manual_treemesh(self, survey_bounds, cell_size, core_depth, padding_distance):
        """Fallback: build TreeMesh manually without mesh_builder_xyz."""
        from discretize import TreeMesh

        dx, dy, dz = cell_size
        x_extent = survey_bounds['maxX'] - survey_bounds['minX'] + 2 * padding_distance
        y_extent = survey_bounds['maxY'] - survey_bounds['minY'] + 2 * padding_distance
        z_extent = core_depth + padding_distance

        # Number of base cells (must be power of 2)
        def next_pow2(n):
            return int(2 ** np.ceil(np.log2(max(n, 2))))

        nx = next_pow2(int(x_extent / dx))
        ny = next_pow2(int(y_extent / dy))
        nz = next_pow2(int(z_extent / dz))

        h = [np.ones(nx) * dx, np.ones(ny) * dy, np.ones(nz) * dz]
        mesh = TreeMesh(h, x0='CCN')

        # Set origin
        cx = (survey_bounds['minX'] + survey_bounds['maxX']) / 2.0
        cy = (survey_bounds['minY'] + survey_bounds['maxY']) / 2.0
        mesh.x0 = np.array([
            cx - nx * dx / 2.0,
            cy - ny * dy / 2.0,
            -nz * dz,
        ])

        return mesh

    def _mesh_to_dict(self, max_level: int) -> Dict:
        """Convert mesh to serializable dictionary."""
        if self.mesh is None:
            raise ValueError("No mesh has been generated")

        cc = self.mesh.cell_centers
        vols = self.mesh.cell_volumes

        # Get cell size range
        min_vol = vols.min()
        max_vol = vols.max()
        min_edge = min_vol ** (1.0 / 3)
        max_edge = max_vol ** (1.0 / 3)

        return {
            'meshType': 'octree',
            'nCells': int(self.mesh.nC),
            'nNodes': int(self.mesh.nN) if hasattr(self.mesh, 'nN') else 0,
            'maxLevel': max_level,
            'cellSizeRange': {
                'min': float(min_edge),
                'max': float(max_edge),
            },
            'bounds': {
                'minX': float(cc[:, 0].min()),
                'maxX': float(cc[:, 0].max()),
                'minY': float(cc[:, 1].min()),
                'maxY': float(cc[:, 1].max()),
                'minZ': float(cc[:, 2].min()),
                'maxZ': float(cc[:, 2].max()),
            },
            'memory': self._estimate_memory(self.mesh.nC),
        }

    def _estimate_memory(self, n_cells: int) -> str:
        bytes_per_cell = 8 * 5
        total_bytes = n_cells * bytes_per_cell
        if total_bytes < 1e6:
            return f"{total_bytes / 1e3:.1f} KB"
        elif total_bytes < 1e9:
            return f"{total_bytes / 1e6:.1f} MB"
        else:
            return f"{total_bytes / 1e9:.2f} GB"

    def get_mesh(self):
        return self.mesh
