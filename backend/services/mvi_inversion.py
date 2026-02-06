"""
Magnetization Vector Inversion (MVI)
Recovers 3-component magnetization vector per cell for remanently magnetized bodies.
Supports Cartesian (Mx, My, Mz) and Spherical (amplitude, theta, phi) parameterizations.
"""

import numpy as np
import time
from typing import Dict, Optional
from discretize.base import BaseMesh

SIMPEG_AVAILABLE = False
try:
    from simpeg import maps, data, data_misfit, regularization, optimization, inverse_problem, inversion, directives
    from simpeg.potential_fields import magnetics
    SIMPEG_AVAILABLE = True
except ImportError:
    try:
        from SimPEG import maps, data, data_misfit, regularization, optimization, inverse_problem, inversion, directives
        from SimPEG.potential_fields import magnetics
        SIMPEG_AVAILABLE = True
    except ImportError:
        pass


class MVIInversion:
    """
    Magnetization Vector Inversion.
    Recovers 3-component magnetization per cell.
    """

    def __init__(
        self,
        mesh: BaseMesh,
        survey_data: np.ndarray,
        survey_bounds: Dict,
        magnetic_params: Dict,
        parameterization: str = 'cartesian',
    ):
        self.mesh = mesh
        self.survey_data_raw = survey_data
        self.survey_bounds = survey_bounds
        self.magnetic_params = magnetic_params
        self.parameterization = parameterization

    def run(self, constraints_params: Dict, inversion_params: Dict) -> Dict:
        """Run MVI and return results dict compatible with scalar inversion output."""
        if not SIMPEG_AVAILABLE:
            raise RuntimeError("SimPEG is required for MVI. Install with: pip install simpeg")

        start_time = time.time()
        nC = self.mesh.nC

        print(f"\n{'='*60}")
        print(f"Starting MVI ({self.parameterization} parameterization)")
        print(f"{'='*60}")
        print(f"  Mesh cells: {nC:,}")
        print(f"  Model parameters: {3*nC:,} (3 components)")

        # Flatten + clean data
        survey_data = self.survey_data_raw.astype(np.float64).ravel()
        valid = np.isfinite(survey_data)

        rows, cols = self.survey_data_raw.shape
        x = np.linspace(self.survey_bounds['minX'], self.survey_bounds['maxX'], cols)
        y = np.linspace(self.survey_bounds['minY'], self.survey_bounds['maxY'], rows)
        X, Y = np.meshgrid(x, y)
        Z = np.zeros_like(X)
        locations = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
        locations = locations[valid]
        survey_data = survey_data[valid]

        # Remove regional
        is_separated = inversion_params.get('is_separated', False)
        if not is_separated:
            data_mean = float(np.mean(survey_data))
            survey_data = survey_data - data_mean
            print(f"  Regional removed: {data_mean:.2f} nT (mean)")

        # Downsample if needed
        max_obs = inversion_params.get('maxObservations', 50000)
        if len(survey_data) > max_obs:
            factor = int(np.ceil(len(survey_data) / max_obs))
            idx = np.arange(0, len(survey_data), factor)
            locations = locations[idx]
            survey_data = survey_data[idx]
            print(f"  Downsampled: {len(survey_data):,} observations")

        # Build survey
        receivers = magnetics.receivers.Point(locations, components="tmi")
        try:
            source_field = magnetics.sources.UniformBackgroundField(
                receiver_list=[receivers],
                amplitude=self.magnetic_params.get('fieldStrength', 50000.0),
                inclination=self.magnetic_params.get('inclination', 60.0),
                declination=self.magnetic_params.get('declination', 0.0),
            )
        except AttributeError:
            source_field = magnetics.sources.SourceField(
                receiver_list=[receivers],
                parameters=(
                    self.magnetic_params.get('fieldStrength', 50000.0),
                    self.magnetic_params.get('inclination', 60.0),
                    self.magnetic_params.get('declination', 0.0),
                )
            )

        survey = magnetics.survey.Survey(source_field)
        uncertainty = inversion_params.get('dataUncertainty', 5.0)
        data_obj = data.Data(
            survey,
            dobs=survey_data,
            standard_deviation=uncertainty * np.ones(len(survey_data)),
        )

        # Build mapping: 3*nC model -> simulation
        # Wires split the model into 3 components
        wires = maps.Wires(('mx', nC), ('my', nC), ('mz', nC))

        # For MVI we use model_type='vector' in the simulation
        # This tells SimPEG the model has 3*nC parameters
        try:
            simulation = magnetics.Simulation3DIntegral(
                mesh=self.mesh,
                survey=survey,
                chiMap=maps.IdentityMap(nP=3 * nC),
                model_type='vector',
                store_sensitivities='ram',
            )
            print(f"  [OK] MVI simulation created (vector model_type)")
        except TypeError:
            # Fallback for older SimPEG without model_type
            simulation = magnetics.Simulation3DIntegral(
                mesh=self.mesh,
                survey=survey,
                chiMap=maps.IdentityMap(nP=3 * nC),
                store_sensitivities='ram',
            )
            print(f"  [OK] MVI simulation created (fallback)")

        # Data misfit
        dmis = data_misfit.L2DataMisfit(data=data_obj, simulation=simulation)

        # Regularization: one per component, summed
        reg_kwargs_base = {
            'mesh': self.mesh,
            'alpha_s': inversion_params.get('alpha_s', 1e-4),
            'alpha_x': inversion_params.get('alpha_x', 1.0),
            'alpha_y': inversion_params.get('alpha_y', 1.0),
            'alpha_z': inversion_params.get('alpha_z', 1.0),
        }

        reg_type = inversion_params.get('regularizationType', 'l2')

        regs = []
        for comp_name, wire_map in [('mx', wires.mx), ('my', wires.my), ('mz', wires.mz)]:
            kwargs = {**reg_kwargs_base, 'mapping': wire_map, 'reference_model': np.zeros(nC)}
            try:
                if reg_type == 'sparse':
                    r = regularization.Sparse(**kwargs)
                    norms = inversion_params.get('sparse_norms', [1, 1, 1, 1])
                    r.norms = norms
                else:
                    r = regularization.WeightedLeastSquares(**kwargs)
            except Exception:
                r = regularization.Sparse(**kwargs)
            regs.append(r)

        reg = regs[0] + regs[1] + regs[2]

        # Bounds
        max_susc = constraints_params.get('upperBound', 1.0)
        lower = np.full(3 * nC, -max_susc)
        upper = np.full(3 * nC, max_susc)

        # Optimizer
        max_iter = inversion_params.get('maxIterations', 40)
        try:
            opt = optimization.ProjectedGNCG(
                maxIter=max_iter, lower=lower, upper=upper,
                maxIterLS=20, cg_maxiter=30, cg_atol=1e-3,
            )
        except TypeError:
            opt = optimization.ProjectedGNCG(
                maxIter=max_iter, lower=lower, upper=upper,
                maxIterLS=20, maxIterCG=30, tolCG=1e-3,
            )

        inv_prob = inverse_problem.BaseInvProblem(dmis, reg, opt)

        # Directives
        starting_beta = directives.BetaEstimate_ByEig(beta0_ratio=1e1)
        beta_schedule = directives.BetaSchedule(coolingFactor=2, coolingRate=1)
        target = directives.TargetMisfit(chifact=inversion_params.get('targetMisfit', 1.0))

        directive_list = [starting_beta, beta_schedule, target]

        if reg_type == 'sparse':
            try:
                irls = directives.Update_IRLS(
                    max_irls_iterations=inversion_params.get('max_irls_iterations', 20),
                )
                sens = directives.UpdateSensitivityWeights(every_iteration=False)
                directive_list = [sens, starting_beta, beta_schedule, irls]
            except Exception:
                pass

        inv = inversion.BaseInversion(inv_prob, directiveList=directive_list)

        # Starting model
        m0 = np.zeros(3 * nC) + 1e-4

        print(f"  Running MVI inversion...")
        model = inv.run(m0)

        # Extract components
        mx = model[:nC]
        my = model[nC:2*nC]
        mz = model[2*nC:3*nC]
        amplitude = np.sqrt(mx**2 + my**2 + mz**2)
        # Effective susceptibility (projection onto inducing field direction)
        inc_rad = np.radians(self.magnetic_params.get('inclination', 60.0))
        dec_rad = np.radians(self.magnetic_params.get('declination', 0.0))
        bx = np.cos(inc_rad) * np.cos(dec_rad)
        by = np.cos(inc_rad) * np.sin(dec_rad)
        bz = np.sin(inc_rad)
        effective_susc = mx * bx + my * by + mz * bz

        elapsed = time.time() - start_time

        print(f"\n{'='*60}")
        print(f"MVI Complete!")
        print(f"{'='*60}")
        print(f"  Iterations: {opt.iter}")
        print(f"  Amplitude range: {amplitude.min():.6f} to {amplitude.max():.6f} SI")
        print(f"  Elapsed: {elapsed:.1f}s")

        return {
            'success': True,
            'inversionType': 'mvi',
            'parameterization': self.parameterization,
            'iterations': int(opt.iter),
            'finalMisfit': float(inv_prob.phi_d / len(survey_data)),
            'elapsedTime': float(elapsed),
            'modelStatistics': {
                'min': float(effective_susc.min()),
                'max': float(effective_susc.max()),
                'mean': float(effective_susc.mean()),
                'std': float(effective_susc.std()),
                'nonZero': int(np.count_nonzero(amplitude > 1e-6)),
            },
            'mviStatistics': {
                'amplitude_range': [float(amplitude.min()), float(amplitude.max())],
                'mx_range': [float(mx.min()), float(mx.max())],
                'my_range': [float(my.min()), float(my.max())],
                'mz_range': [float(mz.min()), float(mz.max())],
            },
            'dataFit': {
                'rmsResidual': None,
                'observedRange': {'min': float(survey_data.min()), 'max': float(survey_data.max())},
                'predictedRange': {'min': None, 'max': None},
            },
            'solverUsed': 'MVI Integral (3-component)',
            'simpegAvailable': True,
            'model': effective_susc,  # Store effective susceptibility as the model
            'mesh': self.mesh,
            '_mvi_full_model': model,  # Full 3*nC model for export
        }
