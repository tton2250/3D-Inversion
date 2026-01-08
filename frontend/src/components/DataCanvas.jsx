import { Map, Upload } from 'lucide-react'
import { useAppStore } from '../store/appStore'

export default function DataCanvas() {
  const { surveyData, rtpData } = useAppStore()
  
  if (!surveyData) {
    return (
      <div className="h-full flex flex-col items-center justify-center text-slate-400">
        <Map className="w-16 h-16 mb-4 opacity-50" />
        <p className="text-lg font-medium">No Data Loaded</p>
        <p className="text-sm mt-2">Import survey data to begin</p>
        <button className="mt-4 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded flex items-center gap-2 transition-colors">
          <Upload className="w-4 h-4" />
          Import Data
        </button>
      </div>
    )
  }
  
  return (
    <div className="h-full relative bg-slate-900">
      {/* Canvas Header */}
      <div className="absolute top-0 left-0 right-0 p-3 bg-slate-800/90 backdrop-blur-sm border-b border-slate-700 z-10">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-200">Data Canvas - 2D Map View</h3>
          <div className="flex gap-2">
            <button className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs transition-colors">
              RTP
            </button>
            <button className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs transition-colors">
              Gradient
            </button>
            <button className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs transition-colors">
              Constraints
            </button>
          </div>
        </div>
      </div>
      
      {/* Canvas Content */}
      <div className="h-full flex items-center justify-center">
        <div className="text-center text-slate-400">
          <Map className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p className="text-sm">2D Map Visualization</p>
          <p className="text-xs mt-1">Canvas implementation coming soon...</p>
        </div>
      </div>
    </div>
  )
}
