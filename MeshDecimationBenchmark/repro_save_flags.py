import pymeshlab
import numpy as np
import pyvista as pv

filename = "test_scalar_save_flag.ply"

coords = np.array([[0,0,0], [1,0,0], [0,1,0]], dtype=float)
faces = np.array([[0,1,2]], dtype=int)
scalars = np.array([0.1, 0.5, 0.9], dtype=float)

m = pymeshlab.Mesh(vertex_matrix=coords, face_matrix=faces, v_scalar_array=scalars)
ms = pymeshlab.MeshSet()
ms.add_mesh(m)

# Try with explicit flags
try:
    print("Attempting to save with save_vertex_quality=True...")
    ms.save_current_mesh(filename, save_vertex_quality=True)
    mesh = pv.read(filename)
    print("PyVista Point Data (Quality):", mesh.point_data.keys())
except Exception as e:
    print("Failed with save_vertex_quality:", e)

try:
    print("Attempting to save with save_vertex_scalar=True...")
    ms.save_current_mesh(filename, save_vertex_scalar=True)
    mesh = pv.read(filename)
    print("PyVista Point Data (Scalar):", mesh.point_data.keys())
except Exception as e:
    print("Failed with save_vertex_scalar:", e)
