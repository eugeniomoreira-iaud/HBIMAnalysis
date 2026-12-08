import pyvista as pv
import os

path = r"D:\_misc\AdaptDecApp\Test01\02_analysis\curvature_map.ply"
if not os.path.exists(path):
    print(f"File not found: {path}")
else:
    mesh = pv.read(path)
    print("Available Point Data Arrays:", mesh.point_data.keys())
    if mesh.active_scalars_name:
        print("Active Scalar Name:", mesh.active_scalars_name)
