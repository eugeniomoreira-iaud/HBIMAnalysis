import pymeshlab
import numpy as np
import pyvista as pv

filename = "test_pyvista_save.ply"

# Create Mesh with scalar
coords = np.array([[0,0,0], [1,0,0], [0,1,0]], dtype=float)
faces = np.array([[0,1,2]], dtype=int)
scalars = np.array([0.1, 0.5, 0.9], dtype=float)

m = pymeshlab.Mesh(vertex_matrix=coords, face_matrix=faces, v_scalar_array=scalars)
ms = pymeshlab.MeshSet()
ms.add_mesh(m)

# Run Smoothing
print("Running smoothing...")
ms.apply_filter('apply_scalar_smoothing_per_vertex')

# Extract back
m_out = ms.current_mesh()
smoothed_scalars = m_out.vertex_scalar_array()
verts = m_out.vertex_matrix()
faces_out = m_out.face_matrix()

print("Smoothed scalars max:", smoothed_scalars.max())

# Create PyVista Mesh
# PyVista expects faces as [n, v1, v2, v3] flattened or similar
# Standard way: cell array
# For simple triangles:
n_faces = faces_out.shape[0]
# Insert '3' before each face
padding = np.full((n_faces, 1), 3, dtype=int)
pv_faces = np.hstack((padding, faces_out)).flatten()

pv_mesh = pv.PolyData(verts, pv_faces)
pv_mesh.point_data['quality'] = smoothed_scalars

pv_mesh.save(filename)
print("Saved via PyVista.")

# Verify
check = pv.read(filename)
print("Point Data:", check.point_data.keys())
