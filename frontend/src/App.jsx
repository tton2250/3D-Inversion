import { useState } from 'react'
import ProjectNavigator from './components/ProjectNavigator'
import DataCanvas from './components/DataCanvas'
import Viewport3D from './components/Viewport3D'
import ParameterDock from './components/ParameterDock'
import ConsoleOutput from './components/ConsoleOutput'
import Header from './components/Header'
import WizardModal from './components/WizardModal'
import { useAppStore } from './store/appStore'

function App() {
  const [showWizard, setShowWizard] = useState(false)
  const { currentPhase } = useAppStore()

  return (
    <div className="flex flex-col h-screen bg-slate-900 text-slate-100">
      {/* Header */}
      <Header onShowWizard={() => setShowWizard(true)} />
      
      {/* Main Content Area */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left Sidebar - Project Navigator */}
        <div className="w-64 bg-slate-800 border-r border-slate-700 flex flex-col">
          <ProjectNavigator />
        </div>
        
        {/* Center Area - Data Canvas & 3D Viewport */}
        <div className="flex-1 flex flex-col">
          {/* Top - Data Canvas (2D Map) */}
          <div className="flex-1 bg-slate-900 border-b border-slate-700">
            <DataCanvas />
          </div>
          
          {/* Bottom - 3D Viewport */}
          <div className="flex-1 bg-black">
            <Viewport3D />
          </div>
        </div>
        
        {/* Right Sidebar - Parameter Dock */}
        <div className="w-80 bg-slate-800 border-l border-slate-700 flex flex-col">
          <ParameterDock />
        </div>
      </div>
      
      {/* Bottom Console */}
      <div className="h-32 bg-slate-950 border-t border-slate-700">
        <ConsoleOutput />
      </div>
      
      {/* Workflow Wizard Modal */}
      {showWizard && (
        <WizardModal onClose={() => setShowWizard(false)} />
      )}
    </div>
  )
}

export default App
