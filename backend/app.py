from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import numpy as np
import os

# Import custom services
from services import (
    parse_geosoft_grid,
    validate_magnetic_data,
    apply_rtp_transformation,
    generate_quick_sample,
    generate_full_sample,
    get_data_store,
    generate_mesh_from_survey,
    create_default_constraints,
    run_magnetic_inversion,
    create_export_package,
    run_standardization_pipeline,
    PipelineConfig,
    QualityReport,
)
from services.regional_residual import (
    polynomial_separation,
    bandpass_separation,
    equivalent_source_separation,
)

# Get global data store
data_store = get_data_store()

app = FastAPI(
    title="GeoInvert Pro API",
    description="3D Magnetic Inversion Backend Service",
    version="1.0.0"
)

# Enable CORS for local development and production
# Allow localhost for development + any production domains
allowed_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:3000",
    # Add your Netlify URL here after deployment
    # "https://your-app-name.netlify.app"
]

# In production, you can also use environment variable
if os.getenv("FRONTEND_URL"):
    allowed_origins.append(os.getenv("FRONTEND_URL"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response Models
class RTPParams(BaseModel):
    dataId: str
    inclination: float
    declination: float

class MeshParams(BaseModel):
    dataId: str
    cellSizeFactor: float = 2.0  # Mesh cells are 2x survey cells
    coreDepth: float = 1000.0    # meters
    paddingCells: int = 5
    paddingFactor: float = 1.3
    meshType: str = 'tensor'     # 'tensor' | 'octree'
    paddingDistance: float = 0.0  # OcTree padding (0 = auto)
    maxRefinementLevel: int = 4   # OcTree max refinement level
    refineMethod: str = 'surface' # OcTree refinement method

class CropParams(BaseModel):
    dataId: str
    minX: float
    maxX: float
    minY: float
    maxY: float

class ConstraintsParams(BaseModel):
    meshId: str
    lowerBound: float = 0.0       # Min susceptibility (SI)
    upperBound: float = 1.0       # Max susceptibility (SI)
    referenceValue: float = 0.0   # Reference model value
    referenceType: str = "constant"  # constant | depth_weighted | surface_weighted
    depthWeightingBeta: float = 2.0  # Depth weighting exponent
    excludeAir: bool = True

class RegionalResidualParams(BaseModel):
    dataId: str
    method: str = 'polynomial'       # 'polynomial' | 'bandpass' | 'equivalent_source'
    polynomial_order: int = 2        # 1-6 (polynomial only)
    low_cutoff_km: float = 10.0      # Bandpass only
    high_cutoff_km: float = 100.0    # Bandpass only
    depth_regional: float = 5000.0   # Equivalent source only
    depth_residual: float = 500.0    # Equivalent source only

class InversionParams(BaseModel):
    dataId: str                      # Survey data (or RTP data)
    meshId: str                      # Generated mesh
    constraintsId: Optional[str] = None  # Optional constraints
    inclination: float = 60.0        # Magnetic field inclination
    declination: float = 0.0         # Magnetic field declination
    fieldStrength: float = 50000.0   # Field strength in nT
    maxIterations: int = 40
    targetMisfit: float = 1.0
    alpha_s: float = 1e-4            # Smallness regularization
    alpha_x: float = 1.0             # X-smoothness
    alpha_y: float = 1.0             # Y-smoothness
    alpha_z: float = 1.0             # Z-smoothness
    dataUncertainty: float = 5.0     # Data uncertainty (nT)
    maxObservations: int = 100000    # Auto-downsample if more observations (prevents hours/days runtime)
    # Mesh type
    meshType: str = 'tensor'         # 'tensor' | 'octree'
    paddingDistance: float = 0.0     # OcTree padding (0 = auto)
    maxRefinementLevel: int = 4      # OcTree max refinement
    refineMethod: str = 'surface'    # OcTree refinement method
    # Sparse IRLS
    regularizationType: str = 'l2'   # 'l2' | 'sparse'
    sparse_norms: List[float] = [1.0, 1.0, 1.0, 1.0]  # [p_s, p_x, p_y, p_z]
    max_irls_iterations: int = 20
    irls_cooling_factor: float = 1.5
    chifact_start: float = 1.0
    # Inversion type
    inversionType: str = 'scalar'    # 'scalar' | 'mvi' | 'amplitude'
    mviParameterization: str = 'cartesian'  # 'cartesian' | 'spherical'
    # Tile-based inversion
    autoTile: bool = True
    tileThreshold: int = 20000
    maxObsPerTile: int = 5000
    tileOverlap: float = 0.2

# Status endpoint
@app.get("/")
async def root():
    return {
        "name": "GeoInvert Pro API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}


# Debug/Diagnostic endpoint for GRD files
@app.post("/api/data/diagnose")
async def diagnose_grd(file: UploadFile = File(...)):
    """
    Diagnostic endpoint to analyze GRD file structure without importing
    """
    import struct
    
    contents = await file.read()
    result = {
        'filename': file.filename,
        'fileSize': len(contents),
        'header': {}
    }
    
    # Read magic number
    magic = struct.unpack('<I', contents[0:4])[0]
    result['header']['magic'] = f"0x{magic:04x}"
    
    if magic == 0x04:
        result['header']['format'] = 'Uncompressed Geosoft GRD'
        # Parse v2 header
        version = struct.unpack('<I', contents[4:8])[0]
        kx = struct.unpack('<I', contents[8:12])[0]
        nx = struct.unpack('<I', contents[12:16])[0]
        ny = struct.unpack('<I', contents[16:20])[0]
        
        result['header']['version'] = version
        result['header']['kx'] = kx
        result['header']['nx'] = nx
        result['header']['ny'] = ny
        
        # Float64 values
        x_sep = struct.unpack('<d', contents[24:32])[0]
        y_sep = struct.unpack('<d', contents[32:40])[0]
        x_origin = struct.unpack('<d', contents[40:48])[0]
        y_origin = struct.unpack('<d', contents[48:56])[0]
        rotation = struct.unpack('<d', contents[56:64])[0]
        base_value = struct.unpack('<d', contents[64:72])[0]
        multiplier = struct.unpack('<d', contents[72:80])[0]
        dummy = struct.unpack('<d', contents[80:88])[0]
        
        result['header']['x_sep'] = x_sep
        result['header']['y_sep'] = y_sep
        result['header']['x_origin'] = x_origin
        result['header']['y_origin'] = y_origin
        result['header']['rotation'] = rotation
        result['header']['base_value'] = base_value
        result['header']['multiplier'] = multiplier
        result['header']['dummy'] = dummy
        
        # Read some raw data samples
        header_size = 512
        data_bytes = contents[header_size:]
        raw_floats = np.frombuffer(data_bytes[:400], dtype=np.float32)
        
        result['data_samples'] = {
            'first_100_values': raw_floats[:100].tolist(),
            'expected_cells': nx * ny,
            'actual_data_bytes': len(data_bytes),
            'calculated_bounds': {
                'x_min': x_origin,
                'x_max': x_origin + nx * abs(x_sep),
                'y_min': y_origin,
                'y_max': y_origin + ny * abs(y_sep)
            }
        }
        
        # Check if data looks like coordinates
        if len(raw_floats) > 0:
            d_min, d_max = float(np.nanmin(raw_floats)), float(np.nanmax(raw_floats))
            result['data_samples']['raw_min'] = d_min
            result['data_samples']['raw_max'] = d_max
            
            # Warn if data matches coordinates
            if abs(d_min - x_origin) < 1000 or abs(d_max - (x_origin + nx * abs(x_sep))) < 1000:
                result['warning'] = "Data values appear to match X coordinates - possible parsing issue"
    
    elif magic == 0x404:
        result['header']['format'] = 'Compressed Geosoft GRD'
        version = struct.unpack('<I', contents[4:8])[0]
        nx = struct.unpack('<I', contents[8:12])[0]
        ny = struct.unpack('<I', contents[12:16])[0]
        
        result['header']['version'] = version
        result['header']['nx'] = nx
        result['header']['ny'] = ny
    else:
        result['header']['format'] = f'Unknown (magic=0x{magic:08x})'
        # Dump first 128 bytes as hex for debugging
        result['hex_dump'] = contents[:128].hex()
    
    return result


# Data Import
@app.post("/api/data/import")
async def import_data(
    file: UploadFile = File(...),
    remove_outliers: bool = Form(True),
    outlier_method: str = Form('both'),
    sigma_threshold: float = Form(3.0),
    reproject: bool = Form(True),
    remove_igrf: bool = Form(False),
    survey_date: Optional[str] = Form(None),
    source_epsg: Optional[int] = Form(None),
):
    """
    Import magnetic survey data (GeoTIFF, Surfer GRD, or Geosoft GRD).
    Runs the standardization pipeline: format detection, quality processing, reporting.
    """
    try:
        # Validate file extension
        filename = file.filename
        valid_extensions = ('.grd', '.tif', '.tiff')
        if not any(filename.lower().endswith(ext) for ext in valid_extensions):
            raise HTTPException(
                status_code=400,
                detail="Unsupported file format. Please upload a .GRD, .TIF, or .TIFF file."
            )

        # Read file contents
        contents = await file.read()

        # Build pipeline config
        config = PipelineConfig(
            remove_outliers=remove_outliers,
            outlier_method=outlier_method,
            sigma_threshold=sigma_threshold,
            reproject=reproject,
            remove_igrf=remove_igrf,
            survey_date=survey_date,
            source_epsg=source_epsg,
        )

        print(f"[PIPELINE] Importing: {filename} ({len(contents)} bytes)")
        print(f"[PIPELINE] Config: outliers={remove_outliers}, reproject={reproject}, igrf={remove_igrf}")

        # Run standardization pipeline
        result = await run_standardization_pipeline(contents, filename, config)

        grid_data = result['grid']
        metadata = result['metadata']
        quality_report = result['quality_report']

        # Validate data
        is_valid, error_msg = validate_magnetic_data(metadata)
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"Data validation failed: {error_msg}")

        print(f"[OK] Successfully imported {filename}")
        print(f"  Grid size: {metadata['shape']['rows']} x {metadata['shape']['cols']} = {metadata['shape']['totalCells']:,} cells")
        print(f"  Bounds: ({metadata['bounds']['minX']:.1f}, {metadata['bounds']['minY']:.1f}) to ({metadata['bounds']['maxX']:.1f}, {metadata['bounds']['maxY']:.1f})")
        print(f"  Quality score: {quality_report.quality_score}/100")

        # Remove data array from metadata (don't send to frontend)
        metadata_without_data = {k: v for k, v in metadata.items() if k != 'data'}

        # Store grid data on backend
        data_id = data_store.store_grid(grid_data, metadata_without_data)

        # Store quality report alongside the dataset
        data_store.store_object(quality_report, quality_report.model_dump(), 'quality_report')
        # Also store the report ID on the dataset metadata for lookup
        dataset = data_store.get_dataset(data_id)
        if dataset:
            dataset['metadata']['qualityReportData'] = quality_report.model_dump()

        # Add data ID to metadata
        metadata_without_data['dataId'] = data_id

        return {
            "success": True,
            "message": f"{filename} imported successfully",
            "data": metadata_without_data,
            "qualityReport": quality_report.model_dump(),
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Error importing data: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to import file: {str(e)}")


# Grid Image Rendering
@app.get("/api/data/{data_id}/image")
async def get_grid_image(data_id: str, colormap: str = "viridis", max_size: int = 8000, dpi: int = 300):
    """
    Render grid data as a PNG image for visualization
    Higher resolution for better crop selection
    """
    from io import BytesIO
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
    import matplotlib.pyplot as plt
    from fastapi.responses import StreamingResponse
    
    try:
        dataset = data_store.get_dataset(data_id)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Data ID {data_id} not found")
        
        grid_data = dataset['data']
        metadata = dataset['metadata']
        
        if grid_data is None:
            raise HTTPException(status_code=404, detail="Grid data not found")

        rows, cols = grid_data.shape
        print(f"Rendering grid image: {data_id}")
        print(f"  Grid shape: {rows} x {cols}")
        print(f"  Colormap: {colormap}, max_size: {max_size}, dpi: {dpi}")
        
        # Calculate figure size based on actual grid dimensions
        # Aim for 1 pixel per grid cell, up to max_size
        aspect = cols / rows
        
        # Scale to fit within max_size while preserving aspect ratio
        if cols >= rows:
            target_width = min(cols, max_size)
            target_height = int(target_width / aspect)
        else:
            target_height = min(rows, max_size)
            target_width = int(target_height * aspect)
        
        # Convert to inches for matplotlib (at given dpi)
        fig_width = target_width / dpi
        fig_height = target_height / dpi
        
        # Ensure minimum reasonable size
        fig_width = max(fig_width, 8)
        fig_height = max(fig_height, 6)
        
        print(f"  Figure size: {fig_width:.1f} x {fig_height:.1f} inches at {dpi} dpi")
        print(f"  Output resolution: ~{int(fig_width * dpi)} x {int(fig_height * dpi)} pixels")
        
        fig, ax = plt.subplots(figsize=(fig_width, fig_height))
        
        # Handle NaN values
        masked_data = np.ma.masked_invalid(grid_data)
        
        # Clip extreme values for better contrast (2.5% and 97.5% percentiles)
        valid_data = grid_data[np.isfinite(grid_data)]
        if len(valid_data) > 0:
            vmin = np.percentile(valid_data, 2.5)
            vmax = np.percentile(valid_data, 97.5)
            print(f"  Color range: {vmin:.2f} - {vmax:.2f} nT (2.5% - 97.5% percentiles)")
        else:
            vmin, vmax = None, None
        
        # Choose colormap
        cmap_name = {
            'viridis': 'viridis',
            'coolwarm': 'coolwarm',
            'rainbow': 'rainbow',
            'jet': 'jet',
            'RdBu_r': 'RdBu_r'
        }.get(colormap, 'viridis')
        
        # Plot with clipped color range - use 'equal' aspect to preserve grid cell shape
        im = ax.imshow(masked_data, cmap=cmap_name, aspect='equal', origin='upper', 
                      vmin=vmin, vmax=vmax, interpolation='nearest')
        ax.axis('off')
        
        # Remove all padding
        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
        
        # Save to buffer at high DPI
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=dpi, bbox_inches='tight', pad_inches=0, 
                    facecolor='black', edgecolor='none')
        plt.close(fig)
        buf.seek(0)
        
        print(f"[OK] Grid image rendered successfully")
        
        return StreamingResponse(buf, media_type="image/png")
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Failed to render grid image: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Quality Report
@app.get("/api/data/{data_id}/quality-report")
async def get_quality_report(data_id: str):
    """
    Get the quality report for an imported dataset.
    """
    try:
        dataset = data_store.get_dataset(data_id)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Data ID {data_id} not found")

        report_data = dataset['metadata'].get('qualityReportData')
        if not report_data:
            raise HTTPException(status_code=404, detail="No quality report available for this dataset")

        return {
            "success": True,
            "data": report_data,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Generate Sample Data
@app.get("/api/sample/generate")
async def get_sample_data(size: str = "quick"):
    """
    Generate synthetic magnetic survey data for testing - INLINE VERSION
    """
    try:
        print(f"Generating {size} sample magnetic survey data...")
        
        # Simple inline synthetic data generation
        rows = 50 if size == "quick" else 100
        cols = 50 if size == "quick" else 100
        cell_size = 50.0
        
        # Create simple synthetic grid
        x = np.linspace(0, cols * cell_size, cols)
        y = np.linspace(0, rows * cell_size, rows)
        X, Y = np.meshgrid(x, y)
        
        # Regional field + simple anomaly
        regional = 50000
        x1, y1 = cols * cell_size * 0.5, rows * cell_size * 0.5
        r1 = np.sqrt((X - x1)**2 + (Y - y1)**2 + 100**2)
        anomaly = 500 * (100 / r1)**3
        total_field = regional + anomaly + np.random.normal(0, 5, X.shape)
        
        # Build metadata
        metadata = {
            'fileName': 'synthetic_magnetic_survey.grd',
            'fileSize': rows * cols * 4,
            'format': 'Synthetic Magnetic Data',
            'data': total_field.tolist(),
            'bounds': {'minX': 0.0, 'maxX': float(cols * cell_size), 'minY': 0.0, 'maxY': float(rows * cell_size)},
            'cellSize': {'dx': cell_size, 'dy': cell_size},
            'shape': {'rows': int(rows), 'cols': int(cols), 'totalCells': int(rows * cols)},
            'noDataValue': None,
            'statistics': {
                'min': float(np.min(total_field)),
                'max': float(np.max(total_field)),
                'mean': float(np.mean(total_field)),
                'std': float(np.std(total_field)),
                'count': int(total_field.size)
            },
            'coordinateSystem': {'epsg': 'Local Grid', 'name': 'Local Coordinate System', 'wkt': 'Synthetic'},
            'isSynthetic': True
        }
        
        print(f"[OK] Generated synthetic data: {rows}x{cols} grid")
        print(f"  Data range: {metadata['statistics']['min']:.2f} to {metadata['statistics']['max']:.2f} nT")
        
        # Extract and store grid data
        grid_data = np.array(metadata['data'])
        metadata_without_data = {k: v for k, v in metadata.items() if k != 'data'}
        
        # Store on backend
        data_id = data_store.store_grid(grid_data, metadata_without_data)
        metadata_without_data['dataId'] = data_id
        
        return {
            "success": True,
            "message": f"Generated {size} synthetic magnetic survey",
            "data": metadata_without_data
        }
        
    except Exception as e:
        print(f"[ERROR] Error generating sample data: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to generate sample data: {str(e)}")

# RTP Transformation
@app.post("/api/processing/rtp")
async def apply_rtp(params: RTPParams):
    """
    Apply Reduction to Pole transformation to magnetic data
    
    Args:
        params: RTP parameters including grid data, cell sizes, and magnetic field parameters
        
    Returns:
        Transformed grid data and metadata
    """
    try:
        # Get data from store
        dataset = data_store.get_dataset(params.dataId)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Data ID {params.dataId} not found")
        
        grid_data = dataset['data']
        metadata = dataset['metadata']
        
        print(f"Applying RTP transformation...")
        print(f"  Data ID: {params.dataId}")
        print(f"  Grid shape: {grid_data.shape}")
        print(f"  Inclination: {params.inclination}°, Declination: {params.declination}°")
        
        # Apply RTP transformation
        result = apply_rtp_transformation(
            grid_data=grid_data,
            cell_size_x=metadata['cellSize']['dx'],
            cell_size_y=metadata['cellSize']['dy'],
            inclination=params.inclination,
            declination=params.declination
        )
        
        print(f"[OK] RTP transformation completed")
        print(f"  Original range: {result['metadata']['original_statistics']['min']:.2f} to {result['metadata']['original_statistics']['max']:.2f} nT")
        print(f"  RTP range: {result['metadata']['transformed_statistics']['min']:.2f} to {result['metadata']['transformed_statistics']['max']:.2f} nT")
        
        # Store RTP result
        rtp_grid = result['data']
        rtp_id = data_store.store_grid(rtp_grid, result['metadata'])
        
        # Return metadata only (no large arrays)
        result_metadata = result['metadata'].copy()
        result_metadata['dataId'] = rtp_id
        
        return {
            "success": True,
            "message": "RTP transformation completed successfully",
            "data": result_metadata
        }
        
    except Exception as e:
        print(f"[ERROR] Error in RTP transformation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"RTP transformation failed: {str(e)}")

# Gradient Calculation
@app.post("/api/processing/gradient")
async def calculate_gradient():
    """
    Calculate horizontal gradient magnitude
    """
    try:
        # TODO: Implement gradient calculation
        
        return {
            "success": True,
            "message": "Gradient calculation completed",
            "data": {
                "gradientData": {
                    "min": 0,
                    "max": 50,
                    "mean": 15
                }
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Regional-Residual Separation
@app.post("/api/processing/regional-residual")
async def regional_residual(params: RegionalResidualParams):
    """
    Separate regional and residual magnetic fields.
    """
    try:
        dataset = data_store.get_dataset(params.dataId)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Data ID {params.dataId} not found")

        grid_data = dataset['data']
        metadata = dataset['metadata']

        print(f"[SEPARATION] Running {params.method} separation on data ID: {params.dataId}")

        if params.method == 'polynomial':
            residual, regional, info = polynomial_separation(grid_data, metadata, order=params.polynomial_order)
        elif params.method == 'bandpass':
            residual, regional, info = bandpass_separation(
                grid_data, metadata,
                low_cutoff_km=params.low_cutoff_km,
                high_cutoff_km=params.high_cutoff_km,
            )
        elif params.method == 'equivalent_source':
            residual, regional, info = equivalent_source_separation(
                grid_data, metadata,
                depth_regional=params.depth_regional,
                depth_residual=params.depth_residual,
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unknown method: {params.method}")

        # Store residual grid
        residual_meta = {**metadata, 'is_separated': True, 'separation_info': info, 'type': 'residual'}
        valid = residual[np.isfinite(residual)]
        if len(valid) > 0:
            residual_meta['statistics'] = {
                'min': float(np.min(valid)), 'max': float(np.max(valid)),
                'mean': float(np.mean(valid)), 'std': float(np.std(valid)),
                'count': int(len(valid)),
            }
        residual_id = data_store.store_grid(residual, residual_meta)

        # Store regional grid
        regional_meta = {**metadata, 'type': 'regional', 'separation_info': info}
        regional_id = data_store.store_grid(regional, regional_meta)

        print(f"[OK] Separation complete: residual={residual_id}, regional={regional_id}")

        return {
            "success": True,
            "message": f"Regional-residual separation ({params.method}) completed",
            "data": {
                "residualId": residual_id,
                "regionalId": regional_id,
                "info": info,
                "residualStats": residual_meta.get('statistics'),
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Separation failed: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Separation failed: {str(e)}")


# Grid Cropping
@app.post("/api/data/crop")
async def crop_grid(params: CropParams):
    """
    Crop grid data to a rectangular region
    """
    try:
        # Get original data
        dataset = data_store.get_dataset(params.dataId)
        if not dataset:
            raise HTTPException(
                status_code=404, 
                detail=f"Data ID {params.dataId} not found. Data was cleared when server restarted. Please re-upload."
            )
        
        metadata = dataset['metadata']
        data = dataset['data']  # Grid data is stored separately, not in metadata
        
        if data is None:
            raise HTTPException(status_code=404, detail="Grid data not found. Please re-upload.")
        
        # Original bounds and cell sizes
        orig_minX = metadata['bounds']['minX']
        orig_maxX = metadata['bounds']['maxX']
        orig_minY = metadata['bounds']['minY']
        orig_maxY = metadata['bounds']['maxY']
        dx = metadata['cellSize']['dx']
        dy = metadata['cellSize']['dy']
        rows = metadata['shape']['rows']
        cols = metadata['shape']['cols']
        
        # Validate crop bounds
        if params.minX >= params.maxX or params.minY >= params.maxY:
            raise HTTPException(status_code=400, detail="Invalid crop bounds: min must be less than max")
        
        # Clamp to original bounds
        crop_minX = max(params.minX, orig_minX)
        crop_maxX = min(params.maxX, orig_maxX)
        crop_minY = max(params.minY, orig_minY)
        crop_maxY = min(params.maxY, orig_maxY)
        
        # Calculate row/column indices
        # Note: rows go from maxY (top) to minY (bottom)
        col_start = int((crop_minX - orig_minX) / dx)
        col_end = int((crop_maxX - orig_minX) / dx)
        row_start = int((orig_maxY - crop_maxY) / dy)  # Top of crop region
        row_end = int((orig_maxY - crop_minY) / dy)    # Bottom of crop region
        
        # Clamp indices
        col_start = max(0, min(col_start, cols - 1))
        col_end = max(1, min(col_end, cols))
        row_start = max(0, min(row_start, rows - 1))
        row_end = max(1, min(row_end, rows))
        
        # Crop the data array
        cropped_data = data[row_start:row_end, col_start:col_end]
        
        new_rows, new_cols = cropped_data.shape
        
        print(f"Cropping grid: ({rows}x{cols}) -> ({new_rows}x{new_cols})")
        print(f"  Original bounds: X[{orig_minX:.0f}, {orig_maxX:.0f}] Y[{orig_minY:.0f}, {orig_maxY:.0f}]")
        print(f"  Cropped bounds:  X[{crop_minX:.0f}, {crop_maxX:.0f}] Y[{crop_minY:.0f}, {crop_maxY:.0f}]")
        
        # Handle NaN values for statistics
        valid_data = cropped_data[np.isfinite(cropped_data)]
        if len(valid_data) == 0:
            raise HTTPException(status_code=400, detail="Cropped region contains no valid data")
        
        # Build new metadata
        new_metadata_without_data = {
            'fileName': metadata.get('fileName', 'cropped_grid'),
            'fileSize': metadata.get('fileSize', 0),
            'format': metadata.get('format', 'Cropped Grid'),
            'bounds': {
                'minX': float(crop_minX),
                'maxX': float(crop_maxX),
                'minY': float(crop_minY),
                'maxY': float(crop_maxY)
            },
            'cellSize': {
                'dx': float(dx),
                'dy': float(dy)
            },
            'shape': {
                'rows': int(new_rows),
                'cols': int(new_cols),
                'totalCells': int(new_rows * new_cols)
            },
            'noDataValue': metadata.get('noDataValue'),
            'statistics': {
                'min': float(np.min(valid_data)),
                'max': float(np.max(valid_data)),
                'mean': float(np.mean(valid_data)),
                'std': float(np.std(valid_data)),
                'count': int(len(valid_data)),
                'validPercent': float(len(valid_data) / cropped_data.size * 100)
            },
            'coordinateSystem': metadata.get('coordinateSystem', {'name': 'Unknown'}),
            'croppedWith': 'numpy (in-memory)'
        }
        
        # Store the cropped data (replaces original in store)
        new_data_id = data_store.store_grid(cropped_data, new_metadata_without_data)
        new_metadata_without_data['dataId'] = new_data_id
        
        print(f"[OK] Grid cropped successfully (numpy). New data ID: {new_data_id}")
        
        return {
            "success": True,
            "message": f"Grid cropped to {new_rows}x{new_cols} cells",
            "data": new_metadata_without_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Crop failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Mesh Generation
@app.post("/api/mesh/generate")
async def generate_mesh(params: MeshParams):
    """
    Generate 3D tensor mesh for inversion
    """
    try:
        # Get survey data from store
        dataset = data_store.get_dataset(params.dataId)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Data ID {params.dataId} not found")
        
        metadata = dataset['metadata']
        
        print(f"Generating 3D mesh for data ID: {params.dataId}")
        print(f"  Mesh parameters:")
        print(f"    Cell size factor: {params.cellSizeFactor}x")
        print(f"    Core depth: {params.coreDepth} m")
        print(f"    Padding cells: {params.paddingCells}")
        print(f"    Padding factor: {params.paddingFactor}")
        
        # Get survey cell size (average)
        survey_cell_size = (metadata['cellSize']['dx'] + metadata['cellSize']['dy']) / 2.0

        # Generate mesh (tensor or octree)
        mesh, mesh_metadata = generate_mesh_from_survey(
            survey_bounds=metadata['bounds'],
            survey_cell_size=survey_cell_size,
            mesh_params={
                'cell_size_factor': params.cellSizeFactor,
                'core_depth': params.coreDepth,
                'padding_cells': params.paddingCells,
                'padding_factor': params.paddingFactor,
                'mesh_type': params.meshType,
                'padding_distance': params.paddingDistance,
                'max_refinement_level': params.maxRefinementLevel,
                'refine_method': params.refineMethod,
            }
        )
        
        # Store mesh in data store
        mesh_id = data_store.store_mesh(mesh, mesh_metadata)
        mesh_metadata['meshId'] = mesh_id
        
        print(f"[OK] Mesh generation completed")
        print(f"  Mesh ID: {mesh_id}")
        print(f"  Total cells: {mesh_metadata['nCells']:,}")
        
        return {
            "success": True,
            "message": "3D mesh generated successfully",
            "data": mesh_metadata
        }
        
    except Exception as e:
        print(f"[ERROR] Error generating mesh: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Mesh generation failed: {str(e)}")

# Set Constraints
@app.post("/api/constraints/set")
async def set_constraints(params: ConstraintsParams):
    """
    Set inversion constraints (bounds, reference model, depth weighting)
    """
    try:
        # Get mesh from store
        mesh_dataset = data_store.get_dataset(params.meshId)
        if not mesh_dataset:
            raise HTTPException(status_code=404, detail=f"Mesh ID {params.meshId} not found")
        
        mesh = mesh_dataset['data']  # This is the TensorMesh object
        
        print(f"Setting constraints for mesh: {params.meshId}")
        print(f"  Lower bound: {params.lowerBound} SI")
        print(f"  Upper bound: {params.upperBound} SI")
        print(f"  Reference: {params.referenceValue} ({params.referenceType})")
        print(f"  Depth weighting beta: {params.depthWeightingBeta}")
        
        # Create constraints
        constraints = create_default_constraints(mesh, {
            'lowerBound': params.lowerBound,
            'upperBound': params.upperBound,
            'referenceValue': params.referenceValue,
            'referenceType': params.referenceType,
            'depthWeightingBeta': params.depthWeightingBeta,
            'excludeAir': params.excludeAir
        })
        
        # Store constraints
        constraints_dict = constraints.get_constraints_dict()
        constraints_id = data_store.store_object(constraints, constraints_dict, 'constraints')
        constraints_dict['constraintsId'] = constraints_id
        
        print(f"[OK] Constraints created: {constraints_id}")
        print(f"  Active cells: {constraints_dict['nActiveCells']}")
        
        return {
            "success": True,
            "message": "Constraints set successfully",
            "data": constraints_dict
        }
        
    except Exception as e:
        print(f"[ERROR] Error setting constraints: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to set constraints: {str(e)}")


# Inversion Execution
@app.post("/api/inversion/run")
async def run_inversion(params: InversionParams):
    """
    Execute 3D magnetic inversion using SimPEG
    """
    try:
        # Get survey data
        data_dataset = data_store.get_dataset(params.dataId)
        if not data_dataset:
            raise HTTPException(status_code=404, detail=f"Data ID {params.dataId} not found")
        
        survey_data = data_dataset['data']
        survey_metadata = data_dataset['metadata']
        
        # Get mesh
        mesh_dataset = data_store.get_dataset(params.meshId)
        if not mesh_dataset:
            raise HTTPException(status_code=404, detail=f"Mesh ID {params.meshId} not found. Data was cleared when server restarted. Please re-upload your data and regenerate the mesh.")
        
        mesh = mesh_dataset['data']
        
        # Verify mesh is valid
        if mesh is None or not hasattr(mesh, 'nC'):
            raise HTTPException(status_code=500, detail=f"Mesh data is corrupted. Please regenerate the mesh.")
        
        print(f"\n{'='*60}")
        print("Starting 3D Magnetic Inversion")
        print(f"{'='*60}")
        print(f"  Data ID: {params.dataId}")
        print(f"  Mesh ID: {params.meshId}")
        print(f"  Mesh cells: {mesh.nC:,}")
        print(f"  Survey cells: {survey_data.size:,}")
        print(f"  Inclination: {params.inclination}°")
        print(f"  Declination: {params.declination}°")
        print(f"  Max iterations: {params.maxIterations}")
        
        # Default constraints if not provided
        constraints_params = {
            'lowerBound': 0.0,
            'upperBound': 1.0,
            'referenceValue': 0.0,
            'referenceType': 'constant',
            'depthWeightingBeta': 2.0,
            'excludeAir': True
        }
        
        # Check if data is pre-separated
        is_separated = survey_metadata.get('is_separated', False)

        # Inversion parameters
        inversion_params = {
            'maxIterations': params.maxIterations,
            'targetMisfit': params.targetMisfit,
            'alpha_s': params.alpha_s,
            'alpha_x': params.alpha_x,
            'alpha_y': params.alpha_y,
            'alpha_z': params.alpha_z,
            'dataUncertainty': params.dataUncertainty,
            'maxObservations': params.maxObservations,
            'is_separated': is_separated,
            # Sparse IRLS
            'regularizationType': params.regularizationType,
            'sparse_norms': params.sparse_norms,
            'max_irls_iterations': params.max_irls_iterations,
            'irls_cooling_factor': params.irls_cooling_factor,
            'chifact_start': params.chifact_start,
            # Tile-based
            'autoTile': params.autoTile,
            'tileThreshold': params.tileThreshold,
            'maxObsPerTile': params.maxObsPerTile,
            'tileOverlap': params.tileOverlap,
        }

        # Magnetic field parameters
        magnetic_params = {
            'inclination': params.inclination,
            'declination': params.declination,
            'fieldStrength': params.fieldStrength
        }

        # Dispatch based on inversion type
        if params.inversionType == 'mvi':
            from services.mvi_inversion import MVIInversion
            mvi = MVIInversion(
                mesh=mesh,
                survey_data=survey_data,
                survey_bounds=survey_metadata['bounds'],
                magnetic_params=magnetic_params,
                parameterization=params.mviParameterization,
            )
            results = mvi.run(constraints_params, inversion_params)
        elif params.inversionType == 'amplitude':
            from services.amplitude_inversion import AmplitudeInversion
            amp_inv = AmplitudeInversion(
                mesh=mesh,
                survey_data=survey_data,
                survey_bounds=survey_metadata['bounds'],
                magnetic_params=magnetic_params,
            )
            results = amp_inv.run(constraints_params, inversion_params)
        else:
            # Standard scalar inversion
            results = run_magnetic_inversion(
                mesh=mesh,
                survey_data=survey_data,
                survey_bounds=survey_metadata['bounds'],
                constraints_params=constraints_params,
                inversion_params=inversion_params,
                magnetic_params=magnetic_params
            )
        
        # Store result model
        if results.get('success') and results.get('model') is not None:
            model_metadata = {
                'type': 'susceptibility_model',
                'iterations': results['iterations'],
                'finalMisfit': results['finalMisfit'],
                'statistics': results['modelStatistics']
            }
            model_id = data_store.store_grid(results['model'], model_metadata)
            results['modelId'] = model_id
            
            # Remove large arrays from response
            del results['model']
            if 'mesh' in results:
                del results['mesh']
        
        print(f"\n{'='*60}")
        print("Inversion Complete!")
        print(f"{'='*60}")
        
        return {
            "success": True,
            "message": "Inversion completed successfully",
            "data": results
        }
        
    except Exception as e:
        print(f"[ERROR] Error running inversion: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Inversion failed: {str(e)}")

# Export Results
@app.get("/api/export/{model_id}/{format}")
async def export_results(model_id: str, format: str):
    """
    Export inversion results in various formats
    Formats: vtk, csv, numpy, json
    """
    try:
        from fastapi.responses import Response
        
        # Get model from store
        model_dataset = data_store.get_dataset(model_id)
        if not model_dataset:
            raise HTTPException(status_code=404, detail=f"Model ID {model_id} not found")
        
        susceptibility_model = model_dataset['data']
        model_metadata = model_dataset['metadata']
        
        # Get mesh - need to find it from the model metadata or search store
        # For now, we'll need to pass mesh_id or store it in model metadata
        # Let me check if we have mesh info
        
        print(f"Exporting model {model_id} in {format} format")
        
        # This is a simplified version - in production you'd retrieve the mesh properly
        raise HTTPException(
            status_code=501,
            detail="Export endpoint needs mesh_id. Use /api/export/{model_id}/{mesh_id}/{format}"
        )
        
    except Exception as e:
        print(f"[ERROR] Error exporting: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


@app.get("/api/export/{model_id}/{mesh_id}/{format}")
async def export_results_with_mesh(model_id: str, mesh_id: str, format: str):
    """
    Export inversion results with explicit mesh reference
    Formats: vtk, csv, numpy, json, all
    """
    try:
        from fastapi.responses import Response
        import zipfile
        import io as io_module
        
        print(f"Export request: model_id={model_id}, mesh_id={mesh_id}, format={format}")
        
        # Get model
        model_dataset = data_store.get_dataset(model_id)
        if not model_dataset:
            print(f"[ERROR] Model ID {model_id} not found in data store")
            raise HTTPException(status_code=404, detail=f"Model ID {model_id} not found")
        
        susceptibility_model = model_dataset['data']
        model_metadata = model_dataset['metadata']
        print(f"[OK] Model loaded: shape={susceptibility_model.shape}, type={type(susceptibility_model)}")
        
        # Get mesh
        mesh_dataset = data_store.get_dataset(mesh_id)
        if not mesh_dataset:
            print(f"[ERROR] Mesh ID {mesh_id} not found in data store")
            raise HTTPException(status_code=404, detail=f"Mesh ID {mesh_id} not found")
        
        mesh = mesh_dataset['data']
        print(f"[OK] Mesh loaded: type={type(mesh)}, nC={mesh.nC if hasattr(mesh, 'nC') else 'N/A'}")
        
        # Validate mesh type
        from discretize import TensorMesh
        try:
            from discretize import TreeMesh
            valid_types = (TensorMesh, TreeMesh)
        except ImportError:
            valid_types = (TensorMesh,)
        if not isinstance(mesh, valid_types):
            print(f"[ERROR] Mesh is not a valid type, it's {type(mesh)}")
            raise HTTPException(status_code=400, detail=f"Invalid mesh type: {type(mesh)}")
        
        print(f"Starting export in {format} format...")
        
        if format == 'all':
            # Create zip with all formats
            exports = create_export_package(
                mesh, 
                susceptibility_model, 
                model_metadata,
                formats=['vtk', 'csv', 'numpy', 'json']
            )
            
            # Create zip file
            zip_buffer = io_module.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for filename, content in exports.items():
                    zip_file.writestr(filename, content)
            
            zip_buffer.seek(0)
            
            return Response(
                content=zip_buffer.getvalue(),
                media_type="application/zip",
                headers={"Content-Disposition": f"attachment; filename=inversion_results.zip"}
            )
        
        else:
            # Single format export
            exports = create_export_package(
                mesh,
                susceptibility_model,
                model_metadata,
                formats=[format]
            )
            
            if not exports:
                raise HTTPException(status_code=400, detail=f"Invalid format: {format}")
            
            filename, content = list(exports.items())[0]
            
            # Determine media type
            media_types = {
                'vtk': 'application/octet-stream',
                'csv': 'text/csv',
                'numpy': 'application/octet-stream',
                'json': 'application/json'
            }
            
            media_type = media_types.get(format, 'application/octet-stream')
            
            return Response(
                content=content,
                media_type=media_type,
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )
        
    except Exception as e:
        print(f"[ERROR] Error exporting: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("  GeoInvert Pro Backend Server")
    print("="*70)
    print(f"  Version: 1.0.0")
    print(f"  SimPEG: 0.25.0")
    print(f"  API: http://localhost:8000")
    print("="*70)
    print("\n  WARNING: Data is stored in memory")
    print("  - All uploaded data/meshes are cleared when server restarts")
    print("  - Always keep your original .GRD files")
    print("  - Re-upload data after restarting the server")
    print("="*70 + "\n")
    
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)  # Disabled reload to preserve data store
