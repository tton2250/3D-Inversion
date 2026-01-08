import { X } from 'lucide-react'
import { useState } from 'react'
import { useAppStore } from '../store/appStore'

export default function WizardModal({ onClose }) {
  const [step, setStep] = useState(1)
  const { setCurrentPhase } = useAppStore()
  
  const steps = [
    { id: 1, title: 'Data Import & Validation', phase: 'import' },
    { id: 2, title: 'RTP Transformation & Gradient', phase: 'rtp' },
    { id: 3, title: 'Mesh Generation', phase: 'mesh' },
    { id: 4, title: 'Constraint Definition', phase: 'constraints' },
    { id: 5, title: 'Inversion Execution', phase: 'inversion' },
    { id: 6, title: 'Results Visualization & Export', phase: 'visualization' },
  ]
  
  const currentStep = steps.find(s => s.id === step)
  
  const handleNext = () => {
    if (step < steps.length) {
      setStep(step + 1)
    } else {
      onClose()
    }
  }
  
  const handleSkipTo = (targetStep) => {
    setCurrentPhase(steps[targetStep - 1].phase)
    setStep(targetStep)
  }
  
  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50">
      <div className="bg-slate-800 rounded-lg shadow-2xl w-full max-w-3xl max-h-[80vh] flex flex-col border border-slate-700">
        {/* Header */}
        <div className="p-6 border-b border-slate-700 flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-white">Workflow Wizard</h2>
            <p className="text-sm text-slate-400 mt-1">Step {step} of {steps.length}</p>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-slate-700 rounded transition-colors"
          >
            <X className="w-5 h-5 text-slate-400" />
          </button>
        </div>
        
        {/* Progress Steps */}
        <div className="p-6 border-b border-slate-700">
          <div className="flex items-center justify-between">
            {steps.map((s, idx) => (
              <div key={s.id} className="flex items-center">
                <button
                  onClick={() => handleSkipTo(s.id)}
                  className={`w-10 h-10 rounded-full flex items-center justify-center font-semibold transition-colors ${
                    step === s.id
                      ? 'bg-blue-600 text-white'
                      : step > s.id
                      ? 'bg-green-600 text-white'
                      : 'bg-slate-700 text-slate-400'
                  }`}
                >
                  {step > s.id ? '✓' : s.id}
                </button>
                {idx < steps.length - 1 && (
                  <div className={`w-12 h-1 mx-2 ${
                    step > s.id ? 'bg-green-600' : 'bg-slate-700'
                  }`} />
                )}
              </div>
            ))}
          </div>
        </div>
        
        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          <h3 className="text-lg font-semibold text-white mb-4">{currentStep.title}</h3>
          
          <div className="text-slate-300 space-y-4">
            {getStepContent(step)}
          </div>
        </div>
        
        {/* Footer */}
        <div className="p-6 border-t border-slate-700 flex justify-between">
          <button
            onClick={() => setStep(Math.max(1, step - 1))}
            disabled={step === 1}
            className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Previous
          </button>
          <button
            onClick={handleNext}
            className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded font-medium transition-colors"
          >
            {step === steps.length ? 'Finish' : 'Next'}
          </button>
        </div>
      </div>
    </div>
  )
}

function getStepContent(step) {
  const content = {
    1: (
      <>
        <p>Import your magnetic survey data and optional DEM for topography.</p>
        <ul className="list-disc list-inside space-y-2 text-sm">
          <li>Supported formats: Geosoft Grid (.GRD, .GXF), ER Mapper (.ERS), CSV/XYZ, GeoTIFF</li>
          <li>Data will be validated for coordinate system, range, and null values</li>
          <li>Grid extent and cell size will be automatically calculated</li>
        </ul>
      </>
    ),
    2: (
      <>
        <p>Apply Reduction to Pole (RTP) transformation and calculate horizontal gradients.</p>
        <ul className="list-disc list-inside space-y-2 text-sm">
          <li>RTP centers anomalies over their sources</li>
          <li>Horizontal gradient highlights geological contacts</li>
          <li>Both X and Y gradients are computed</li>
        </ul>
      </>
    ),
    3: (
      <>
        <p>Generate a 3D octree mesh for inversion calculations.</p>
        <ul className="list-disc list-inside space-y-2 text-sm">
          <li>Horizontal extent auto-calculated with 20% buffer</li>
          <li>Depth extent typically 2x survey width</li>
          <li>Surface cells match input grid resolution</li>
          <li>Cells expand with depth for efficiency</li>
        </ul>
      </>
    ),
    4: (
      <>
        <p>Define geological constraints to improve inversion accuracy.</p>
        <ul className="list-disc list-inside space-y-2 text-sm">
          <li>Point constraints: Known susceptibility values from samples</li>
          <li>Polygon constraints: Expected ranges for geological units</li>
          <li>Reference models: Import prior inversion results</li>
        </ul>
      </>
    ),
    5: (
      <>
        <p>Run the 3D magnetic inversion to recover subsurface susceptibility.</p>
        <ul className="list-disc list-inside space-y-2 text-sm">
          <li>Choose inversion mode (unconstrained, soft, or hard constraints)</li>
          <li>Select regularization style (smooth, compact, sparse)</li>
          <li>Monitor convergence in real-time</li>
          <li>Results can be paused/resumed</li>
        </ul>
      </>
    ),
    6: (
      <>
        <p>Visualize and export your inversion results.</p>
        <ul className="list-disc list-inside space-y-2 text-sm">
          <li>Interactive 3D visualization with iso-surfaces</li>
          <li>Cross-section slicing in X, Y, Z planes</li>
          <li>Export to VTK, UBC-GIF, Geosoft formats</li>
          <li>Generate presentation-ready figures</li>
        </ul>
      </>
    ),
  }
  
  return content[step] || <p>Content for step {step}</p>
}
