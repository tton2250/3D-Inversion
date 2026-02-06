"""
3D Magnetic Inversion using SimPEG v0.25.0+
Optimized for large meshes with iterative solver
"""

import numpy as np
import os
from typing import Dict, Optional, Callable
from discretize import TensorMesh
from discretize.base import BaseMesh
import time

# SimPEG imports - try new API first (simpeg), then old (SimPEG)
SIMPEG_AVAILABLE = False
SIMPEG_VERSION = None
SOLVER_CG = None

try:
    # Try new simpeg package first
    from simpeg import maps, data, data_misfit, regularization, optimization, inverse_problem, inversion, directives
    from simpeg.potential_fields import magnetics
    SIMPEG_AVAILABLE = True
    SIMPEG_VERSION = "new"
    print("[OK] simpeg (new) loaded successfully")
    
    # Patch for SimPEG v0.25.0 bug: Simulation3DIntegral doesn't have solver_opts
    # because it's an integral formulation (not PDE-based), but InverseProblem
    # incorrectly tries to access it
    def patch_potential_field_simulation():
        """
        Fix SimPEG v0.25.0 AttributeError: 'Simulation3DIntegral' object has no attribute 'solver_opts'
        
        Potential field simulations use integral formulations (direct numerical integration),
        not PDEs, so they don't solve linear systems and thus have no solver/solver_opts.
        However, InverseProblem.startup() incorrectly assumes all simulations have these attributes.
        """
        from simpeg.potential_fields.base import BasePFSimulation
        from simpeg.potential_fields.magnetics import Simulation3DIntegral
        
        if not hasattr(BasePFSimulation, 'solver'):
            BasePFSimulation.solver = None
            BasePFSimulation.solver_opts = {}
            print("[PATCH] Added solver/solver_opts to BasePFSimulation")
        
        if not hasattr(Simulation3DIntegral, 'solver'):
            Simulation3DIntegral.solver = None
            Simulation3DIntegral.solver_opts = {}
            print("[PATCH] Added solver/solver_opts to Simulation3DIntegral")
    
    # Apply patch immediately
    patch_potential_field_simulation()
    
    # Try to import iterative solver (not used by magnetics, but good to have)
    try:
        from pymatsolver import SolverCG
        SOLVER_CG = SolverCG
        print("[OK] SolverCG loaded (not used by magnetics integral formulation)")
    except ImportError:
        SOLVER_CG = None
        print("[INFO] pymatsolver not available (not needed for magnetics)")
            
except ImportError:
    try:
        # Fall back to old SimPEG package
        from SimPEG import maps, data, data_misfit, regularization, optimization, inverse_problem, inversion, directives
        from SimPEG.potential_fields import magnetics
        SIMPEG_AVAILABLE = True
        SIMPEG_VERSION = "old"
        print("[OK] SimPEG (legacy) loaded successfully")
        
        # Apply patch for old version too
        try:
            from SimPEG.potential_fields.base import BasePFSimulation
            from SimPEG.potential_fields.magnetics import Simulation3DIntegral
            
            if not hasattr(BasePFSimulation, 'solver'):
                BasePFSimulation.solver = None
                BasePFSimulation.solver_opts = {}
            if not hasattr(Simulation3DIntegral, 'solver'):
                Simulation3DIntegral.solver = None
                Simulation3DIntegral.solver_opts = {}
            print("[PATCH] Applied compatibility patch to legacy SimPEG")
        except Exception as e:
            print(f"[WARN] Could not apply patch: {e}")
        
        SOLVER_CG = None
        print("[INFO] Legacy SimPEG - solver not applicable")
            
    except ImportError as e:
        print(f"[ERROR] SimPEG NOT available: {e}")
        print("        Install with: pip install simpeg")


class MagneticInversion:
    """
    3D Magnetic Inversion using SimPEG
    Optimized for large meshes (millions of cells)
    """
    
    def __init__(
        self,
        mesh: BaseMesh,
        survey_data: np.ndarray,
        survey_locations: np.ndarray,
        inclination: float = 60.0,
        declination: float = 0.0,
        field_strength: float = 50000.0
    ):
        """
        Initialize magnetic inversion
        
        Args:
            mesh: 3D TensorMesh
            survey_data: 1D array of magnetic observations (nT)
            survey_locations: (n_obs, 3) array of observation locations
            inclination: Earth's field inclination (degrees)
            declination: Earth's field declination (degrees)
            field_strength: Earth's field strength (nT)
        """
        self.mesh = mesh
        self.survey_data = survey_data
        self.survey_locations = survey_locations
        self.inclination = inclination
        self.declination = declination
        self.field_strength = field_strength
        
        # Results
        self.model = None
        self.predicted_data = None
        self.final_misfit = None
        self.iterations = 0
        
        # Progress callback
        self.progress_callback = None
        
    def run(
        self,
        constraints: 'InversionConstraints',
        params: Dict,
        progress_callback: Optional[Callable] = None
    ) -> Dict:
        """
        Run 3D magnetic inversion
        
        Args:
            constraints: InversionConstraints object
            params: {
                'maxIterations': max iterations
                'targetMisfit': target data misfit
                'alpha_s': smallness regularization weight
                'alpha_x': x-smoothness weight
                'alpha_y': y-smoothness weight
                'alpha_z': z-smoothness weight
            }
            progress_callback: Optional callback for progress updates
            
        Returns:
            Dictionary with inversion results
        """
        self.progress_callback = progress_callback
        
        start_time = time.time()
        print(f"\n{'='*60}")
        print("Starting 3D Magnetic Inversion (SimPEG v0.25.0+)")
        print(f"{'='*60}")
        print(f"  Mesh cells: {self.mesh.nC:,}")
        print(f"  Observations: {len(self.survey_data):,}")
        print(f"  Field: Inc={self.inclination} deg, Dec={self.declination} deg, |B|={self.field_strength} nT")
        print(f"  Max iterations: {params.get('maxIterations', 40)}")
        print(f"  Target misfit: {params.get('targetMisfit', 1.0)}")
        print(f"  Formulation: Integral (direct sensitivity computation, no linear solve)")
        
        # Check mesh size - warn if very large
        if self.mesh.nC > 1_000_000:
            print(f"\n  [WARN] Large mesh detected ({self.mesh.nC:,} cells)")
            print(f"         Consider using sensitivity_dtype=float32 and store_sensitivities='disk'")
        
        # Hard limit for extremely large meshes
        MAX_CELLS = 10_000_000  # 10 million cells absolute max
        if self.mesh.nC > MAX_CELLS:
            raise RuntimeError(
                f"Mesh is too large for inversion: {self.mesh.nC:,} cells\n\n"
                f"Maximum allowed: {MAX_CELLS:,} cells\n\n"
                f"To fix this:\n"
                f"  1. Increase 'Cell Size Factor' (try 15-25 for large surveys)\n"
                f"  2. Reduce 'Core Depth' (try 500m for testing)\n"
                f"  3. Subsample your survey data before importing"
            )
        
        if not SIMPEG_AVAILABLE:
            raise RuntimeError(
                "SimPEG is not installed. Cannot run magnetic inversion.\n"
                "Install with: pip install simpeg\n"
                "This is required for real 3D magnetic inversion."
            )
        
        return self._run_simpeg_inversion(constraints, params)
    
    def _run_simpeg_inversion(self, constraints, params) -> Dict:
        """
        Run full SimPEG inversion with optimizations for large meshes
        """
        start_time = time.time()  # Track inversion duration
        
        try:
            self._report_progress(0, 0, "Building forward model...")
            
            # Create receiver locations (may be downsampled below)
            receiver_locations = self.survey_locations.copy()
            survey_data = self.survey_data.copy()
            
            # =====================================================================
            # CRITICAL: Downsample observations if too many
            # The sensitivity matrix is n_observations x n_cells
            # Too many observations makes computation extremely slow (days not hours)
            # =====================================================================
            MAX_OBSERVATIONS = params.get('maxObservations', 100_000)  # Default 100K
            
            n_obs = len(survey_data)
            if n_obs > MAX_OBSERVATIONS:
                downsample_factor = int(np.ceil(n_obs / MAX_OBSERVATIONS))
                indices = np.arange(0, n_obs, downsample_factor)
                
                receiver_locations = receiver_locations[indices]
                survey_data = survey_data[indices]
                
                print(f"\n  [WARNING] Survey data downsampled for performance!")
                print(f"    Original observations: {n_obs:,}")
                print(f"    Downsampled to: {len(survey_data):,}")
                print(f"    Downsample factor: {downsample_factor}x")
                print(f"    This prevents extremely long runtimes (days -> hours)")
                print(f"    Adjust 'maxObservations' parameter to change this limit\n")
            
            # Create receivers
            receivers = magnetics.receivers.Point(
                receiver_locations, 
                components="tmi"  # Total Magnetic Intensity
            )
            
            # Create source field - API differs between versions
            try:
                # New simpeg API (v0.18+)
                source_field = magnetics.sources.UniformBackgroundField(
                    receiver_list=[receivers],
                    amplitude=self.field_strength,
                    inclination=self.inclination,
                    declination=self.declination
                )
            except AttributeError:
                # Old SimPEG API
                source_field = magnetics.sources.SourceField(
                    receiver_list=[receivers],
                    parameters=(self.field_strength, self.inclination, self.declination)
                )
            
            # Create survey
            survey = magnetics.survey.Survey(source_field)
            
            # Create data object (using potentially downsampled survey_data)
            data_obj = data.Data(
                survey,
                dobs=survey_data,
                standard_deviation=params.get('dataUncertainty', 1.0) * np.ones(len(survey_data))
            )
            
            self._report_progress(5, 0, "Setting up simulation (memory-efficient mode)...")
            
            # Use full mesh
            n_cells = self.mesh.nC
            model_map = maps.IdentityMap(nP=n_cells)
            
            # Keep active_cells reference for bounds
            active_cells = constraints.active_cells
            n_active = int(active_cells.sum())
            
            print(f"  Creating Simulation3DIntegral...")
            print(f"    Mesh cells: {self.mesh.nC:,}")
            print(f"    Active cells: {n_active:,}")
            print(f"    Observations: {len(survey_data):,} (after downsampling if applied)")
            
            # Warn about imbalanced ratio
            obs_to_cell_ratio = len(survey_data) / self.mesh.nC
            if obs_to_cell_ratio > 10:
                print(f"    [WARNING] High obs/cell ratio: {obs_to_cell_ratio:.1f}:1")
                print(f"              Consider increasing Cell Size Factor for faster inversions")
            
            # Create simulation with memory-efficient settings
            # Note: SimPEG v0.25.0 doesn't support forward_only with geoana engine
            # Must use 'ram' or 'disk' for store_sensitivities
            sim_kwargs = {
                'mesh': self.mesh,
                'survey': survey,
                'chiMap': model_map,
            }
            
            # Estimate memory needed for sensitivity matrix
            # G matrix size = n_observations x n_cells x 8 bytes (float64)
            n_obs = len(survey_data)
            n_cells = self.mesh.nC
            sensitivity_bytes = n_obs * n_cells * 8  # float64
            sensitivity_gb = sensitivity_bytes / (1024**3)
            
            print(f"    Sensitivity matrix: {n_obs:,} x {n_cells:,} = {sensitivity_gb:.2f} GB")
            
            # Decide storage strategy based on matrix size
            # Use 'ram' for small matrices (<4GB), 'disk' for larger ones
            if sensitivity_gb > 4.0:
                print(f"    [INFO] Large sensitivity matrix - using disk storage")
                sim_kwargs['store_sensitivities'] = 'disk'
                
                # Ensure sensitivity directory exists
                sensitivity_path = './tmp/sensitivity/'
                os.makedirs(sensitivity_path, exist_ok=True)
                sim_kwargs['sensitivity_path'] = sensitivity_path
                
                # Use float32 to halve memory usage
                try:
                    sim_kwargs['sensitivity_dtype'] = np.float32
                    print(f"    [INFO] Using float32 for sensitivities (halves memory)")
                except:
                    pass
            else:
                # For smaller matrices, store in RAM (required by SimPEG v0.25.0)
                # Note: 'forward_only' is NOT supported with geoana engine
                print(f"    [INFO] Storing sensitivities in RAM ({sensitivity_gb:.2f} GB)")
                sim_kwargs['store_sensitivities'] = 'ram'
            
            simulation = magnetics.Simulation3DIntegral(**sim_kwargs)
            
            print(f"    [OK] Simulation created (integral formulation)")
            print(f"         Sensitivities: {sim_kwargs.get('store_sensitivities', 'forward_only')}")
            
            self._report_progress(10, 0, "Setting up data misfit...")
            
            # Data misfit
            dmis = data_misfit.L2DataMisfit(data=data_obj, simulation=simulation)
            
            self._report_progress(15, 0, "Setting up regularization...")
            
            # Regularization (with depth weighting if available)
            reg_kwargs = {
                'mesh': self.mesh,
                'reference_model': constraints.reference_model,
                'alpha_s': params.get('alpha_s', 1e-4),
                'alpha_x': params.get('alpha_x', 1.0),
                'alpha_y': params.get('alpha_y', 1.0),
                'alpha_z': params.get('alpha_z', 1.0),
            }

            regularization_type = params.get('regularizationType', 'l2')
            use_irls = regularization_type == 'sparse'

            if use_irls:
                try:
                    reg = regularization.Sparse(**reg_kwargs)
                    sparse_norms = params.get('sparse_norms', [1, 1, 1, 1])
                    reg.norms = sparse_norms
                    print(f"    [OK] Sparse regularization with norms={sparse_norms}")
                except Exception as e:
                    print(f"    [WARN] Sparse regularization failed ({e}), falling back to L2")
                    reg = regularization.WeightedLeastSquares(**reg_kwargs)
                    use_irls = False
            else:
                try:
                    reg = regularization.WeightedLeastSquares(**reg_kwargs)
                except (TypeError, AttributeError) as e:
                    print(f"    WeightedLeastSquares failed: {e}")
                    reg = regularization.Sparse(**reg_kwargs)

            # Apply depth weighting to regularization cells
            if not np.allclose(constraints.cell_weights, 1.0):
                try:
                    reg.set_weights(depth=constraints.cell_weights)
                    print(f"    [OK] Depth weighting applied to regularization")
                except Exception as e:
                    print(f"    [WARN] Could not apply depth weights: {e}")
            
            self._report_progress(20, 0, "Setting up optimization...")
            
            # Optimization - use v0.25.0 API with correct parameter names
            # Fixed: tolCG -> cg_atol, maxIterCG -> cg_maxiter
            try:
                # Try new v0.25.0 API first
                opt = optimization.ProjectedGNCG(
                    maxIter=params.get('maxIterations', 40),
                    lower=constraints.lower_bound,
                    upper=constraints.upper_bound,
                    maxIterLS=20,
                    cg_maxiter=30,      # v0.25.0: was maxIterCG
                    cg_atol=1e-3,       # v0.25.0: was tolCG
                )
                print(f"    Using v0.25.0 optimization API")
            except TypeError:
                # Fall back to older API
                opt = optimization.ProjectedGNCG(
                    maxIter=params.get('maxIterations', 40),
                    lower=constraints.lower_bound,
                    upper=constraints.upper_bound,
                    maxIterLS=20,
                    maxIterCG=30,       # Legacy parameter
                    tolCG=1e-3,         # Legacy parameter
                )
                print(f"    Using legacy optimization API")
            
            # Inverse problem
            inv_prob = inverse_problem.BaseInvProblem(dmis, reg, opt)
            
            # Directives - use v0.25.0 API
            starting_beta = directives.BetaEstimate_ByEig(beta0_ratio=1e1)
            beta_schedule = directives.BetaSchedule(coolingFactor=2, coolingRate=1)
            target_misfit = directives.TargetMisfit(chifact=params.get('targetMisfit', 1.0))

            # SaveOutputEveryIteration - v0.25.0: save_txt -> on_disk
            try:
                save_iteration = directives.SaveOutputEveryIteration(on_disk=False)
                print(f"    Using v0.25.0 SaveOutputEveryIteration API")
            except TypeError:
                save_iteration = directives.SaveOutputEveryIteration(save_txt=False)
                print(f"    Using legacy SaveOutputEveryIteration API")

            # Custom progress directive
            class ProgressDirective(directives.InversionDirective):
                def __init__(self, callback):
                    super().__init__()
                    self.callback = callback

                def endIter(self):
                    if self.callback:
                        progress = min(95, 20 + int(75 * self.opt.iter / self.opt.maxIter))
                        self.callback(
                            progress,
                            self.opt.iter,
                            f"Iteration {self.opt.iter}: phi_d={self.invProb.phi_d:.2f}, phi_m={self.invProb.phi_m:.2f}"
                        )

            progress_dir = ProgressDirective(self._report_progress)

            # Build directive list based on regularization type
            if use_irls:
                try:
                    update_irls = directives.Update_IRLS(
                        max_irls_iterations=params.get('max_irls_iterations', 20),
                        coolingFactor=params.get('irls_cooling_factor', 1.5),
                        chifact_start=params.get('chifact_start', 1.0),
                    )
                    sensitivity_weights = directives.UpdateSensitivityWeights(every_iteration=False)
                    directive_list = [
                        sensitivity_weights, starting_beta, beta_schedule,
                        update_irls, save_iteration, progress_dir,
                    ]
                    print(f"    [OK] IRLS directives configured (max_irls={params.get('max_irls_iterations', 20)})")
                except Exception as e:
                    print(f"    [WARN] IRLS directives failed ({e}), using standard L2 directives")
                    directive_list = [starting_beta, beta_schedule, target_misfit, save_iteration, progress_dir]
            else:
                directive_list = [starting_beta, beta_schedule, target_misfit, save_iteration, progress_dir]

            # Create inversion
            inv = inversion.BaseInversion(
                inv_prob,
                directiveList=directive_list
            )
            
            self._report_progress(25, 0, "Running inversion (this may take a while)...")
            print(f"\n  Starting iterative inversion...")
            print(f"  Integral formulation: sensitivities computed via numerical integration")
            
            # Starting model - MUST be in the interior of the feasible region
            # If m0 sits exactly on the lower bound (0.0), the ProjectedGNCG
            # optimizer cannot compute a descent direction (CG gets 0 iterations,
            # NaN residuals) and the model never moves.
            lower = constraints.lower_bound
            upper = constraints.upper_bound
            m0 = np.ones(self.mesh.nC) * (lower + 0.01 * (upper - lower))
            print(f"    Starting model: {m0[0]:.6f} SI (1% above lower bound)")

            # Run inversion
            self.model = inv.run(m0)
            
            # Predicted data
            self.predicted_data = simulation.dpred(self.model)

            # Store the (possibly downsampled) survey data used for inversion
            self._inversion_survey_data = survey_data

            # Final statistics
            self.iterations = opt.iter
            self.final_misfit = inv_prob.phi_d / len(survey_data)
            
            elapsed_time = time.time() - start_time
            
            self._report_progress(100, self.iterations, "Inversion complete!")
            
            print(f"\n{'='*60}")
            print("Inversion Complete!")
            print(f"{'='*60}")
            print(f"  Iterations: {self.iterations}")
            print(f"  Final misfit: {self.final_misfit:.4f}")
            print(f"  Model range: {self.model.min():.6f} to {self.model.max():.6f} SI")
            print(f"  Elapsed time: {elapsed_time:.1f} seconds")
            
            return self._get_results_dict(elapsed_time)
            
        except Exception as e:
            print(f"\n{'='*60}")
            print(f"[ERROR] INVERSION FAILED")
            print(f"{'='*60}")
            print(f"Error: {str(e)}")
            import traceback
            traceback.print_exc()
            print(f"{'='*60}")
            
            # Raise the error - do NOT fall back to fake results
            raise RuntimeError(
                f"SimPEG inversion failed: {str(e)}\n\n"
                "Possible causes:\n"
                "  - Mesh too large (reduce Cell Size Factor or Core Depth)\n"
                "  - Out of memory (try smaller mesh or use store_sensitivities='disk')\n"
                "  - Invalid data (check survey data for NaN/Inf values)\n"
                "  - Numerical instability (try different regularization parameters)\n\n"
                "For very large meshes (>1M cells):\n"
                "  - Sensitivities will be stored on disk automatically\n"
                "  - Ensure you have sufficient disk space"
            )
    
    def _report_progress(self, progress: int, iteration: int, message: str):
        """Report progress to callback"""
        print(f"  [{progress:3d}%] {message}")
        if self.progress_callback:
            self.progress_callback(progress, iteration, message)
    
    def _get_results_dict(self, elapsed_time: float) -> Dict:
        """Package results as dictionary"""
        
        # Calculate residuals using the data that was actually used in inversion
        # (may be downsampled from self.survey_data)
        inversion_data = getattr(self, '_inversion_survey_data', self.survey_data)
        if self.predicted_data is not None:
            residuals = inversion_data - self.predicted_data
            rms_residual = np.sqrt(np.mean(residuals**2))
        else:
            rms_residual = None
        
        return {
            'success': True,
            'iterations': int(self.iterations),
            'finalMisfit': float(self.final_misfit) if self.final_misfit else None,
            'elapsedTime': float(elapsed_time),
            'modelStatistics': {
                'min': float(self.model.min()),
                'max': float(self.model.max()),
                'mean': float(self.model.mean()),
                'std': float(self.model.std()),
                'nonZero': int(np.count_nonzero(self.model > 1e-6))
            },
            'dataFit': {
                'rmsResidual': float(rms_residual) if rms_residual else None,
                'observedRange': {
                    'min': float(inversion_data.min()),
                    'max': float(inversion_data.max())
                },
                'predictedRange': {
                    'min': float(self.predicted_data.min()) if self.predicted_data is not None else None,
                    'max': float(self.predicted_data.max()) if self.predicted_data is not None else None
                }
            },
            'solverUsed': 'Integral formulation (no linear solve required)',
            'simpegAvailable': SIMPEG_AVAILABLE
        }


def run_magnetic_inversion(
    mesh: BaseMesh,
    survey_data: np.ndarray,
    survey_bounds: Dict,
    constraints_params: Dict,
    inversion_params: Dict,
    magnetic_params: Dict
) -> Dict:
    """
    Run complete magnetic inversion workflow
    
    Args:
        mesh: TensorMesh object
        survey_data: 2D grid of magnetic observations
        survey_bounds: Survey spatial bounds
        constraints_params: Constraint parameters
        inversion_params: Inversion parameters
        magnetic_params: Magnetic field parameters (inclination, declination)
        
    Returns:
        Inversion results dictionary
    """
    from .constraints import create_default_constraints

    # Auto-tile dispatch for large surveys
    auto_tile = inversion_params.get('autoTile', True)
    tile_threshold = inversion_params.get('tileThreshold', 20000)
    n_obs_total = survey_data.size
    if auto_tile and n_obs_total > tile_threshold:
        try:
            from .tile_inversion import TileInversion
            print(f"[AUTO-TILE] Survey has {n_obs_total:,} observations > threshold {tile_threshold:,}")
            tiler = TileInversion(
                max_obs_per_tile=inversion_params.get('maxObsPerTile', 5000),
                tile_overlap=inversion_params.get('tileOverlap', 0.2),
            )
            return tiler.run_tiled_inversion(
                survey_data=survey_data,
                survey_bounds=survey_bounds,
                constraints_params=constraints_params,
                inversion_params=inversion_params,
                magnetic_params=magnetic_params,
            )
        except ImportError:
            print("[AUTO-TILE] tile_inversion module not available, falling back to standard inversion")
        except Exception as e:
            print(f"[AUTO-TILE] Tiled inversion failed ({e}), falling back to standard inversion")

    print("Setting up magnetic inversion...")
    
    # Create observation locations (at survey surface)
    rows, cols = survey_data.shape
    x = np.linspace(survey_bounds['minX'], survey_bounds['maxX'], cols)
    y = np.linspace(survey_bounds['minY'], survey_bounds['maxY'], rows)
    X, Y = np.meshgrid(x, y)
    Z = np.zeros_like(X)  # At surface
    
    survey_locations = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    
    # Ensure survey data is numeric (convert to float64)
    try:
        survey_data_float = survey_data.astype(np.float64, copy=False)
    except (ValueError, TypeError):
        print(f"Warning: Could not convert survey data to float64, dtype={survey_data.dtype}")
        survey_data_float = survey_data
    
    survey_data_flat = survey_data_float.ravel()
    
    # Remove any NaN or invalid values
    try:
        valid = np.isfinite(survey_data_flat)
    except TypeError:
        # If still can't use isfinite, try to filter manually
        print(f"Warning: Using manual filtering for non-numeric data")
        valid = np.ones(len(survey_data_flat), dtype=bool)
    
    survey_locations = survey_locations[valid]
    survey_data_flat = survey_data_flat[valid]

    # =====================================================================
    # Regional field removal.
    # If the data has already been separated (via the /api/processing/regional-residual
    # endpoint), skip this step. Otherwise, apply polynomial order=1 as fallback.
    # =====================================================================
    is_separated = inversion_params.get('is_separated', False)
    if is_separated:
        print(f"  Survey locations: {len(survey_data_flat):,}")
        print(f"  Data already separated (regional removed upstream)")
        print(f"  Anomaly range: {survey_data_flat.min():.2f} to {survey_data_flat.max():.2f} nT")
    else:
        from .regional_residual import polynomial_separation
        _meta = {'bounds': survey_bounds, 'cellSize': {'dx': 1.0, 'dy': 1.0}}
        try:
            residual_2d = survey_data.copy()
            res_grid, reg_grid, sep_info = polynomial_separation(residual_2d, _meta, order=1)
            # Apply to flat data: use the mean of the regional as a simple shift
            data_mean = float(np.nanmean(reg_grid))
            survey_data_flat = survey_data_flat - data_mean
            print(f"  Survey locations: {len(survey_data_flat):,}")
            print(f"  Regional field removed: {data_mean:.2f} nT (polynomial order=1 fallback)")
            print(f"  Anomaly range: {survey_data_flat.min():.2f} to {survey_data_flat.max():.2f} nT")
        except Exception as e:
            # Ultimate fallback: mean subtraction
            data_mean = float(np.mean(survey_data_flat))
            survey_data_flat = survey_data_flat - data_mean
            print(f"  Survey locations: {len(survey_data_flat):,}")
            print(f"  Regional field removed: {data_mean:.2f} nT (mean subtracted, polynomial failed: {e})")
            print(f"  Anomaly range: {survey_data_flat.min():.2f} to {survey_data_flat.max():.2f} nT")

    # Adjust data uncertainty: if the user-specified value seems too small
    # relative to the anomaly amplitude, use a percentage of the data range.
    anomaly_range = survey_data_flat.max() - survey_data_flat.min()
    user_uncertainty = inversion_params.get('dataUncertainty', 5.0)
    if anomaly_range > 0 and user_uncertainty < 0.001 * anomaly_range:
        auto_uncertainty = max(0.02 * anomaly_range, 1.0)  # 2% of range, min 1 nT
        print(f"  [INFO] Data uncertainty {user_uncertainty} nT is very small relative to")
        print(f"         anomaly range {anomaly_range:.1f} nT. Auto-adjusting to {auto_uncertainty:.2f} nT")
        inversion_params = {**inversion_params, 'dataUncertainty': auto_uncertainty}

    # Create constraints
    constraints = create_default_constraints(mesh, constraints_params)
    
    # Create inversion object
    mag_inversion = MagneticInversion(
        mesh=mesh,
        survey_data=survey_data_flat,
        survey_locations=survey_locations,
        inclination=magnetic_params.get('inclination', 60.0),
        declination=magnetic_params.get('declination', 0.0),
        field_strength=magnetic_params.get('fieldStrength', 50000.0)
    )
    
    # Run inversion
    results = mag_inversion.run(constraints, inversion_params)
    
    # Add model to results
    results['model'] = mag_inversion.model
    results['mesh'] = mesh
    
    return results
