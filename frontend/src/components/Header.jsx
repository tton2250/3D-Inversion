import { Zap, Upload, Check, HelpCircle } from 'lucide-react'
import { useAppStore } from '../store/appStore'
import useWorkflowActions from '../hooks/useWorkflowActions'

const STEPS = [
  { key: 'import', label: 'Import' },
  { key: 'crop', label: 'Crop' },
  { key: 'separate', label: 'Separate' },
  { key: 'mesh', label: 'Mesh' },
  { key: 'invert', label: 'Invert' },
  { key: 'export', label: 'Export' },
]

function getStepStatus(stepKey, store) {
  switch (stepKey) {
    case 'import': return store.surveyData ? 'completed' : 'upcoming'
    case 'crop': return store.surveyData ? 'completed' : 'upcoming'
    case 'separate': return store.separationResult ? 'completed' : store.surveyData ? 'active' : 'upcoming'
    case 'mesh': return store.mesh ? 'completed' : store.surveyData ? 'active' : 'upcoming'
    case 'invert': return store.inversionResult ? 'completed' : store.mesh ? 'active' : 'upcoming'
    case 'export': return store.hasExported ? 'completed' : store.inversionResult ? 'active' : 'upcoming'
    default: return 'upcoming'
  }
}

export default function Header() {
  const store = useAppStore()
  const { fileInputRef, handleFileInputChange } = useWorkflowActions()

  return (
    <div className="h-14 bg-slate-800 border-b border-slate-700 flex items-center justify-between px-4 flex-shrink-0">
      {/* Logo */}
      <div className="flex items-center gap-3 flex-shrink-0">
        <div className="flex items-center gap-2">
          <Zap className="w-5 h-5 text-blue-500" />
          <span className="text-lg font-bold text-white tracking-tight">GeoInvert Pro</span>
        </div>
        <span className="text-slate-600">|</span>
        <span className="text-slate-400 text-sm truncate max-w-[120px]">{store.projectName}</span>
      </div>

      {/* Workflow Stepper */}
      <div className="flex items-center gap-1 mx-4">
        {STEPS.map((step, i) => {
          const status = getStepStatus(step.key, store)
          return (
            <div key={step.key} className="flex items-center">
              {i > 0 && (
                <div className={`w-6 h-px mx-0.5 ${
                  status === 'upcoming' ? 'bg-slate-600' : 'bg-green-500'
                }`} />
              )}
              <button
                onClick={() => store.setCurrentPhase(step.key)}
                className="flex items-center gap-1.5 group"
              >
                <StepCircle status={status} number={i + 1} />
                <span className={`text-xs font-medium hidden lg:inline ${
                  status === 'completed' ? 'text-green-400' :
                  status === 'active' ? 'text-blue-400' :
                  'text-slate-500'
                }`}>
                  {step.label}
                </span>
              </button>
            </div>
          )
        })}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2 flex-shrink-0">
        <input
          ref={fileInputRef}
          type="file"
          accept=".grd,.tif,.tiff"
          onChange={handleFileInputChange}
          className="hidden"
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-md text-xs font-medium transition-colors active:scale-[0.98]"
        >
          <Upload className="w-3.5 h-3.5" />
          Import
        </button>
        <button
          className="p-2 hover:bg-slate-700 rounded-md transition-colors"
          title="Help"
        >
          <HelpCircle className="w-4 h-4 text-slate-400" />
        </button>
      </div>
    </div>
  )
}

function StepCircle({ status, number }) {
  if (status === 'completed') {
    return (
      <div className="w-6 h-6 rounded-full bg-green-600 flex items-center justify-center">
        <Check className="w-3.5 h-3.5 text-white" />
      </div>
    )
  }
  if (status === 'active') {
    return (
      <div className="w-6 h-6 rounded-full bg-blue-600 flex items-center justify-center animate-pulseRing">
        <span className="text-[10px] font-bold text-white">{number}</span>
      </div>
    )
  }
  return (
    <div className="w-6 h-6 rounded-full bg-slate-700 flex items-center justify-center">
      <span className="text-[10px] font-bold text-slate-500">{number}</span>
    </div>
  )
}
