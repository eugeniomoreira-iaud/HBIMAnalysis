import pymeshlab
import numpy as np

coords = np.array([[0,0,0], [1,0,0], [0,1,0]], dtype=float)
faces = np.array([[0,1,2]], dtype=int)
scalars = np.array([0.1, 0.5, 0.9], dtype=float)

print("--- Testing v_scalar_array ---")
try:
    m1 = pymeshlab.Mesh(vertex_matrix=coords, face_matrix=faces, v_scalar_array=scalars)
    print("Mesh created.")
    try:
        arr = m1.vertex_scalar_array()
        print("Retrieved array max:", arr.max())
    except Exception as e:
        print("Failed to retrieve array:", e)
except Exception as e:
    print("Failed to create mesh with v_scalar_array:", e)

print("\n--- Testing v_quality_array ---")
try:
    m2 = pymeshlab.Mesh(vertex_matrix=coords, face_matrix=faces, v_quality_array=scalars)
    print("Mesh created.")
    try:
        arr = m2.vertex_scalar_array()
        print("Retrieved array max:", arr.max())
    except Exception as e:
        print("Failed to retrieve array:", e)
except Exception as e:
    print("Failed to create mesh with v_quality_array:", e)
