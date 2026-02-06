import { ChevronRight, ChevronDown, FileText, Grid3x3, Box, Layers } from 'lucide-react'
import { useState } from 'react'
import { useAppStore } from '../store/appStore'

export default function ProjectNavigator() {
  const { surveyData, demData, mesh, constraints, inversionResult } = useAppStore()

  const [expanded, setExpanded] = useState({
    data: true,
    meshes: true,
    constraints: false,
    inversions: true,
  })

  const toggle = (key) => {
    setExpanded(prev => ({ ...prev, [key]: !prev[key] }))
  }

  return (
    <div className="flex flex-col h-full">
      <div className="p-3 border-b border-slate-700">
        <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Project Navigator</h2>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {/* Data Section */}
        <Section
          title="Data"
          icon={FileText}
          expanded={expanded.data}
          onToggle={() => toggle('data')}
        >
          {surveyData ? (
            <Item
              icon={FileText}
              label={surveyData.fileName}
              detail={`${surveyData.shape.rows} x ${surveyData.shape.cols}`}
              status="loaded"
            />
          ) : (
            <EmptyItem label="No survey data" />
          )}
          {demData && (
            <Item
              icon={Layers}
              label={demData.fileName}
              status="loaded"
            />
          )}
        </Section>

        {/* Meshes Section */}
        <Section
          title="Meshes"
          icon={Grid3x3}
          expanded={expanded.meshes}
          onToggle={() => toggle('meshes')}
        >
          {mesh && mesh.nCells ? (
            <Item
              icon={Grid3x3}
              label={`${mesh.meshType === 'octree' ? 'OcTree' : 'Tensor'} Mesh`}
              detail={`${mesh.nCells.toLocaleString()} cells | ${mesh.memory}`}
              status="loaded"
            />
          ) : (
            <EmptyItem label="No mesh generated" />
          )}
        </Section>

        {/* Constraints Section */}
        <Section
          title="Constraints"
          icon={Box}
          expanded={expanded.constraints}
          onToggle={() => toggle('constraints')}
        >
          {constraints.length > 0 ? (
            constraints.map((c, i) => (
              <Item key={c.id} icon={Box} label={`Constraint ${i + 1}`} status="loaded" />
            ))
          ) : (
            <EmptyItem label="No constraints" />
          )}
        </Section>

        {/* Inversions Section */}
        <Section
          title="Inversions"
          icon={Layers}
          expanded={expanded.inversions}
          onToggle={() => toggle('inversions')}
        >
          {inversionResult ? (
            <Item
              icon={Layers}
              label="Inversion 1"
              detail={`${inversionResult.iterations} iters | ${inversionResult.finalMisfit?.toFixed(3) || 'N/A'}`}
              status="loaded"
            />
          ) : (
            <EmptyItem label="No inversions" />
          )}
        </Section>
      </div>
    </div>
  )
}

function Section({ title, icon: Icon, expanded, onToggle, children }) {
  return (
    <div className="mb-1">
      <button
        onClick={onToggle}
        className="w-full flex items-center gap-2 px-2 py-1.5 hover:bg-slate-700/50 rounded text-xs font-medium text-slate-300 transition-colors"
      >
        {expanded ? (
          <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
        ) : (
          <ChevronRight className="w-3.5 h-3.5 text-slate-500" />
        )}
        <Icon className="w-3.5 h-3.5 text-slate-500" />
        <span>{title}</span>
      </button>
      {expanded && <div className="ml-5 mt-0.5">{children}</div>}
    </div>
  )
}

function Item({ icon: Icon, label, detail, status }) {
  return (
    <div className="flex items-center gap-2 px-2 py-1 hover:bg-slate-700/50 rounded text-xs text-slate-300 cursor-pointer transition-colors group">
      <div className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${
        status === 'loaded' ? 'bg-green-500' : 'bg-slate-600'
      }`} />
      <Icon className="w-3 h-3 text-slate-500 flex-shrink-0" />
      <div className="min-w-0 flex-1">
        <div className="truncate">{label}</div>
        {detail && <div className="text-[10px] text-slate-500 truncate">{detail}</div>}
      </div>
    </div>
  )
}

function EmptyItem({ label }) {
  return (
    <div className="flex items-center gap-2 px-2 py-1 text-xs text-slate-600">
      <div className="w-1.5 h-1.5 rounded-full bg-slate-700 flex-shrink-0" />
      <span className="italic">{label}</span>
    </div>
  )
}
