import { Zap, Play, Save, FolderOpen, HelpCircle } from 'lucide-react'
import { useAppStore } from '../store/appStore'

export default function Header({ onShowWizard }) {
  const { projectName, currentPhase } = useAppStore()
  
  const phases = [
    { id: 'import', label: 'Import' },
    { id: 'rtp', label: 'RTP/Gradient' },
    { id: 'mesh', label: 'Mesh' },
    { id: 'constraints', label: 'Constraints' },
    { id: 'inversion', label: 'Inversion' },
    { id: 'visualization', label: 'Visualization' },
  ]
  
  return (
    <div className="h-14 bg-slate-800 border-b border-slate-700 flex items-center justify-between px-4">
      {/* Logo and Title */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <Zap className="w-6 h-6 text-blue-500" />
          <span className="text-xl font-bold text-white">GeoInvert Pro</span>
        </div>
        <span className="text-slate-400 text-sm">|</span>
        <span className="text-slate-300 text-sm">{projectName}</span>
      </div>
      
      {/* Workflow Phase Indicator */}
      <div className="flex items-center gap-2">
        {phases.map((phase) => (
          <div
            key={phase.id}
            className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
              currentPhase === phase.id
                ? 'bg-blue-600 text-white'
                : 'bg-slate-700 text-slate-400'
            }`}
          >
            {phase.label}
          </div>
        ))}
      </div>
      
      {/* Action Buttons */}
      <div className="flex items-center gap-2">
        <button
          onClick={onShowWizard}
          className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded flex items-center gap-2 text-sm transition-colors"
        >
          <Play className="w-4 h-4" />
          Workflow Wizard
        </button>
        <button className="p-2 hover:bg-slate-700 rounded transition-colors" title="Open Project">
          <FolderOpen className="w-5 h-5 text-slate-300" />
        </button>
        <button className="p-2 hover:bg-slate-700 rounded transition-colors" title="Save Project">
          <Save className="w-5 h-5 text-slate-300" />
        </button>
        <button className="p-2 hover:bg-slate-700 rounded transition-colors" title="Help">
          <HelpCircle className="w-5 h-5 text-slate-300" />
        </button>
      </div>
    </div>
  )
}
