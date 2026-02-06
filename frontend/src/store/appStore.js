import { create } from 'zustand'

export const useAppStore = create((set, get) => ({
  // Current workflow phase
  currentPhase: 'import', // 'import' | 'crop' | 'separate' | 'mesh' | 'invert' | 'export'

  // Project data
  projectName: 'Untitled Project',
  projectPath: null,

  // Imported data
  surveyData: null,
  demData: null,

  // Processed data
  rtpData: null,
  gradientData: null,

  // Regional-residual separation result
  separationResult: null,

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

  // Quality report from pipeline
  qualityReport: null,

  // Inversion results
  inversionResult: null,
  inversionProgress: {
    iteration: 0,
    misfit: 0,
    isRunning: false,
    currentTile: null,
    totalTiles: null,
  },

  // Upload progress (0-100 during upload, null when idle)
  uploadProgress: null,

  // Export tracking
  hasExported: false,

  // Console logs
  logs: [],

  // Actions
  setCurrentPhase: (phase) => set({ currentPhase: phase }),

  setProjectName: (name) => set({ projectName: name }),

  setSurveyData: (data) => {
    set({ surveyData: data, currentPhase: 'crop' })
    get().addLog('success', `Survey data imported: ${data.fileName}`)
  },

  setDEMData: (data) => {
    set({ demData: data })
    get().addLog('success', `DEM data imported: ${data.fileName}`)
  },

  setQualityReport: (report) => set({ qualityReport: report }),

  setSeparationResult: (result) => {
    set({ separationResult: result })
    if (result) {
      get().addLog('success', `Regional-residual separation completed (${result.info?.method || 'unknown'})`)
    }
  },

  setRTPData: (data) => set({ rtpData: data }),

  setGradientData: (data) => set({ gradientData: data }),

  setMesh: (mesh) => {
    set({ mesh })
    if (mesh) {
      set({ currentPhase: 'invert' })
      get().addLog('success', `Mesh generated: ${mesh.nCells} cells`)
    }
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
    set({ inversionResult: result, currentPhase: 'export' })
    get().addLog('success', 'Inversion completed successfully')
  },

  updateInversionProgress: (progress) => set((state) => ({
    inversionProgress: { ...state.inversionProgress, ...progress }
  })),

  setUploadProgress: (progress) => set({ uploadProgress: progress }),

  setHasExported: (val) => set({ hasExported: val }),

  addLog: (type, message) => set((state) => ({
    logs: [...state.logs, {
      id: Date.now() + Math.random(),
      type, // 'info' | 'success' | 'warning' | 'error'
      message,
      timestamp: new Date().toLocaleTimeString()
    }]
  })),

  clearLogs: () => set({ logs: [] }),
}))
