import { Canvas } from '@react-three/fiber'
import { OrbitControls, Grid, Box } from '@react-three/drei'
import { useAppStore } from '../store/appStore'

export default function Viewport3D() {
  const { mesh, inversionResult } = useAppStore()
  
  if (!mesh && !inversionResult) {
    return (
      <div className="h-full flex flex-col items-center justify-center text-slate-400 bg-black">
        <div className="w-16 h-16 mb-4 opacity-50 flex items-center justify-center text-6xl">📦</div>
        <p className="text-lg font-medium">3D Viewport</p>
        <p className="text-sm mt-2">Generate a mesh to visualize</p>
      </div>
    )
  }
  
  return (
    <div className="h-full relative">
      {/* 3D Viewport Header */}
      <div className="absolute top-0 left-0 right-0 p-3 bg-black/90 backdrop-blur-sm border-b border-slate-700 z-10">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-200">3D Viewport</h3>
          <div className="flex gap-2">
            <button className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs transition-colors">
              Iso-surface
            </button>
            <button className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs transition-colors">
              Slice X
            </button>
            <button className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs transition-colors">
              Slice Y
            </button>
            <button className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs transition-colors">
              Slice Z
            </button>
          </div>
        </div>
      </div>
      
      {/* Three.js Canvas */}
      <Canvas camera={{ position: [5, 5, 5], fov: 50 }}>
        <ambientLight intensity={0.5} />
        <pointLight position={[10, 10, 10]} />
        
        <OrbitControls />
        <Grid args={[20, 20]} />
        
        {/* Example mesh visualization */}
        <mesh>
          <boxGeometry args={[2, 2, 2]} />
          <meshStandardMaterial color="#3b82f6" opacity={0.6} transparent />
        </mesh>
      </Canvas>
      
      {/* Controls Legend */}
      <div className="absolute bottom-3 left-3 bg-black/80 backdrop-blur-sm p-2 rounded text-xs text-slate-300 border border-slate-700">
        <div>🖱️ Left click + drag: Rotate</div>
        <div>🖱️ Right click + drag: Pan</div>
        <div>🖱️ Scroll: Zoom</div>
      </div>
    </div>
  )
}
