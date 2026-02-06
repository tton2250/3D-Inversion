import { useState, useRef } from 'react'
import { useAppStore } from '../store/appStore'
import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function useWorkflowActions() {
  const {
    surveyData, setSurveyData, mesh, setMesh,
    inversionResult, setInversionResult, addLog,
    qualityReport, setQualityReport,
    setUploadProgress, setHasExported,
    separationResult, setSeparationResult,
  } = useAppStore()

  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const [meshProcessing, setMeshProcessing] = useState(false)
  const [inversionProcessing, setInversionProcessing] = useState(false)
  const [separationProcessing, setSeparationProcessing] = useState(false)

  const [separationParams, setSeparationParams] = useState({
    method: 'polynomial',
    polynomial_order: 2,
    low_cutoff_km: 10.0,
    high_cutoff_km: 100.0,
    depth_regional: 5000.0,
    depth_residual: 500.0,
  })

  const [meshParams, setMeshParams] = useState({
    cellSizeFactor: 2.0,
    coreDepth: 1000.0,
    paddingCells: 5,
    paddingFactor: 1.3,
    meshType: 'octree',
    maxRefinementLevel: 4,
  })

  const [inversionParams, setInversionParams] = useState({
    maxIterations: 20,
    targetMisfit: 1.0,
    alpha_s: 1e-4,
    dataUncertainty: 5.0,
    maxObservations: 100000,
    // Sparse IRLS
    regularizationType: 'l2',
    sparse_norms: [1, 1, 1, 1],
    max_irls_iterations: 20,
    // Inversion type
    inversionType: 'scalar',
    mviParameterization: 'cartesian',
    // Tile-based
    autoTile: true,
    tileThreshold: 20000,
    maxObsPerTile: 5000,
    tileOverlap: 0.2,
  })

  const [showImportOptions, setShowImportOptions] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const [importOptions, setImportOptions] = useState({
    remove_outliers: true,
    outlier_method: 'both',
    sigma_threshold: 3.0,
    reproject: true,
    remove_igrf: false,
    survey_date: '',
    source_epsg: '',
  })

  const fileInputRef = useRef(null)

  const validateFile = (file) => {
    const validExtensions = ['.grd', '.tif', '.tiff']
    return validExtensions.some(ext => file.name.toLowerCase().endsWith(ext))
  }

  const handleFileSelect = (file) => {
    if (!file) return

    if (!validateFile(file)) {
      setError('Unsupported file format. Please upload a .GRD, .TIF, or .TIFF file.')
      addLog('error', 'Invalid file type. Supported: .GRD, .TIF, .TIFF')
      return
    }

    setError(null)
    setSelectedFile(file)
    setShowImportOptions(true)
  }

  const handleFileInputChange = (event) => {
    handleFileSelect(event.target.files?.[0])
  }

  const handleUploadWithOptions = async () => {
    if (!selectedFile) return

    setShowImportOptions(false)
    setUploading(true)
    setUploadProgress(0)
    addLog('info', `Uploading ${selectedFile.name}...`)

    try {
      const formData = new FormData()
      formData.append('file', selectedFile)
      formData.append('remove_outliers', importOptions.remove_outliers)
      formData.append('outlier_method', importOptions.outlier_method)
      formData.append('sigma_threshold', importOptions.sigma_threshold)
      formData.append('reproject', importOptions.reproject)
      formData.append('remove_igrf', importOptions.remove_igrf)
      if (importOptions.remove_igrf && importOptions.survey_date) {
        formData.append('survey_date', importOptions.survey_date)
      }
      if (importOptions.source_epsg) {
        formData.append('source_epsg', parseInt(importOptions.source_epsg))
      }

      const response = await axios.post(`${API_URL}/api/data/import`, formData, {
        onUploadProgress: (e) => {
          if (e.total) {
            // Upload is only the first half; server processing is the second half
            setUploadProgress(Math.round((e.loaded / e.total) * 50))
          }
        },
        timeout: 300000, // 5 minutes for large files + server processing
      })

      if (response.data.success) {
        setSurveyData(response.data.data)
        setMesh(null)
        setInversionResult(null)
        if (response.data.qualityReport) {
          setQualityReport(response.data.qualityReport)
        }
        addLog('success', `Successfully imported ${selectedFile.name}`)
        addLog('info', `Grid: ${response.data.data.shape.rows} x ${response.data.data.shape.cols} cells`)
        addLog('info', `Data range: ${response.data.data.statistics.min.toFixed(2)} to ${response.data.data.statistics.max.toFixed(2)} nT`)
        if (response.data.qualityReport) {
          addLog('info', `Quality score: ${response.data.qualityReport.quality_score}/100`)
        }
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Upload failed'
      setError(errorMsg)
      addLog('error', `Upload failed: ${errorMsg}`)
    } finally {
      setUploading(false)
      setUploadProgress(null)
      setSelectedFile(null)
    }
  }

  const handleLoadSample = async () => {
    setError(null)
    setUploading(true)
    addLog('info', 'Loading synthetic sample data...')

    try {
      const response = await axios.get(`${API_URL}/api/sample/generate?size=quick`)

      if (response.data.success) {
        setSurveyData(response.data.data)
        setMesh(null)
        setInversionResult(null)
        setQualityReport(null)
        addLog('success', 'Loaded synthetic magnetic survey data')
        addLog('info', `Grid: ${response.data.data.shape.rows} x ${response.data.data.shape.cols} cells`)
        addLog('info', `Data range: ${response.data.data.statistics.min.toFixed(2)} to ${response.data.data.statistics.max.toFixed(2)} nT`)
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Failed to load sample data'
      setError(errorMsg)
      addLog('error', `Sample data failed: ${errorMsg}`)
    } finally {
      setUploading(false)
    }
  }

  const handleRunSeparation = async () => {
    if (!surveyData || !surveyData.dataId) return

    setSeparationProcessing(true)
    addLog('info', `Running ${separationParams.method} regional-residual separation...`)

    try {
      const response = await axios.post(`${API_URL}/api/processing/regional-residual`, {
        dataId: surveyData.dataId,
        ...separationParams,
      })

      if (response.data.success) {
        setSeparationResult(response.data.data)
        // Update surveyData to point to the residual grid for downstream steps
        const residualId = response.data.data.residualId
        addLog('success', `Separation complete: residual data ID = ${residualId}`)
        addLog('info', `Residual range: ${response.data.data.info.residual_range[0].toFixed(1)} to ${response.data.data.info.residual_range[1].toFixed(1)} nT`)
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Separation failed'
      addLog('error', `Separation failed: ${errorMsg}`)
    } finally {
      setSeparationProcessing(false)
    }
  }

  const handleSkipSeparation = () => {
    setSeparationResult({ skipped: true, info: { method: 'skipped' } })
    addLog('info', 'Regional-residual separation skipped (fallback mean-subtraction will be used)')
  }

  const handleGenerateMesh = async () => {
    if (!surveyData || !surveyData.dataId) return

    setMeshProcessing(true)
    addLog('info', `Generating 3D mesh (depth: ${meshParams.coreDepth}m, cell factor: ${meshParams.cellSizeFactor}x)...`)

    try {
      const response = await axios.post(`${API_URL}/api/mesh/generate`, {
        dataId: surveyData.dataId,
        cellSizeFactor: meshParams.cellSizeFactor,
        coreDepth: meshParams.coreDepth,
        paddingCells: meshParams.paddingCells,
        paddingFactor: meshParams.paddingFactor,
        meshType: meshParams.meshType,
        maxRefinementLevel: meshParams.maxRefinementLevel,
      })

      if (response.data.success) {
        setMesh(response.data.data)
        addLog('success', `Mesh generated: ${response.data.data.nCells.toLocaleString()} cells`)
        addLog('info', `Mesh size: ${response.data.data.shape.nx} x ${response.data.data.shape.ny} x ${response.data.data.shape.nz}`)
        addLog('info', `Memory: ${response.data.data.memory}`)
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Mesh generation failed'
      addLog('error', `Mesh generation failed: ${errorMsg}`)
    } finally {
      setMeshProcessing(false)
    }
  }

  const handleRunInversion = async () => {
    if (!surveyData?.dataId || !mesh?.meshId) {
      addLog('error', 'Please generate a mesh before running inversion')
      return
    }

    setInversionProcessing(true)
    addLog('info', `Starting 3D magnetic inversion (max ${inversionParams.maxIterations} iterations)...`)
    addLog('info', `Max observations: ${inversionParams.maxObservations.toLocaleString()} (auto-downsample if exceeded)`)
    addLog('info', 'This may take several minutes for large meshes...')

    try {
      // Use separated residual data if available
      const dataId = (separationResult && separationResult.residualId) ? separationResult.residualId : surveyData.dataId

      const response = await axios.post(`${API_URL}/api/inversion/run`, {
        dataId,
        meshId: mesh.meshId,
        inclination: 60.0,
        declination: 0.0,
        fieldStrength: 50000.0,
        maxIterations: inversionParams.maxIterations,
        targetMisfit: inversionParams.targetMisfit,
        alpha_s: inversionParams.alpha_s,
        alpha_x: 1.0,
        alpha_y: 1.0,
        alpha_z: 1.0,
        dataUncertainty: inversionParams.dataUncertainty,
        maxObservations: inversionParams.maxObservations,
        // Sparse IRLS
        regularizationType: inversionParams.regularizationType,
        sparse_norms: inversionParams.sparse_norms,
        max_irls_iterations: inversionParams.max_irls_iterations,
        // Inversion type
        inversionType: inversionParams.inversionType,
        mviParameterization: inversionParams.mviParameterization,
        // Tile-based
        autoTile: inversionParams.autoTile,
        tileThreshold: inversionParams.tileThreshold,
        maxObsPerTile: inversionParams.maxObsPerTile,
        tileOverlap: inversionParams.tileOverlap,
      })

      if (response.data.success) {
        setInversionResult(response.data.data)
        addLog('success', `Inversion completed in ${response.data.data.iterations} iterations!`)
        addLog('info', `Final misfit: ${response.data.data.finalMisfit?.toFixed(4) || 'N/A'}`)
        addLog('info', `Susceptibility range: ${response.data.data.modelStatistics.min.toFixed(6)} to ${response.data.data.modelStatistics.max.toFixed(6)} SI`)
        addLog('info', `Elapsed time: ${response.data.data.elapsedTime?.toFixed(1) || 'N/A'} seconds`)
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Inversion failed'
      addLog('error', `Inversion failed: ${errorMsg}`)
    } finally {
      setInversionProcessing(false)
    }
  }

  const handleExportResults = async (format) => {
    if (!inversionResult?.modelId || !mesh?.meshId) {
      addLog('error', 'No inversion results to export')
      return
    }

    addLog('info', `Exporting results in ${format} format...`)

    try {
      const url = `${API_URL}/api/export/${inversionResult.modelId}/${mesh.meshId}/${format}`
      const response = await axios.get(url, { responseType: 'blob' })

      const blob = new Blob([response.data])
      const downloadUrl = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = downloadUrl

      const filenames = {
        vtk: 'inversion_result.vtk',
        csv: 'inversion_result.csv',
        numpy: 'inversion_result.npz',
        json: 'inversion_metadata.json',
        all: 'inversion_results.zip',
      }
      link.download = filenames[format] || 'inversion_result.dat'

      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(downloadUrl)

      setHasExported(true)
      addLog('success', `Exported ${format} successfully!`)
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Export failed'
      addLog('error', `Export failed: ${errorMsg}`)
    }
  }

  return {
    // State
    uploading, error, meshProcessing, inversionProcessing, separationProcessing,
    meshParams, setMeshParams,
    inversionParams, setInversionParams,
    separationParams, setSeparationParams,
    showImportOptions, setShowImportOptions,
    selectedFile, setSelectedFile,
    importOptions, setImportOptions,
    fileInputRef,
    // Actions
    handleFileSelect, handleFileInputChange,
    handleUploadWithOptions, handleLoadSample,
    handleRunSeparation, handleSkipSeparation,
    handleGenerateMesh, handleRunInversion, handleExportResults,
  }
}
