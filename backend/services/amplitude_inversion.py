"""
Amplitude Inversion for Magnetic Data
Two-stage approach: (1) Run MVI to get initial vectors, (2) Invert for amplitude
using is_amplitude_data=True and amplitude-specific regularization.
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


class AmplitudeInversion:
    """
    Amplitude inversion: recovers magnetization amplitude without assuming direction.
    Stage 1: Run MVI to get initial magnetization vectors.
    Stage 2: Use amplitude data + specialized regularization.
    """

    def __init__(
        self,
        mesh: BaseMesh,
        survey_data: np.ndarray,
        survey_bounds: Dict,
        magnetic_params: Dict,
        mvi_model: Optional[np.ndarray] = None,
    ):
        self.mesh = mesh
        self.survey_data_raw = survey_data
        self.survey_bounds = survey_bounds
        self.magnetic_params = magnetic_params
        self.mvi_model = mvi_model  # Pre-computed MVI result (optional)

    def run(self, constraints_params: Dict, inversion_params: Dict) -> Dict:
        """Run amplitude inversion. If no pre-computed MVI, runs MVI first."""
        if not SIMPEG_AVAILABLE:
            raise RuntimeError("SimPEG is required for amplitude inversion.")

        start_time = time.time()
        nC = self.mesh.nC

        print(f"\n{'='*60}")
        print(f"Starting Amplitude Inversion (2-stage)")
        print(f"{'='*60}")

        # Stage 1: Get MVI model
        if self.mvi_model is None:
            print(f"\n  Stage 1/2: Running MVI to get initial vectors...")
            from .mvi_inversion import MVIInversion
            mvi = MVIInversion(
                mesh=self.mesh,
                survey_data=self.survey_data_raw,
                survey_bounds=self.survey_bounds,
                magnetic_params=self.magnetic_params,
                parameterization='cartesian',
            )
            mvi_result = mvi.run(constraints_params, inversion_params)
            self.mvi_model = mvi_result.get('_mvi_full_model')
            if self.mvi_model is None:
                raise RuntimeError("MVI stage failed to produce a model")
            print(f"  Stage 1 complete: MVI model obtained")
        else:
            print(f"  Using pre-computed MVI model")

        # Extract amplitude from MVI model
        mx = self.mvi_model[:nC]
        my = self.mvi_model[nC:2*nC]
        mz = self.mvi_model[2*nC:3*nC]
        mvi_amplitude = np.sqrt(mx**2 + my**2 + mz**2)

        print(f"\n  Stage 2/2: Running amplitude inversion...")
        print(f"  MVI amplitude range: {mvi_amplitude.min():.6f} to {mvi_amplitude.max():.6f} SI")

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

        # Downsample
        max_obs = inversion_params.get('maxObservations', 50000)
        if len(survey_data) > max_obs:
            factor = int(np.ceil(len(survey_data) / max_obs))
            idx = np.arange(0, len(survey_data), factor)
            locations = locations[idx]
            survey_data = survey_data[idx]

        # Compute amplitude data from observed TMI
        # In practice, |TMI anomaly| approximates the amplitude
        amplitude_data = np.abs(survey_data)

        # Build survey for amplitude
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

        survey_obj = magnetics.survey.Survey(source_field)
        uncertainty = inversion_params.get('dataUncertainty', 5.0)
        data_obj = data.Data(
            survey_obj,
            dobs=amplitude_data,
            standard_deviation=uncertainty * np.ones(len(amplitude_data)),
        )

        # Amplitude simulation
        model_map = maps.IdentityMap(nP=nC)
        sim_kwargs = {
            'mesh': self.mesh,
            'survey': survey_obj,
            'chiMap': model_map,
            'store_sensitivities': 'ram',
        }

        # Try to use is_amplitude_data flag
        try:
            sim_kwargs['is_amplitude_data'] = True
            simulation = magnetics.Simulation3DIntegral(**sim_kwargs)
            print(f"  [OK] Amplitude simulation (is_amplitude_data=True)")
        except TypeError:
            # Fallback: standard simulation
            del sim_kwargs['is_amplitude_data']
            simulation = magnetics.Simulation3DIntegral(**sim_kwargs)
            print(f"  [OK] Amplitude simulation (standard fallback)")

        # Data misfit
        dmis = data_misfit.L2DataMisfit(data=data_obj, simulation=simulation)

        # Regularization with MVI amplitude as reference model
        reg_kwargs = {
            'mesh': self.mesh,
            'reference_model': mvi_amplitude,
            'alpha_s': inversion_params.get('alpha_s', 1e-4),
            'alpha_x': inversion_params.get('alpha_x', 1.0),
            'alpha_y': inversion_params.get('alpha_y', 1.0),
            'alpha_z': inversion_params.get('alpha_z', 1.0),
        }

        reg_type = inversion_params.get('regularizationType', 'l2')
        if reg_type == 'sparse':
            try:
                reg = regularization.Sparse(**reg_kwargs)
                reg.norms = inversion_params.get('sparse_norms', [1, 1, 1, 1])
            except Exception:
                reg = regularization.WeightedLeastSquares(**reg_kwargs)
        else:
            try:
                reg = regularization.WeightedLeastSquares(**reg_kwargs)
            except Exception:
                reg = regularization.Sparse(**reg_kwargs)

        # Bounds: amplitude >= 0
        max_susc = constraints_params.get('upperBound', 1.0)
        lower = np.zeros(nC)
        upper = np.full(nC, max_susc)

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

        inv = inversion.BaseInversion(
            inv_prob,
            directiveList=[starting_beta, beta_schedule, target],
        )

        # Starting model: use MVI amplitude
        m0 = mvi_amplitude.copy()
        m0 = np.clip(m0, lower + 1e-6, upper - 1e-6)

        print(f"  Running amplitude inversion...")
        model = inv.run(m0)

        elapsed = time.time() - start_time

        print(f"\n{'='*60}")
        print(f"Amplitude Inversion Complete!")
        print(f"{'='*60}")
        print(f"  Total time (both stages): {elapsed:.1f}s")
        print(f"  Amplitude range: {model.min():.6f} to {model.max():.6f} SI")

        return {
            'success': True,
            'inversionType': 'amplitude',
            'iterations': int(opt.iter),
            'finalMisfit': float(inv_prob.phi_d / len(amplitude_data)),
            'elapsedTime': float(elapsed),
            'modelStatistics': {
                'min': float(model.min()),
                'max': float(model.max()),
                'mean': float(model.mean()),
                'std': float(model.std()),
                'nonZero': int(np.count_nonzero(model > 1e-6)),
            },
            'dataFit': {
                'rmsResidual': None,
                'observedRange': {'min': float(amplitude_data.min()), 'max': float(amplitude_data.max())},
                'predictedRange': {'min': None, 'max': None},
            },
            'solverUsed': 'Amplitude inversion (2-stage with MVI)',
            'simpegAvailable': True,
            'model': model,
            'mesh': self.mesh,
        }
