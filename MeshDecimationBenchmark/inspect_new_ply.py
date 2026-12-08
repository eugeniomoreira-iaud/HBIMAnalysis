import pyvista as pv
import os

path = r"D:\_misc\AdaptDecApp\Test01\02_analysis\curvature_map.ply"
if not os.path.exists(path):
    print(f"File not found: {path}")
else:
    try:
        mesh = pv.read(path)
        print("--- Inspection Results ---")
        print(f"Filename: {path}")
        print(f"N Cells: {mesh.n_cells}")
        print(f"N Points: {mesh.n_points}")
        print(f"Point Data Keys: {mesh.point_data.keys()}")
        print(f"Active Scalar Name: {mesh.active_scalars_name}")
        
        if len(mesh.point_data.keys()) > 0:
            for k in mesh.point_data.keys():
                arr = mesh.point_data[k]
                print(f"Array '{k}': range [{arr.min()}, {arr.max()}]")
    except Exception as e:
        print(f"Error reading file: {e}")
