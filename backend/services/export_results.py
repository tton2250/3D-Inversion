"""
Export inversion results to various formats
"""

import numpy as np
from typing import Dict, Optional
from discretize import TensorMesh
from discretize.base import BaseMesh
import io
import json


def export_to_vtk(
    mesh: BaseMesh,
    susceptibility_model: np.ndarray,
    filename: str = "inversion_result"
) -> bytes:
    """
    Export inversion results to VTK format for ParaView.
    Supports both TensorMesh (RectilinearGrid) and TreeMesh (UnstructuredGrid).

    Args:
        mesh: TensorMesh or TreeMesh object
        susceptibility_model: 1D array of susceptibility values
        filename: Output filename (without extension)

    Returns:
        VTK file content as bytes
    """
    try:
        # Use mesh.to_vtk() which works for both TensorMesh and TreeMesh
        vtk_obj = mesh.to_vtk()
        vtk_obj.cell_data['Susceptibility_SI'] = susceptibility_model

        import pyvista as pv
        import tempfile
        import os

        dataset = pv.wrap(vtk_obj)
        with tempfile.NamedTemporaryFile(suffix='.vtk', delete=False) as tmp:
            tmp_path = tmp.name
        try:
            dataset.save(tmp_path, binary=False)
            with open(tmp_path, 'rb') as f:
                vtk_bytes = f.read()
            return vtk_bytes
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    except Exception as e:
        print(f"mesh.to_vtk() export failed: {e}, falling back to ASCII VTK")
        if isinstance(mesh, TensorMesh):
            return export_to_vtk_ascii(mesh, susceptibility_model)
        # For TreeMesh without pyvista, use CSV fallback
        return export_to_csv(mesh, susceptibility_model)


def export_to_vtk_ascii(
    mesh: TensorMesh,
    susceptibility_model: np.ndarray
) -> bytes:
    """
    Export to ASCII VTK format (legacy, but widely compatible)
    """
    nx, ny, nz = mesh.shape_cells
    
    # Create VTK file content
    vtk_content = []
    vtk_content.append("# vtk DataFile Version 3.0")
    vtk_content.append("GeoInvert Pro - Magnetic Inversion Result")
    vtk_content.append("ASCII")
    vtk_content.append("DATASET RECTILINEAR_GRID")
    vtk_content.append(f"DIMENSIONS {nx+1} {ny+1} {nz+1}")
    
    # X coordinates
    nodes_x = np.insert(np.cumsum(mesh.h[0]), 0, 0) + mesh.x0[0]
    vtk_content.append(f"X_COORDINATES {len(nodes_x)} float")
    vtk_content.append(" ".join([f"{x:.6f}" for x in nodes_x]))
    
    # Y coordinates
    nodes_y = np.insert(np.cumsum(mesh.h[1]), 0, 0) + mesh.x0[1]
    vtk_content.append(f"Y_COORDINATES {len(nodes_y)} float")
    vtk_content.append(" ".join([f"{y:.6f}" for y in nodes_y]))
    
    # Z coordinates
    nodes_z = np.insert(np.cumsum(mesh.h[2]), 0, 0) + mesh.x0[2]
    vtk_content.append(f"Z_COORDINATES {len(nodes_z)} float")
    vtk_content.append(" ".join([f"{z:.6f}" for z in nodes_z]))
    
    # Cell data
    vtk_content.append(f"CELL_DATA {mesh.nC}")
    vtk_content.append("SCALARS Susceptibility_SI float 1")
    vtk_content.append("LOOKUP_TABLE default")
    for value in susceptibility_model:
        vtk_content.append(f"{value:.8e}")
    
    return "\n".join(vtk_content).encode('utf-8')


def export_to_csv(
    mesh: BaseMesh,
    susceptibility_model: np.ndarray
) -> bytes:
    """
    Export to CSV format with cell centers and susceptibility values
    """
    cell_centers = mesh.cell_centers
    
    # Create CSV content
    csv_lines = []
    csv_lines.append("X,Y,Z,Susceptibility_SI")
    
    for i, (x, y, z) in enumerate(cell_centers):
        csv_lines.append(f"{x:.6f},{y:.6f},{z:.6f},{susceptibility_model[i]:.8e}")
    
    return "\n".join(csv_lines).encode('utf-8')


def export_to_numpy(
    mesh: BaseMesh,
    susceptibility_model: np.ndarray,
    include_mesh: bool = True
) -> bytes:
    """
    Export to compressed NumPy format (.npz).
    For TreeMesh, stores serialized mesh for reconstruction.
    """
    buffer = io.BytesIO()

    data_dict = {
        'susceptibility': susceptibility_model,
        'cell_centers': mesh.cell_centers,
    }

    if include_mesh:
        if isinstance(mesh, TensorMesh):
            data_dict.update({
                'mesh_type': 'tensor',
                'mesh_shape': mesh.shape_cells,
                'mesh_h0': mesh.h[0],
                'mesh_h1': mesh.h[1],
                'mesh_h2': mesh.h[2],
                'mesh_x0': mesh.x0,
            })
        else:
            # TreeMesh — store serialized form
            try:
                serialized = mesh.serialize()
                data_dict['mesh_type'] = 'octree'
                data_dict['mesh_serialized'] = np.void(str(serialized).encode('utf-8'))
            except Exception:
                data_dict['mesh_type'] = 'unknown'
            data_dict['mesh_x0'] = mesh.x0

    np.savez_compressed(buffer, **data_dict)
    buffer.seek(0)

    return buffer.getvalue()


def export_metadata_json(
    inversion_results: Dict,
    mesh_info: Dict
) -> bytes:
    """
    Export inversion metadata as JSON
    """
    metadata = {
        'inversionResults': inversion_results,
        'meshInfo': mesh_info,
        'exportedAt': str(np.datetime64('now'))
    }
    
    return json.dumps(metadata, indent=2).encode('utf-8')


def export_mvi_to_vtk(
    mesh: BaseMesh,
    mvi_model: np.ndarray,
    n_cells: int,
) -> bytes:
    """
    Export MVI results to VTK with multiple scalar fields.

    Args:
        mesh: Mesh object
        mvi_model: 3*nC array (Mx, My, Mz concatenated)
        n_cells: Number of mesh cells
    """
    mx = mvi_model[:n_cells]
    my = mvi_model[n_cells:2*n_cells]
    mz = mvi_model[2*n_cells:3*n_cells]
    amplitude = np.sqrt(mx**2 + my**2 + mz**2)
    inclination = np.degrees(np.arctan2(mz, np.sqrt(mx**2 + my**2)))
    declination = np.degrees(np.arctan2(my, mx))

    try:
        vtk_obj = mesh.to_vtk()
        vtk_obj.cell_data['Mx'] = mx
        vtk_obj.cell_data['My'] = my
        vtk_obj.cell_data['Mz'] = mz
        vtk_obj.cell_data['Amplitude'] = amplitude
        vtk_obj.cell_data['Inclination'] = inclination
        vtk_obj.cell_data['Declination'] = declination

        import pyvista as pv
        import tempfile
        import os

        dataset = pv.wrap(vtk_obj)
        with tempfile.NamedTemporaryFile(suffix='.vtk', delete=False) as tmp:
            tmp_path = tmp.name
        try:
            dataset.save(tmp_path, binary=False)
            with open(tmp_path, 'rb') as f:
                return f.read()
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except Exception as e:
        print(f"MVI VTK export failed: {e}, falling back to CSV")
        csv_lines = ["X,Y,Z,Mx,My,Mz,Amplitude,Inclination,Declination"]
        cc = mesh.cell_centers
        for i in range(n_cells):
            csv_lines.append(
                f"{cc[i,0]:.6f},{cc[i,1]:.6f},{cc[i,2]:.6f},"
                f"{mx[i]:.8e},{my[i]:.8e},{mz[i]:.8e},"
                f"{amplitude[i]:.8e},{inclination[i]:.4f},{declination[i]:.4f}"
            )
        return "\n".join(csv_lines).encode('utf-8')


def create_export_package(
    mesh: BaseMesh,
    susceptibility_model: np.ndarray,
    inversion_results: Dict,
    formats: list = ['vtk', 'csv', 'numpy', 'json']
) -> Dict[str, bytes]:
    """
    Create a package with multiple export formats
    
    Returns:
        Dictionary mapping filenames to file contents (bytes)
    """
    exports = {}
    
    if 'vtk' in formats:
        exports['inversion_result.vtk'] = export_to_vtk(mesh, susceptibility_model)
    
    if 'csv' in formats:
        exports['inversion_result.csv'] = export_to_csv(mesh, susceptibility_model)
    
    if 'numpy' in formats:
        exports['inversion_result.npz'] = export_to_numpy(mesh, susceptibility_model)
    
    if 'json' in formats:
        mesh_info = {
            'nCells': int(mesh.nC),
            'shape': [int(x) for x in mesh.shape_cells],
            'bounds': {
                'x': [float(mesh.x0[0]), float(mesh.x0[0] + mesh.h[0].sum())],
                'y': [float(mesh.x0[1]), float(mesh.x0[1] + mesh.h[1].sum())],
                'z': [float(mesh.x0[2]), float(mesh.x0[2] + mesh.h[2].sum())]
            }
        }
        exports['inversion_metadata.json'] = export_metadata_json(inversion_results, mesh_info)
    
    return exports


def export_horizontal_slice(
    mesh: BaseMesh,
    susceptibility_model: np.ndarray,
    z_level: float = -100.0,
    format: str = 'csv'
) -> bytes:
    """
    Export a horizontal slice at a given Z level
    
    Args:
        mesh: TensorMesh
        susceptibility_model: Susceptibility values
        z_level: Z coordinate for slice (e.g., -100 for 100m depth)
        format: 'csv' or 'vtk'
    """
    # Find cells near the requested Z level
    cell_centers = mesh.cell_centers
    z_coords = cell_centers[:, 2]
    
    # Find closest Z level
    z_tolerance = mesh.h[2].min() / 2
    slice_mask = np.abs(z_coords - z_level) < z_tolerance
    
    if not slice_mask.any():
        raise ValueError(f"No cells found near Z={z_level}. Try a different depth.")
    
    # Extract slice data
    slice_centers = cell_centers[slice_mask]
    slice_susceptibility = susceptibility_model[slice_mask]
    
    if format == 'csv':
        csv_lines = []
        csv_lines.append("X,Y,Z,Susceptibility_SI")
        for i, (x, y, z) in enumerate(slice_centers):
            csv_lines.append(f"{x:.6f},{y:.6f},{z:.6f},{slice_susceptibility[i]:.8e}")
        return "\n".join(csv_lines).encode('utf-8')
    
    else:
        raise ValueError(f"Format {format} not supported for slices")
