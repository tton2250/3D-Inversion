import { create } from 'zustand'

export const useAppStore = create((set, get) => ({
  // Current workflow phase
  currentPhase: 'import', // 'import' | 'rtp' | 'mesh' | 'constraints' | 'inversion' | 'visualization'
  
  // Project data
  projectName: 'Untitled Project',
  projectPath: null,
  
  // Imported data
  surveyData: null,
  demData: null,
  
  // Processed data
  rtpData: null,
  gradientData: null,
  
  // Mesh
  mesh: null,
  meshParams: {
    horizontalExtent: 'auto',
    depthExtent: 1000,
    surfaceCellSize: 'auto',
    depthExpansion: 1.5,
  },
  
  // Constraints
  constraints: [],
  
  // Inversion parameters
  inversionParams: {
    mode: 'unconstrained',
    regularization: 'smooth',
    maxIterations: 40,
    targetMisfit: 1.0,
  },
  
  // Inversion results
  inversionResult: null,
  inversionProgress: {
    iteration: 0,
    misfit: 0,
    isRunning: false,
  },
  
  // Console logs
  logs: [],
  
  // Actions
  setCurrentPhase: (phase) => set({ currentPhase: phase }),
  
  setProjectName: (name) => set({ projectName: name }),
  
  setSurveyData: (data) => {
    set({ surveyData: data })
    get().addLog('success', `Survey data imported: ${data.fileName}`)
  },
  
  setDEMData: (data) => {
    set({ demData: data })
    get().addLog('success', `DEM data imported: ${data.fileName}`)
  },
  
  setRTPData: (data) => set({ rtpData: data }),
  
  setGradientData: (data) => set({ gradientData: data }),
  
  setMesh: (mesh) => {
    set({ mesh })
    get().addLog('success', `Mesh generated: ${mesh.nCells} cells`)
  },
  
  updateMeshParams: (params) => set((state) => ({
    meshParams: { ...state.meshParams, ...params }
  })),
  
  addConstraint: (constraint) => set((state) => ({
    constraints: [...state.constraints, constraint]
  })),
  
  removeConstraint: (id) => set((state) => ({
    constraints: state.constraints.filter(c => c.id !== id)
  })),
  
  updateInversionParams: (params) => set((state) => ({
    inversionParams: { ...state.inversionParams, ...params }
  })),
  
  setInversionResult: (result) => {
    set({ inversionResult: result })
    get().addLog('success', 'Inversion completed successfully')
  },
  
  updateInversionProgress: (progress) => set((state) => ({
    inversionProgress: { ...state.inversionProgress, ...progress }
  })),
  
  addLog: (type, message) => set((state) => ({
    logs: [...state.logs, {
      id: Date.now(),
      type, // 'info' | 'success' | 'warning' | 'error'
      message,
      timestamp: new Date().toLocaleTimeString()
    }]
  })),
  
  clearLogs: () => set({ logs: [] }),
}))
