import { ChevronRight, ChevronDown, FileText, Grid3x3, Box, Layers } from 'lucide-react'
import { useState } from 'react'
import { useAppStore } from '../store/appStore'

export default function ProjectNavigator() {
  const { surveyData, demData, mesh, constraints, inversionResult } = useAppStore()
  
  const [expanded, setExpanded] = useState({
    data: true,
    meshes: true,
    constraints: true,
    inversions: true,
  })
  
  const toggle = (key) => {
    setExpanded(prev => ({ ...prev, [key]: !prev[key] }))
  }
  
  return (
    <div className="flex flex-col h-full">
      <div className="p-3 border-b border-slate-700">
        <h2 className="text-sm font-semibold text-slate-200">Project Navigator</h2>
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
            <Item icon={FileText} label={surveyData.fileName} />
          ) : (
            <EmptyItem label="No survey data" />
          )}
          {demData && <Item icon={Layers} label={demData.fileName} />}
        </Section>
        
        {/* Meshes Section */}
        <Section
          title="Meshes"
          icon={Grid3x3}
          expanded={expanded.meshes}
          onToggle={() => toggle('meshes')}
        >
          {mesh ? (
            <Item icon={Grid3x3} label={`Mesh (${mesh.nCells} cells)`} />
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
              <Item key={c.id} icon={Box} label={`Constraint ${i + 1}`} />
            ))
          ) : (
            <EmptyItem label="No constraints defined" />
          )}
        </Section>
        
        {/* Inversions Section */}
        <Section
          title="Inversion Runs"
          icon={Layers}
          expanded={expanded.inversions}
          onToggle={() => toggle('inversions')}
        >
          {inversionResult ? (
            <Item icon={Layers} label="Inversion 1" />
          ) : (
            <EmptyItem label="No inversions run" />
          )}
        </Section>
      </div>
    </div>
  )
}

function Section({ title, icon: Icon, expanded, onToggle, children }) {
  return (
    <div className="mb-2">
      <button
        onClick={onToggle}
        className="w-full flex items-center gap-2 px-2 py-1.5 hover:bg-slate-700 rounded text-sm font-medium text-slate-200 transition-colors"
      >
        {expanded ? (
          <ChevronDown className="w-4 h-4" />
        ) : (
          <ChevronRight className="w-4 h-4" />
        )}
        <Icon className="w-4 h-4" />
        <span>{title}</span>
      </button>
      {expanded && <div className="ml-6 mt-1">{children}</div>}
    </div>
  )
}

function Item({ icon: Icon, label }) {
  return (
    <div className="flex items-center gap-2 px-2 py-1 hover:bg-slate-700 rounded text-sm text-slate-300 cursor-pointer transition-colors">
      <Icon className="w-3.5 h-3.5" />
      <span className="truncate">{label}</span>
    </div>
  )
}

function EmptyItem({ label }) {
  return (
    <div className="px-2 py-1 text-sm text-slate-500 italic">
      {label}
    </div>
  )
}
