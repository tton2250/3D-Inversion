import { useAppStore } from '../store/appStore'
import useWorkflowActions from '../hooks/useWorkflowActions'
import CollapsibleSection from './ui/CollapsibleSection'
import QualityGauge from './ui/QualityGauge'
import { ButtonPrimary, ButtonSecondary, Input, Select, Label, Spinner, Toggle } from './ui/index'
import { BarChart3, Shield, Box, Play, Download, AlertCircle, Info, CheckCircle, Layers, Split, Cpu } from 'lucide-react'

export default function PropertiesPanel() {
  const { surveyData, qualityReport, mesh, inversionResult, separationResult } = useAppStore()
  const wf = useWorkflowActions()

  if (!surveyData) {
    return (
      <div className="h-full flex flex-col items-center justify-center p-6 text-center">
        <div className="w-12 h-12 rounded-full bg-slate-700/50 flex items-center justify-center mb-3">
          <BarChart3 className="w-6 h-6 text-slate-500" />
        </div>
        <p className="text-sm text-slate-400">Import data to view properties</p>
      </div>
    )
  }

  return (
    <div className="h-full overflow-y-auto scrollbar-thin">
      {/* Quality Gauge */}
      {qualityReport && (
        <div className="px-4 pt-4 pb-2 flex justify-center border-b border-slate-700/50">
          <QualityGauge score={qualityReport.quality_score} />
        </div>
      )}

      {/* Data Summary */}
      <CollapsibleSection title="Data Summary" icon={BarChart3} defaultOpen>
        <div className="grid grid-cols-2 gap-2 mb-3">
          <StatMini label="Min" value={`${surveyData.statistics.min.toFixed(1)} nT`} />
          <StatMini label="Max" value={`${surveyData.statistics.max.toFixed(1)} nT`} />
          <StatMini label="Mean" value={`${surveyData.statistics.mean.toFixed(1)} nT`} />
          <StatMini label="Std Dev" value={`${surveyData.statistics.std.toFixed(1)} nT`} />
        </div>
        <div className="space-y-1 text-xs">
          <InfoRow label="File" value={surveyData.fileName} />
          <InfoRow label="Grid" value={`${surveyData.shape.rows} x ${surveyData.shape.cols} (${surveyData.shape.totalCells.toLocaleString()} cells)`} />
          <InfoRow label="Cell Size" value={`${surveyData.cellSize.dx.toFixed(1)} x ${surveyData.cellSize.dy.toFixed(1)} m`} />
          <InfoRow label="Coords" value={surveyData.coordinateSystem.name} />
        </div>
        <div className="mt-2 p-2 bg-slate-800/80 rounded text-xs space-y-0.5">
          <div className="text-slate-500 font-medium mb-1">Bounds</div>
          <div className="flex justify-between">
            <span className="text-slate-500">W:</span>
            <span className="text-slate-300">{surveyData.bounds.minX.toFixed(1)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">E:</span>
            <span className="text-slate-300">{surveyData.bounds.maxX.toFixed(1)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">S:</span>
            <span className="text-slate-300">{surveyData.bounds.minY.toFixed(1)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">N:</span>
            <span className="text-slate-300">{surveyData.bounds.maxY.toFixed(1)}</span>
          </div>
        </div>
      </CollapsibleSection>

      {/* Quality Details */}
      {qualityReport && (
        <CollapsibleSection title="Quality Details" icon={Shield} badge={`${qualityReport.quality_score}%`}>
          <div className="mb-2">
            <div className="flex justify-between text-xs text-slate-400 mb-1">
              <span>Completeness</span>
              <span>{qualityReport.completeness_percent}%</span>
            </div>
            <div className="w-full bg-slate-700 rounded-full h-1.5">
              <div className="bg-blue-500 h-1.5 rounded-full transition-all" style={{ width: `${qualityReport.completeness_percent}%` }} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-1.5 text-xs mb-2">
            <div className="text-slate-400">Total: <span className="text-slate-300">{qualityReport.total_cells?.toLocaleString()}</span></div>
            <div className="text-slate-400">Valid: <span className="text-slate-300">{qualityReport.valid_cells?.toLocaleString()}</span></div>
            <div className="text-slate-400">Outliers: <span className="text-slate-300">{qualityReport.outliers_detected}</span></div>
            <div className="text-slate-400">Fixed: <span className="text-slate-300">{qualityReport.outliers_interpolated}</span></div>
          </div>
          {qualityReport.reprojected && (
            <div className="text-xs text-blue-400 mb-1">Reprojected to {qualityReport.target_crs}</div>
          )}
          {qualityReport.igrf_removed && (
            <div className="text-xs text-blue-400 mb-1">IGRF-13 regional field removed</div>
          )}
          {qualityReport.warnings?.length > 0 && (
            <div className="space-y-1 mt-2">
              {qualityReport.warnings.map((w, i) => (
                <div key={i} className="text-xs text-yellow-400 flex items-start gap-1.5">
                  <AlertCircle className="w-3 h-3 mt-0.5 flex-shrink-0" />
                  {w}
                </div>
              ))}
            </div>
          )}
          {qualityReport.info?.length > 0 && (
            <div className="space-y-1 mt-1">
              {qualityReport.info.map((msg, i) => (
                <div key={i} className="text-xs text-slate-500 flex items-start gap-1.5">
                  <Info className="w-3 h-3 mt-0.5 flex-shrink-0" />
                  {msg}
                </div>
              ))}
            </div>
          )}
        </CollapsibleSection>
      )}

      {/* Regional Separation */}
      <CollapsibleSection title="Regional Separation" icon={Split} defaultOpen={!separationResult && !!surveyData} badge={separationResult ? 'Done' : null}>
        {separationResult && !separationResult.skipped ? (
          <div className="space-y-2 animate-fadeIn">
            <div className="flex items-center gap-2 mb-2">
              <CheckCircle className="w-4 h-4 text-green-400" />
              <span className="text-xs font-medium text-green-400">Separation Complete</span>
            </div>
            <div className="grid grid-cols-2 gap-1.5 text-xs">
              <div className="text-slate-400">Method: <span className="text-slate-300">{separationResult.info?.method}</span></div>
              {separationResult.info?.order && <div className="text-slate-400">Order: <span className="text-slate-300">{separationResult.info.order}</span></div>}
            </div>
            {separationResult.info?.residual_range && (
              <div className="text-xs text-slate-500">
                Residual: {separationResult.info.residual_range[0].toFixed(1)} to {separationResult.info.residual_range[1].toFixed(1)} nT
              </div>
            )}
          </div>
        ) : separationResult?.skipped ? (
          <div className="text-xs text-slate-500 py-2">Skipped (mean-subtraction fallback)</div>
        ) : (
          <div className="space-y-3">
            <div>
              <Label>Method</Label>
              <Select
                value={wf.separationParams.method}
                onChange={(e) => wf.setSeparationParams({ ...wf.separationParams, method: e.target.value })}
              >
                <option value="polynomial">Polynomial</option>
                <option value="bandpass">Bandpass Filter</option>
                <option value="equivalent_source">Equivalent Source</option>
              </Select>
            </div>
            {wf.separationParams.method === 'polynomial' && (
              <div>
                <Label>Polynomial Order</Label>
                <Select
                  value={wf.separationParams.polynomial_order}
                  onChange={(e) => wf.setSeparationParams({ ...wf.separationParams, polynomial_order: parseInt(e.target.value) })}
                >
                  {[1,2,3,4,5,6].map(n => <option key={n} value={n}>Order {n}</option>)}
                </Select>
              </div>
            )}
            {wf.separationParams.method === 'bandpass' && (
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <Label>Low Cutoff (km)</Label>
                  <Input
                    type="number" step="1" min="1"
                    value={wf.separationParams.low_cutoff_km}
                    onChange={(e) => wf.setSeparationParams({ ...wf.separationParams, low_cutoff_km: parseFloat(e.target.value) })}
                  />
                </div>
                <div>
                  <Label>High Cutoff (km)</Label>
                  <Input
                    type="number" step="10" min="10"
                    value={wf.separationParams.high_cutoff_km}
                    onChange={(e) => wf.setSeparationParams({ ...wf.separationParams, high_cutoff_km: parseFloat(e.target.value) })}
                  />
                </div>
              </div>
            )}
            {wf.separationParams.method === 'equivalent_source' && (
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <Label>Regional Depth (m)</Label>
                  <Input
                    type="number" step="500" min="500"
                    value={wf.separationParams.depth_regional}
                    onChange={(e) => wf.setSeparationParams({ ...wf.separationParams, depth_regional: parseFloat(e.target.value) })}
                  />
                </div>
                <div>
                  <Label>Residual Depth (m)</Label>
                  <Input
                    type="number" step="100" min="100"
                    value={wf.separationParams.depth_residual}
                    onChange={(e) => wf.setSeparationParams({ ...wf.separationParams, depth_residual: parseFloat(e.target.value) })}
                  />
                </div>
              </div>
            )}
            <div className="flex gap-2">
              <ButtonPrimary
                onClick={wf.handleRunSeparation}
                disabled={wf.separationProcessing}
                className="flex-1 bg-teal-600 hover:bg-teal-700"
              >
                {wf.separationProcessing ? <><Spinner size="sm" className="border-white border-t-transparent" /> Separating...</> : 'Separate'}
              </ButtonPrimary>
              <ButtonSecondary onClick={wf.handleSkipSeparation} className="text-xs">
                Skip
              </ButtonSecondary>
            </div>
          </div>
        )}
      </CollapsibleSection>

      {/* 3D Mesh */}
      <CollapsibleSection title="3D Mesh" icon={Box} defaultOpen={!mesh} badge={mesh ? 'Done' : null}>
        {mesh ? (
          <div className="space-y-2 animate-fadeIn">
            <div className="flex items-center gap-2 mb-2">
              <CheckCircle className="w-4 h-4 text-green-400" />
              <span className="text-xs font-medium text-green-400">Mesh Generated</span>
            </div>
            <div className="grid grid-cols-2 gap-1.5 text-xs">
              <div className="text-slate-400">Cells: <span className="text-slate-300">{mesh.nCells?.toLocaleString()}</span></div>
              <div className="text-slate-400">Memory: <span className="text-slate-300">{mesh.memory}</span></div>
              <div className="text-slate-400">Shape: <span className="text-slate-300">{mesh.shape?.nx} x {mesh.shape?.ny} x {mesh.shape?.nz}</span></div>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            <div>
              <Label>Mesh Type</Label>
              <Select
                value={wf.meshParams.meshType}
                onChange={(e) => wf.setMeshParams({ ...wf.meshParams, meshType: e.target.value })}
              >
                <option value="octree">OcTree (Recommended)</option>
                <option value="tensor">Tensor</option>
              </Select>
              <p className="text-[10px] text-slate-500 mt-0.5">
                {wf.meshParams.meshType === 'octree' ? 'Adaptive mesh, 10-100x fewer cells' : 'Regular grid, larger cell count'}
              </p>
            </div>
            <div>
              <Label>Cell Size Factor</Label>
              <Input
                type="number"
                value={wf.meshParams.cellSizeFactor}
                onChange={(e) => wf.setMeshParams({ ...wf.meshParams, cellSizeFactor: parseFloat(e.target.value) })}
                step="0.5" min="1" max="10"
              />
              <p className="text-[10px] text-slate-500 mt-0.5">Mesh cells {wf.meshParams.cellSizeFactor}x larger than survey</p>
            </div>
            <div>
              <Label>Core Depth (m)</Label>
              <Input
                type="number"
                value={wf.meshParams.coreDepth}
                onChange={(e) => wf.setMeshParams({ ...wf.meshParams, coreDepth: parseFloat(e.target.value) })}
                step="100" min="100" max="5000"
              />
            </div>
            {wf.meshParams.meshType === 'octree' && (
              <div>
                <Label>Max Refinement Level</Label>
                <Select
                  value={wf.meshParams.maxRefinementLevel}
                  onChange={(e) => wf.setMeshParams({ ...wf.meshParams, maxRefinementLevel: parseInt(e.target.value) })}
                >
                  <option value="2">2 (Coarse)</option>
                  <option value="3">3 (Medium)</option>
                  <option value="4">4 (Fine)</option>
                  <option value="5">5 (Very Fine)</option>
                </Select>
              </div>
            )}
            {wf.meshParams.meshType === 'tensor' && (
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <Label>Padding Cells</Label>
                  <Input
                    type="number"
                    value={wf.meshParams.paddingCells}
                    onChange={(e) => wf.setMeshParams({ ...wf.meshParams, paddingCells: parseInt(e.target.value) })}
                    min="0" max="10"
                  />
                </div>
                <div>
                  <Label>Pad Factor</Label>
                  <Input
                    type="number"
                    value={wf.meshParams.paddingFactor}
                    onChange={(e) => wf.setMeshParams({ ...wf.meshParams, paddingFactor: parseFloat(e.target.value) })}
                    step="0.1" min="1.0" max="2.0"
                  />
                </div>
              </div>
            )}
            <ButtonPrimary
              onClick={wf.handleGenerateMesh}
              disabled={wf.meshProcessing}
              className="w-full bg-purple-600 hover:bg-purple-700"
            >
              {wf.meshProcessing ? <><Spinner size="sm" className="border-white border-t-transparent" /> Generating...</> : 'Generate Mesh'}
            </ButtonPrimary>
          </div>
        )}
      </CollapsibleSection>

      {/* Inversion */}
      <CollapsibleSection title="Inversion" icon={Play} defaultOpen={!!mesh && !inversionResult} badge={inversionResult ? 'Done' : null}>
        {inversionResult ? (
          <div className="space-y-2 animate-fadeIn">
            <div className="flex items-center gap-2 mb-2">
              <CheckCircle className="w-4 h-4 text-green-400" />
              <span className="text-xs font-medium text-green-400">Inversion Complete</span>
            </div>
            <div className="grid grid-cols-2 gap-1.5 text-xs">
              <div className="text-slate-400">Iterations: <span className="text-slate-300">{inversionResult.iterations}</span></div>
              <div className="text-slate-400">Misfit: <span className="text-slate-300">{inversionResult.finalMisfit?.toFixed(4) || 'N/A'}</span></div>
              <div className="text-slate-400">Min SI: <span className="text-slate-300">{inversionResult.modelStatistics?.min.toFixed(6)}</span></div>
              <div className="text-slate-400">Max SI: <span className="text-slate-300">{inversionResult.modelStatistics?.max.toFixed(6)}</span></div>
            </div>
            {inversionResult.elapsedTime && (
              <div className="text-xs text-slate-500">Completed in {inversionResult.elapsedTime.toFixed(1)}s</div>
            )}
          </div>
        ) : !mesh ? (
          <div className="text-center py-4">
            <p className="text-xs text-slate-500">Generate a mesh first</p>
          </div>
        ) : (
          <div className="space-y-3">
            {/* Inversion Type */}
            <div>
              <Label>Inversion Type</Label>
              <Select
                value={wf.inversionParams.inversionType}
                onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, inversionType: e.target.value })}
              >
                <option value="scalar">Scalar Susceptibility</option>
                <option value="mvi">MVI (Vector Magnetization)</option>
                <option value="amplitude">Amplitude Inversion</option>
              </Select>
              {wf.inversionParams.inversionType === 'mvi' && (
                <div className="mt-2">
                  <Label>MVI Parameterization</Label>
                  <Select
                    value={wf.inversionParams.mviParameterization}
                    onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, mviParameterization: e.target.value })}
                  >
                    <option value="cartesian">Cartesian (Mx, My, Mz)</option>
                    <option value="spherical">Spherical (Amp, Inc, Dec)</option>
                  </Select>
                  <p className="text-[10px] text-blue-400 mt-1">Recovers 3-component magnetization vector per cell</p>
                </div>
              )}
              {wf.inversionParams.inversionType === 'amplitude' && (
                <p className="text-[10px] text-amber-400 mt-1">Two-stage: runs MVI internally then amplitude inversion (~2x runtime)</p>
              )}
            </div>

            {/* Regularization Type */}
            <div>
              <Label>Regularization</Label>
              <Select
                value={wf.inversionParams.regularizationType}
                onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, regularizationType: e.target.value })}
              >
                <option value="l2">Smooth L2</option>
                <option value="sparse">Sparse IRLS</option>
              </Select>
            </div>
            {wf.inversionParams.regularizationType === 'sparse' && (
              <div className="space-y-2 p-2 bg-slate-800/60 rounded">
                <div className="text-[10px] text-slate-500 font-medium">IRLS Norm Selection</div>
                <div className="grid grid-cols-4 gap-1">
                  {['Smallness', 'X', 'Y', 'Z'].map((label, i) => (
                    <div key={label}>
                      <div className="text-[10px] text-slate-500 text-center">{label}</div>
                      <Select
                        value={wf.inversionParams.sparse_norms[i]}
                        onChange={(e) => {
                          const norms = [...wf.inversionParams.sparse_norms]
                          norms[i] = parseFloat(e.target.value)
                          wf.setInversionParams({ ...wf.inversionParams, sparse_norms: norms })
                        }}
                      >
                        <option value="0">L0</option>
                        <option value="1">L1</option>
                        <option value="2">L2</option>
                      </Select>
                    </div>
                  ))}
                </div>
                <div>
                  <Label>Max IRLS Iterations</Label>
                  <Input
                    type="number"
                    value={wf.inversionParams.max_irls_iterations}
                    onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, max_irls_iterations: parseInt(e.target.value) })}
                    min="5" max="50"
                  />
                </div>
              </div>
            )}

            <div className="grid grid-cols-2 gap-2">
              <div>
                <Label>Max Iterations</Label>
                <Input
                  type="number"
                  value={wf.inversionParams.maxIterations}
                  onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, maxIterations: parseInt(e.target.value) })}
                  min="5" max="100"
                />
              </div>
              <div>
                <Label>Target Misfit</Label>
                <Input
                  type="number"
                  value={wf.inversionParams.targetMisfit}
                  onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, targetMisfit: parseFloat(e.target.value) })}
                  step="0.1" min="0.1" max="5.0"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <Label>Uncertainty (nT)</Label>
                <Input
                  type="number"
                  value={wf.inversionParams.dataUncertainty}
                  onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, dataUncertainty: parseFloat(e.target.value) })}
                  step="1" min="1" max="50"
                />
              </div>
              <div>
                <Label>Smoothness (alpha_s)</Label>
                <Select
                  value={wf.inversionParams.alpha_s}
                  onChange={(e) => wf.setInversionParams({ ...wf.inversionParams, alpha_s: parseFloat(e.target.value) })}
                >
                  <option value="1e-2">Strong (1e-2)</option>
                  <option value="1e-3">Medium (1e-3)</option>
                  <option value="1e-4">Weak (1e-4)</option>
                  <option value="1e-5">Very Weak (1e-5)</option>
                </Select>
              </div>
            </div>

            {/* Auto-tile notice */}
            {surveyData && surveyData.shape?.totalCells > wf.inversionParams.tileThreshold && wf.inversionParams.autoTile && (
              <div className="text-xs text-amber-300 p-2 bg-amber-900/20 rounded flex items-start gap-1.5">
                <Cpu className="w-3 h-3 mt-0.5 flex-shrink-0" />
                Large survey ({surveyData.shape.totalCells.toLocaleString()} cells) — auto-tiling enabled
              </div>
            )}

            {mesh && (
              <div className="text-xs text-slate-500 p-2 bg-slate-800/80 rounded">
                Mesh: {mesh.nCells?.toLocaleString()} cells ({mesh.meshType || 'tensor'}) | {mesh.memory}
              </div>
            )}
            <ButtonPrimary
              onClick={wf.handleRunInversion}
              disabled={wf.inversionProcessing}
              className="w-full bg-orange-600 hover:bg-orange-700"
            >
              {wf.inversionProcessing ? <><Spinner size="sm" className="border-white border-t-transparent" /> Running...</> : 'Run Inversion'}
            </ButtonPrimary>
            {wf.inversionProcessing && (
              <p className="text-[10px] text-orange-300 text-center">Check console for progress updates</p>
            )}
          </div>
        )}
      </CollapsibleSection>

      {/* Export */}
      <CollapsibleSection title="Export" icon={Download} defaultOpen={!!inversionResult}>
        {inversionResult ? (
          <div className="space-y-2">
            <div className="grid grid-cols-2 gap-2">
              <ButtonSecondary onClick={() => wf.handleExportResults('vtk')} className="text-xs py-1.5">
                VTK
              </ButtonSecondary>
              <ButtonSecondary onClick={() => wf.handleExportResults('csv')} className="text-xs py-1.5">
                CSV
              </ButtonSecondary>
              <ButtonSecondary onClick={() => wf.handleExportResults('numpy')} className="text-xs py-1.5">
                NumPy
              </ButtonSecondary>
              <ButtonSecondary onClick={() => wf.handleExportResults('json')} className="text-xs py-1.5">
                JSON
              </ButtonSecondary>
            </div>
            <ButtonPrimary
              onClick={() => wf.handleExportResults('all')}
              className="w-full bg-emerald-600 hover:bg-emerald-700"
            >
              <Download className="w-4 h-4" />
              Export All (.zip)
            </ButtonPrimary>
          </div>
        ) : (
          <div className="text-center py-4">
            <p className="text-xs text-slate-500">Complete inversion to export results</p>
          </div>
        )}
      </CollapsibleSection>
    </div>
  )
}

function StatMini({ label, value }) {
  return (
    <div className="p-2 bg-slate-800/80 rounded">
      <div className="text-[10px] text-slate-500">{label}</div>
      <div className="text-sm font-semibold text-slate-200 mt-0.5">{value}</div>
    </div>
  )
}

function InfoRow({ label, value }) {
  return (
    <div className="flex justify-between gap-2">
      <span className="text-slate-500 flex-shrink-0">{label}</span>
      <span className="text-slate-300 text-right truncate">{value}</span>
    </div>
  )
}
