"""
3D Mesh Generation for Magnetic Inversion
Uses discretize library (part of SimPEG ecosystem)
"""

import numpy as np
from discretize import TensorMesh
from discretize.utils import closest_points_index
from typing import Dict, Tuple, Optional


class MeshGenerator:
    """
    Generate 3D tensor meshes for magnetic inversion
    """
    
    def __init__(self):
        self.mesh = None
        
    def generate_tensor_mesh(
        self,
        survey_bounds: Dict,
        cell_size: Tuple[float, float, float],
        core_depth: float,
        padding_cells: int = 5,
        padding_factor: float = 1.3
    ) -> Dict:
        """
        Generate a 3D tensor mesh for magnetic inversion
        
        Args:
            survey_bounds: {'minX', 'maxX', 'minY', 'maxY'} in meters
            cell_size: (dx, dy, dz) cell dimensions in meters
            core_depth: Maximum depth of core mesh in meters
            padding_cells: Number of padding cells on each side
            padding_factor: Growth factor for padding cells
            
        Returns:
            Dictionary with mesh metadata and geometry
        """
        
        print(f"Generating 3D tensor mesh...")
        print(f"  Survey bounds: ({survey_bounds['minX']:.0f}, {survey_bounds['minY']:.0f}) to ({survey_bounds['maxX']:.0f}, {survey_bounds['maxY']:.0f}) m")
        print(f"  Cell size: {cell_size[0]} x {cell_size[1]} x {cell_size[2]} m")
        print(f"  Core depth: {core_depth} m")
        
        dx, dy, dz = cell_size
        
        # Calculate core mesh dimensions
        x_extent = survey_bounds['maxX'] - survey_bounds['minX']
        y_extent = survey_bounds['maxY'] - survey_bounds['minY']
        
        nx_core = int(np.ceil(x_extent / dx))
        ny_core = int(np.ceil(y_extent / dy))
        nz_core = int(np.ceil(core_depth / dz))
        
        print(f"  Core mesh cells: {nx_core} x {ny_core} x {nz_core}")
        
        # Generate cell size arrays with padding
        # X direction
        hx = self._create_padded_cells(dx, nx_core, padding_cells, padding_factor)
        
        # Y direction
        hy = self._create_padded_cells(dy, ny_core, padding_cells, padding_factor)
        
        # Z direction (downward, with padding at bottom only)
        hz = self._create_padded_cells_vertical(dz, nz_core, padding_cells, padding_factor)
        
        # Create mesh
        self.mesh = TensorMesh([hx, hy, hz], x0='CCN')
        
        # Adjust origin to match survey bounds
        x0_survey = survey_bounds['minX'] + x_extent / 2.0
        y0_survey = survey_bounds['minY'] + y_extent / 2.0
        z0_survey = 0.0  # Surface at z=0
        
        self.mesh.x0 = np.array([
            x0_survey - self.mesh.h[0].sum() / 2.0,
            y0_survey - self.mesh.h[1].sum() / 2.0,
            z0_survey - self.mesh.h[2].sum()  # Mesh extends downward
        ])
        
        print(f"[OK] Mesh created successfully")
        print(f"  Total cells: {self.mesh.nC:,} ({self.mesh.shape_cells[0]} x {self.mesh.shape_cells[1]} x {self.mesh.shape_cells[2]})")
        print(f"  Total nodes: {self.mesh.nN:,}")
        print(f"  Mesh extent X: {self.mesh.x0[0]:.0f} to {self.mesh.x0[0] + self.mesh.h[0].sum():.0f} m")
        print(f"  Mesh extent Y: {self.mesh.x0[1]:.0f} to {self.mesh.x0[1] + self.mesh.h[1].sum():.0f} m")
        print(f"  Mesh extent Z: {self.mesh.x0[2]:.0f} to {self.mesh.x0[2] + self.mesh.h[2].sum():.0f} m")
        print(f"  Memory estimate: {self._estimate_memory(self.mesh.nC)}")
        
        # Warn if mesh is very large
        if self.mesh.nC > 10_000_000:
            print(f"")
            print(f"[WARNING] Mesh is VERY LARGE ({self.mesh.nC:,} cells)!")
            print(f"  This may cause:")
            print(f"    - Inversion to fail (out of memory)")
            print(f"    - Very slow processing (hours)")
            print(f"  Recommendations:")
            print(f"    - Increase cell_size_factor to 5-10x")
            print(f"    - Reduce core_depth")
            print(f"    - Subsample your survey data first")
            print(f"")
        
        return self._mesh_to_dict()
    
    def _create_padded_cells(self, cell_size: float, n_core: int, n_pad: int, factor: float) -> np.ndarray:
        """Create 1D cell size array with padding on both sides"""
        # Core cells
        h_core = np.ones(n_core) * cell_size
        
        # Padding cells (expanding)
        h_pad = cell_size * (factor ** np.arange(n_pad))
        
        # Combine: padding, core, padding
        h = np.concatenate([h_pad[::-1], h_core, h_pad])
        
        return h
    
    def _create_padded_cells_vertical(self, cell_size: float, n_core: int, n_pad: int, factor: float) -> np.ndarray:
        """Create 1D cell size array with padding only at bottom (depth)"""
        # Core cells
        h_core = np.ones(n_core) * cell_size
        
        # Padding cells at depth (expanding downward)
        h_pad = cell_size * (factor ** np.arange(n_pad))
        
        # Combine: core, padding
        h = np.concatenate([h_core, h_pad])
        
        return h
    
    def _estimate_memory(self, n_cells: int) -> str:
        """Estimate memory usage for the mesh"""
        # Rough estimate: 8 bytes per cell for model + overhead
        bytes_per_cell = 8 * 5  # Model + sensitivity + temp arrays
        total_bytes = n_cells * bytes_per_cell
        
        if total_bytes < 1e6:
            return f"{total_bytes / 1e3:.1f} KB"
        elif total_bytes < 1e9:
            return f"{total_bytes / 1e6:.1f} MB"
        else:
            return f"{total_bytes / 1e9:.2f} GB"
    
    def _mesh_to_dict(self) -> Dict:
        """Convert mesh to dictionary for JSON serialization"""
        if self.mesh is None:
            raise ValueError("No mesh has been generated")
        
        return {
            'nCells': int(self.mesh.nC),
            'nNodes': int(self.mesh.nN),
            'shape': {
                'nx': int(self.mesh.shape_cells[0]),
                'ny': int(self.mesh.shape_cells[1]),
                'nz': int(self.mesh.shape_cells[2])
            },
            'origin': {
                'x': float(self.mesh.x0[0]),
                'y': float(self.mesh.x0[1]),
                'z': float(self.mesh.x0[2])
            },
            'extent': {
                'x': float(self.mesh.h[0].sum()),
                'y': float(self.mesh.h[1].sum()),
                'z': float(self.mesh.h[2].sum())
            },
            'cellSizes': {
                'hx_min': float(self.mesh.h[0].min()),
                'hx_max': float(self.mesh.h[0].max()),
                'hy_min': float(self.mesh.h[1].min()),
                'hy_max': float(self.mesh.h[1].max()),
                'hz_min': float(self.mesh.h[2].min()),
                'hz_max': float(self.mesh.h[2].max())
            },
            'bounds': {
                'minX': float(self.mesh.x0[0]),
                'maxX': float(self.mesh.x0[0] + self.mesh.h[0].sum()),
                'minY': float(self.mesh.x0[1]),
                'maxY': float(self.mesh.x0[1] + self.mesh.h[1].sum()),
                'minZ': float(self.mesh.x0[2]),
                'maxZ': float(self.mesh.x0[2] + self.mesh.h[2].sum())
            },
            'memory': self._estimate_memory(self.mesh.nC)
        }
    
    def get_mesh(self) -> Optional[TensorMesh]:
        """Get the generated mesh object"""
        return self.mesh


def generate_mesh_from_survey(
    survey_bounds: Dict,
    survey_cell_size: float,
    mesh_params: Dict
) -> Tuple[TensorMesh, Dict]:
    """
    Generate a mesh based on survey geometry.
    Dispatches to tensor or octree based on mesh_params['mesh_type'].

    Args:
        survey_bounds: Survey spatial bounds
        survey_cell_size: Average survey cell size
        mesh_params: {
            'cell_size_factor': Factor to multiply survey cell size
            'core_depth': Depth of core mesh in meters
            'padding_cells': Number of padding cells (tensor)
            'padding_factor': Growth factor for padding (tensor)
            'mesh_type': 'tensor' | 'octree'
            'max_refinement_level': OcTree max level (octree)
            'padding_distance': OcTree padding (octree)
            'refine_method': OcTree refinement method (octree)
        }

    Returns:
        (mesh, metadata_dict)
    """
    mesh_cell_size = survey_cell_size * mesh_params.get('cell_size_factor', 2.0)
    mesh_type = mesh_params.get('mesh_type', 'tensor')

    if mesh_type == 'octree':
        from .octree_mesh_generator import OcTreeMeshGenerator
        generator = OcTreeMeshGenerator()
        metadata = generator.generate_octree_mesh(
            survey_bounds=survey_bounds,
            cell_size=(mesh_cell_size, mesh_cell_size, mesh_cell_size),
            core_depth=mesh_params.get('core_depth', 1000.0),
            max_refinement_level=mesh_params.get('max_refinement_level', 4),
            padding_distance=mesh_params.get('padding_distance', 0.0),
            refine_method=mesh_params.get('refine_method', 'surface'),
        )
        return generator.get_mesh(), metadata
    else:
        generator = MeshGenerator()
        metadata = generator.generate_tensor_mesh(
            survey_bounds=survey_bounds,
            cell_size=(mesh_cell_size, mesh_cell_size, mesh_cell_size),
            core_depth=mesh_params.get('core_depth', 1000.0),
            padding_cells=mesh_params.get('padding_cells', 5),
            padding_factor=mesh_params.get('padding_factor', 1.3)
        )
        return generator.get_mesh(), metadata
