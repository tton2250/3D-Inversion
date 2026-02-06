"""
Constraints for Magnetic Inversion
Defines bounds, reference models, and geological priors
"""

import numpy as np
from typing import Dict, Optional, Tuple
from discretize import TensorMesh
from discretize.base import BaseMesh


class InversionConstraints:
    """
    Manage constraints for 3D magnetic inversion
    """

    def __init__(self, mesh: BaseMesh):
        """
        Initialize constraints for a given mesh
        
        Args:
            mesh: discretize TensorMesh object
        """
        self.mesh = mesh
        self.n_cells = mesh.nC
        
        # Default bounds: no constraint
        self.lower_bound = np.full(self.n_cells, 0.0)       # Susceptibility >= 0 (paramagnetic)
        self.upper_bound = np.full(self.n_cells, np.inf)    # No upper limit
        
        # Reference model: starting guess (used for regularization)
        self.reference_model = np.zeros(self.n_cells)
        
        # Active cells: which cells to include in inversion
        self.active_cells = np.ones(self.n_cells, dtype=bool)
        
        # Cell weights: for custom regularization
        self.cell_weights = np.ones(self.n_cells)
        
    def set_global_bounds(
        self,
        lower: float = 0.0,
        upper: float = 1.0
    ):
        """
        Set global susceptibility bounds for all cells
        
        Args:
            lower: Minimum susceptibility (SI units)
            upper: Maximum susceptibility (SI units)
        """
        self.lower_bound = np.full(self.n_cells, lower)
        self.upper_bound = np.full(self.n_cells, upper)
        print(f"[OK] Global bounds set: {lower:.4f} to {upper:.4f} SI")
        
    def set_reference_model(
        self,
        value: float = 0.0,
        type: str = "constant"
    ):
        """
        Set reference model for regularization
        
        Args:
            value: Reference susceptibility value
            type: "constant", "depth_weighted", or "surface_weighted"
        """
        if type == "constant":
            self.reference_model = np.full(self.n_cells, value)
        elif type == "depth_weighted":
            # Increase reference with depth (deeper = more susceptible)
            cell_centers = self.mesh.cell_centers
            depths = -cell_centers[:, 2]  # Z is negative downward
            max_depth = depths.max()
            self.reference_model = value * (depths / max_depth)
        elif type == "surface_weighted":
            # Decrease reference with depth (shallower = more susceptible)
            cell_centers = self.mesh.cell_centers
            depths = -cell_centers[:, 2]
            max_depth = depths.max()
            self.reference_model = value * (1 - depths / max_depth)
        else:
            self.reference_model = np.full(self.n_cells, value)
            
        print(f"[OK] Reference model set: type={type}, base_value={value:.4f}")
        
    def set_depth_weighting(self, beta: float = 2.0):
        """
        Apply depth weighting to cells (standard practice for potential field inversion)
        
        Args:
            beta: Depth weighting exponent (typically 2.0 for magnetic)
        """
        cell_centers = self.mesh.cell_centers
        depths = -cell_centers[:, 2]  # Z is negative
        
        # Avoid division by zero at surface
        depths = np.maximum(depths, 1.0)
        
        # Depth weighting: w = 1/z^(beta/2)
        self.cell_weights = 1.0 / (depths ** (beta / 2.0))
        
        # Normalize
        self.cell_weights /= self.cell_weights.max()
        
        print(f"[OK] Depth weighting applied: beta={beta}")
        
    def set_region_bounds(
        self,
        region_bounds: Dict,
        susceptibility_bounds: Tuple[float, float]
    ):
        """
        Set bounds for a specific region
        
        Args:
            region_bounds: {'minX', 'maxX', 'minY', 'maxY', 'minZ', 'maxZ'}
            susceptibility_bounds: (lower, upper) susceptibility values
        """
        cell_centers = self.mesh.cell_centers
        
        # Find cells within region
        in_region = (
            (cell_centers[:, 0] >= region_bounds.get('minX', -np.inf)) &
            (cell_centers[:, 0] <= region_bounds.get('maxX', np.inf)) &
            (cell_centers[:, 1] >= region_bounds.get('minY', -np.inf)) &
            (cell_centers[:, 1] <= region_bounds.get('maxY', np.inf)) &
            (cell_centers[:, 2] >= region_bounds.get('minZ', -np.inf)) &
            (cell_centers[:, 2] <= region_bounds.get('maxZ', np.inf))
        )
        
        n_cells_in_region = in_region.sum()
        self.lower_bound[in_region] = susceptibility_bounds[0]
        self.upper_bound[in_region] = susceptibility_bounds[1]
        
        print(f"[OK] Region bounds set: {n_cells_in_region} cells constrained to {susceptibility_bounds}")
        
    def exclude_air_cells(self, surface_elevation: float = 0.0):
        """
        Exclude cells above the surface from inversion
        
        Args:
            surface_elevation: Z coordinate of surface (default 0.0)
        """
        cell_centers = self.mesh.cell_centers
        above_surface = cell_centers[:, 2] > surface_elevation
        
        self.active_cells = ~above_surface
        n_excluded = above_surface.sum()
        
        print(f"[OK] Excluded {n_excluded} air cells above z={surface_elevation}")
        
    def get_constraints_dict(self) -> Dict:
        """
        Export constraints as dictionary for API response
        """
        return {
            'nCells': int(self.n_cells),
            'nActiveCells': int(self.active_cells.sum()),
            'bounds': {
                'lower': {
                    'min': float(self.lower_bound.min()),
                    'max': float(self.lower_bound.max()),
                    'mean': float(self.lower_bound.mean())
                },
                'upper': {
                    'min': float(self.upper_bound.min()),
                    'max': float(self.upper_bound.max()),
                    'mean': float(self.upper_bound.mean())
                }
            },
            'referenceModel': {
                'min': float(self.reference_model.min()),
                'max': float(self.reference_model.max()),
                'mean': float(self.reference_model.mean())
            },
            'depthWeighting': {
                'applied': not np.allclose(self.cell_weights, 1.0),
                'min': float(self.cell_weights.min()),
                'max': float(self.cell_weights.max())
            }
        }


def create_mvi_constraints(mesh: BaseMesh, params: Dict) -> InversionConstraints:
    """
    Create constraints for MVI (3-component) inversion.
    Model size is 3*nC for Cartesian (Mx, My, Mz).

    Args:
        mesh: discretize mesh (Tensor or Tree)
        params: Same as create_default_constraints plus 'mviParameterization'
    """
    n_cells = mesh.nC
    max_susc = params.get('upperBound', 1.0)
    parameterization = params.get('mviParameterization', 'cartesian')

    constraints = InversionConstraints.__new__(InversionConstraints)
    constraints.mesh = mesh
    constraints.n_cells = n_cells

    if parameterization == 'cartesian':
        # 3 components: Mx, My, Mz each can be [-max, +max]
        constraints.lower_bound = np.full(3 * n_cells, -max_susc)
        constraints.upper_bound = np.full(3 * n_cells, max_susc)
        constraints.reference_model = np.zeros(3 * n_cells)
    else:
        # Spherical: amplitude [0, max], theta [-pi, pi], phi [-pi, pi]
        lower = np.concatenate([
            np.zeros(n_cells),            # amplitude >= 0
            np.full(n_cells, -np.pi),     # theta
            np.full(n_cells, -np.pi),     # phi
        ])
        upper = np.concatenate([
            np.full(n_cells, max_susc),   # amplitude
            np.full(n_cells, np.pi),      # theta
            np.full(n_cells, np.pi),      # phi
        ])
        constraints.lower_bound = lower
        constraints.upper_bound = upper
        constraints.reference_model = np.zeros(3 * n_cells)

    constraints.active_cells = np.ones(n_cells, dtype=bool)
    constraints.cell_weights = np.ones(n_cells)

    # Apply depth weighting
    if params.get('depthWeightingBeta', 0) > 0:
        constraints.set_depth_weighting(beta=params['depthWeightingBeta'])

    if params.get('excludeAir', True):
        constraints.exclude_air_cells()

    return constraints


def create_default_constraints(mesh: BaseMesh, params: Dict) -> InversionConstraints:
    """
    Create constraints with default settings
    
    Args:
        mesh: TensorMesh object
        params: {
            'lowerBound': minimum susceptibility (SI)
            'upperBound': maximum susceptibility (SI)
            'referenceValue': reference model value
            'referenceType': 'constant' | 'depth_weighted' | 'surface_weighted'
            'depthWeightingBeta': depth weighting exponent
            'excludeAir': whether to exclude air cells
        }
    """
    constraints = InversionConstraints(mesh)
    
    # Set bounds
    constraints.set_global_bounds(
        lower=params.get('lowerBound', 0.0),
        upper=params.get('upperBound', 1.0)
    )
    
    # Set reference model
    constraints.set_reference_model(
        value=params.get('referenceValue', 0.0),
        type=params.get('referenceType', 'constant')
    )
    
    # Apply depth weighting
    if params.get('depthWeightingBeta', 0) > 0:
        constraints.set_depth_weighting(beta=params['depthWeightingBeta'])
    
    # Exclude air cells
    if params.get('excludeAir', True):
        constraints.exclude_air_cells()
    
    return constraints
