import pymeshlab
import numpy as np
import pyvista as pv
import os

filename = "test_scalar_save.ply"

coords = np.array([[0,0,0], [1,0,0], [0,1,0]], dtype=float)
faces = np.array([[0,1,2]], dtype=int)
scalars = np.array([0.1, 0.5, 0.9], dtype=float)

m = pymeshlab.Mesh(vertex_matrix=coords, face_matrix=faces, v_scalar_array=scalars)
ms = pymeshlab.MeshSet()
ms.add_mesh(m)
ms.save_current_mesh(filename)

print("Saved", filename)

# Check with PyVista
mesh = pv.read(filename)
print("PyVista Point Data:", mesh.point_data.keys())
