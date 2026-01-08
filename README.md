# GeoInvert Pro
**3D Magnetic Inversion Software**

Version 1.0 - Web-Based Prototype

## Overview

GeoInvert Pro is a desktop application designed to democratize 3D magnetic inversion modeling for geophysicists, exploration geologists, and mineral prospectors. This prototype provides a web-based interface with a Python backend powered by SimPEG.

## Project Structure

```
geoinvert-pro/
├── frontend/          # React + Three.js web application
├── backend/           # Python FastAPI + SimPEG service
└── README.md          # This file
```

## Quick Start

### Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# or: source venv/bin/activate # Linux/Mac
pip install -r requirements.txt
python app.py
```

Backend will run at: `http://localhost:8000`

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend will run at: `http://localhost:5173`

## Features

- ✅ No-Code Interface for 3D inversion
- ✅ Smart geological constraints editor
- ✅ Real-time 3D visualization with Three.js
- ✅ Multiple data format support (Geosoft, ER Mapper, XYZ, CSV)
- ✅ Export to VTK, UBC-GIF, Geosoft formats

## Technology Stack

**Frontend:**
- React 18
- Vite (build tool)
- Three.js + React Three Fiber (3D visualization)
- Tailwind CSS (styling)
- Zustand (state management)

**Backend:**
- Python 3.9+
- FastAPI (REST API)
- SimPEG (geophysical inversion)
- NumPy, SciPy (numerical computing)
- PyVista (3D mesh export)

## System Requirements

**Minimum:**
- 4-core processor, 2.5 GHz
- 8 GB RAM
- 10 GB free storage
- Modern web browser (Chrome, Firefox, Edge)

**Recommended:**
- 8-core processor, 3.0+ GHz
- 32 GB RAM
- SSD with 50+ GB
- NVIDIA CUDA-capable GPU

## License

Proprietary - All Rights Reserved

## Contact

For support and inquiries, please contact the development team.
