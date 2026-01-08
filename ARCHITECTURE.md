# GeoInvert Pro - Technical Architecture

## System Overview

GeoInvert Pro is a web-based prototype for 3D magnetic inversion modeling, built with a modern React frontend and Python backend architecture.

## Technology Stack

### Frontend (React SPA)

| Component | Technology | Purpose |
|-----------|------------|---------|
| Framework | React 18 | UI components and state management |
| Build Tool | Vite | Fast development and optimized builds |
| 3D Rendering | Three.js + React Three Fiber | Interactive 3D visualization |
| Styling | Tailwind CSS | Utility-first styling system |
| State Management | Zustand | Lightweight global state |
| HTTP Client | Axios | API communication |
| Plotting | Plotly.js | 2D charts and convergence plots |

### Backend (Python REST API)

| Component | Technology | Purpose |
|-----------|------------|---------|
| API Framework | FastAPI | High-performance async REST API |
| Inversion Engine | SimPEG 0.20+ | Geophysical inversion algorithms |
| Mesh Generation | discretize | Octree mesh structures |
| Scientific Computing | NumPy, SciPy | Numerical operations |
| 3D Export | PyVista, VTK | Mesh export and visualization |
| Geospatial | rasterio, geopandas | Data format handling |

## Application Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Project    │  │     Data     │  │  Parameter   │     │
│  │  Navigator   │  │    Canvas    │  │     Dock     │     │
│  │  (Zustand)   │  │   (2D Map)   │  │   (Forms)    │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │            3D Viewport (Three.js)                    │  │
│  │  • Mesh Visualization  • Iso-surfaces  • Slicing    │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          Console Output (Logs & Progress)            │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ REST API (HTTP/JSON)
                         │ CORS enabled for localhost
                         │
┌────────────────────────▼────────────────────────────────────┐
│                  Backend (FastAPI)                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  API Endpoints:                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ POST /api/data/import          File upload         │   │
│  │ POST /api/processing/rtp       RTP transform       │   │
│  │ POST /api/processing/gradient  Gradient calc       │   │
│  │ POST /api/mesh/generate        Octree mesh         │   │
│  │ POST /api/inversion/run        SimPEG inversion    │   │
│  │ GET  /api/export/vtk           VTK export          │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Processing Layer:                                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ SimPEG   │ discretize  │ NumPy/SciPy │ PyVista    │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Workflow Pipeline

### Phase 1: Data Import
1. User uploads file via frontend
2. POST request to `/api/data/import`
3. Backend validates format and extent
4. Returns data summary and statistics
5. Frontend updates Project Navigator

### Phase 2: RTP & Gradient
1. User clicks "Apply RTP" button
2. POST to `/api/processing/rtp`
3. Backend applies Reduction to Pole
4. POST to `/api/processing/gradient`
5. Backend calculates horizontal gradients
6. Results displayed on Data Canvas

### Phase 3: Mesh Generation
1. User configures mesh parameters
2. POST to `/api/mesh/generate` with params
3. Backend uses `discretize` to create octree
4. Returns mesh statistics
5. 3D preview shown in Viewport

### Phase 4: Constraints
1. User defines constraints in Data Canvas
2. Constraints stored in Zustand state
3. Sent with inversion request

### Phase 5: Inversion
1. User clicks "Run Inversion"
2. POST to `/api/inversion/run`
3. Backend runs SimPEG inversion
4. Periodic progress updates (WebSocket/polling)
5. Final results returned

### Phase 6: Visualization & Export
1. Results loaded into 3D Viewport
2. Interactive iso-surfaces rendered
3. User can export via `/api/export/vtk`

## State Management

### Frontend State (Zustand)

```javascript
{
  currentPhase: 'import' | 'rtp' | 'mesh' | 'constraints' | 'inversion' | 'visualization',
  projectName: string,
  surveyData: object | null,
  demData: object | null,
  rtpData: object | null,
  gradientData: object | null,
  mesh: object | null,
  meshParams: {
    depthExtent: number,
    depthExpansion: number,
    surfaceCellSize: number | 'auto'
  },
  constraints: array,
  inversionParams: {
    mode: 'unconstrained' | 'soft' | 'hard',
    regularization: 'smooth' | 'compact' | 'sparse',
    maxIterations: number,
    targetMisfit: number
  },
  inversionResult: object | null,
  logs: array
}
```

## File Structure

```
geoinvert-pro/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Header.jsx
│   │   │   ├── ProjectNavigator.jsx
│   │   │   ├── DataCanvas.jsx
│   │   │   ├── Viewport3D.jsx
│   │   │   ├── ParameterDock.jsx
│   │   │   ├── ConsoleOutput.jsx
│   │   │   └── WizardModal.jsx
│   │   ├── store/
│   │   │   └── appStore.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   └── services/          (future)
│       ├── data_import.py
│       ├── rtp_processing.py
│       ├── mesh_generation.py
│       └── inversion.py
│
├── README.md
├── QUICKSTART.md
├── ARCHITECTURE.md
└── .gitignore
```

## Data Flow Example

### Mesh Generation Flow

1. **Frontend**: User modifies mesh parameters in `ParameterDock`
2. **State**: `updateMeshParams()` updates Zustand store
3. **Frontend**: User clicks "Generate Mesh" button
4. **HTTP**: POST request to `/api/mesh/generate` with params
5. **Backend**: FastAPI receives request
6. **Backend**: Validates parameters using Pydantic model
7. **Backend**: Calls `discretize` library to create octree mesh
8. **Backend**: Returns mesh metadata (cell count, bounds, etc.)
9. **Frontend**: Updates state with `setMesh()`
10. **Frontend**: Console logs success message
11. **Frontend**: 3D Viewport renders mesh preview

## Performance Considerations

### Frontend Optimization
- Lazy loading of 3D meshes (LOD)
- Canvas rendering throttling
- Debounced parameter updates
- Virtual scrolling for large log lists

### Backend Optimization
- Async file processing
- Chunked data responses for large datasets
- Caching of intermediate results
- Optional GPU acceleration (CuPy)

## Security Notes

### Current (Development)
- CORS enabled for `localhost:5173`
- No authentication required
- File uploads accepted without validation

### Production TODO
- Add JWT authentication
- Implement file type/size validation
- Rate limiting on API endpoints
- HTTPS only
- Environment-based CORS configuration

## Future Enhancements

### Phase 2 (Post-MVP)
- [ ] WebSocket for real-time inversion progress
- [ ] Constraint drawing tools on Data Canvas
- [ ] Interactive drillhole overlay
- [ ] Depth slice animation export

### Phase 3 (Advanced Features)
- [ ] Gravity inversion support
- [ ] Joint mag-grav inversion
- [ ] User authentication and project saves
- [ ] Cloud deployment support
- [ ] GPU acceleration option

## Dependencies Graph

```
Frontend Dependencies:
react → react-dom
  ├─> @react-three/fiber → three
  ├─> @react-three/drei
  ├─> zustand
  ├─> axios
  └─> plotly.js

Backend Dependencies:
fastapi → uvicorn
  ├─> SimPEG → discretize
  │     ├─> numpy
  │     └─> scipy
  ├─> pyvista → vtk
  └─> rasterio → geopandas
```

## Development Workflow

1. **Feature Branch**: Create branch for new feature
2. **Frontend**: Develop UI components with mock data
3. **Backend**: Implement API endpoint with actual processing
4. **Integration**: Connect frontend to backend API
5. **Testing**: Manual testing + console logging
6. **Documentation**: Update ARCHITECTURE.md
7. **Merge**: PR review and merge to main

## Deployment Strategy (Future)

### Development
- Frontend: `npm run dev` (localhost:5173)
- Backend: `python app.py` (localhost:8000)

### Production
- Frontend: Static build → Netlify/Vercel
- Backend: Docker container → Cloud Run/Heroku
- Reverse proxy: Nginx routing `/api` to backend

---

*Last Updated: January 2026*
