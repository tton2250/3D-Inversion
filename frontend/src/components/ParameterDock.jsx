import { Settings } from 'lucide-react'
import { useAppStore } from '../store/appStore'

export default function ParameterDock() {
  const { currentPhase, meshParams, inversionParams, updateMeshParams, updateInversionParams } = useAppStore()
  
  return (
    <div className="flex flex-col h-full">
      <div className="p-3 border-b border-slate-700 flex items-center gap-2">
        <Settings className="w-4 h-4 text-slate-400" />
        <h2 className="text-sm font-semibold text-slate-200">Parameters</h2>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4">
        {currentPhase === 'mesh' && (
          <MeshParameters params={meshParams} onChange={updateMeshParams} />
        )}
        
        {currentPhase === 'inversion' && (
          <InversionParameters params={inversionParams} onChange={updateInversionParams} />
        )}
        
        {!['mesh', 'inversion'].includes(currentPhase) && (
          <div className="text-center text-slate-500 mt-8">
            <p className="text-sm">No parameters for current phase</p>
          </div>
        )}
      </div>
    </div>
  )
}

function MeshParameters({ params, onChange }) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-slate-300 mb-3">Mesh Generation</h3>
      
      <div>
        <label className="block text-xs text-slate-400 mb-1">Depth Extent (m)</label>
        <input
          type="number"
          value={params.depthExtent}
          onChange={(e) => onChange({ depthExtent: parseFloat(e.target.value) })}
          className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-sm text-slate-200 focus:outline-none focus:border-blue-500"
        />
      </div>
      
      <div>
        <label className="block text-xs text-slate-400 mb-1">Depth Expansion Factor</label>
        <input
          type="number"
          step="0.1"
          value={params.depthExpansion}
          onChange={(e) => onChange({ depthExpansion: parseFloat(e.target.value) })}
          className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-sm text-slate-200 focus:outline-none focus:border-blue-500"
        />
      </div>
      
      <button className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm font-medium transition-colors">
        Generate Mesh
      </button>
    </div>
  )
}

function InversionParameters({ params, onChange }) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-slate-300 mb-3">Inversion Settings</h3>
      
      <div>
        <label className="block text-xs text-slate-400 mb-1">Mode</label>
        <select
          value={params.mode}
          onChange={(e) => onChange({ mode: e.target.value })}
          className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-sm text-slate-200 focus:outline-none focus:border-blue-500"
        >
          <option value="unconstrained">Unconstrained</option>
          <option value="soft">Soft Constraints</option>
          <option value="hard">Hard Constraints</option>
        </select>
      </div>
      
      <div>
        <label className="block text-xs text-slate-400 mb-1">Regularization</label>
        <select
          value={params.regularization}
          onChange={(e) => onChange({ regularization: e.target.value })}
          className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-sm text-slate-200 focus:outline-none focus:border-blue-500"
        >
          <option value="smooth">Smooth</option>
          <option value="compact">Compact</option>
          <option value="sparse">Sparse</option>
        </select>
      </div>
      
      <div>
        <label className="block text-xs text-slate-400 mb-1">Max Iterations</label>
        <input
          type="number"
          value={params.maxIterations}
          onChange={(e) => onChange({ maxIterations: parseInt(e.target.value) })}
          className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-sm text-slate-200 focus:outline-none focus:border-blue-500"
        />
      </div>
      
      <div>
        <label className="block text-xs text-slate-400 mb-1">Target Misfit (Chi-squared)</label>
        <input
          type="number"
          step="0.1"
          value={params.targetMisfit}
          onChange={(e) => onChange({ targetMisfit: parseFloat(e.target.value) })}
          className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-sm text-slate-200 focus:outline-none focus:border-blue-500"
        />
      </div>
      
      <button className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm font-medium transition-colors">
        Run Inversion
      </button>
    </div>
  )
}
