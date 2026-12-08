import pymeshlab
import numpy as np
from scipy.spatial import KDTree
import os

def transfer_curvature_to_dense(proxy_mesh, dense_mesh):
    """
    Transfers the 'Quality' (curvature) attribute from the proxy mesh 
    to the dense mesh using k-Nearest Neighbors.
    """
    print("   > Building KD-Tree for data transfer...")
    # Extract coordinates and quality from proxy
    proxy_coords = proxy_mesh.vertex_matrix()
    proxy_quality = proxy_mesh.vertex_quality_array()
    
    # Extract coordinates from dense mesh
    dense_coords = dense_mesh.vertex_matrix()
    
    # Build Tree and Query
    tree = KDTree(proxy_coords)
    # Query the nearest neighbor for every point in the dense mesh
    dists, indices = tree.query(dense_coords, k=1)
    
    # Map values: The quality of a dense point is the quality of its nearest proxy point
    transferred_quality = proxy_quality[indices]
    
    return transferred_quality

def run_curvature_analysis_phase(input_file, output_annotated_file):
    """
    Phase 1: Generates the Curvature Map on a proxy and transfers it to the original.
    """
    print(f"--- Phase 1: Analysis & Curvature Mapping for {os.path.basename(input_file)} ---")
    
    # 1. Load Original Mesh
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(input_file)
    original_mesh = ms.current_mesh()
    original_face_count = original_mesh.face_number()
    print(f"   > Original loaded: {original_face_count} faces")

    # 2. Create Proxy (Simplified Mesh)
    # The doc mentions reducing to a small fraction (e.g. 20%) for cleaner curvature calculation
    target_proxy_faces = int(original_face_count * 0.20)
    print(f"   > Creating proxy mesh ({target_proxy_faces} faces)...")
    
    # We clone the mesh set to work on a proxy
    ms_proxy = pymeshlab.MeshSet()
    ms_proxy.load_new_mesh(input_file)
    ms_proxy.apply_filter('meshing_decimation_quadric_edge_collapse', 
                          targetfacenum=target_proxy_faces)
    
    # 3. Compute Curvature on Proxy
    print("   > Computing curvature on proxy...")
    # The document mentions 'compute_curvature_principal_directions_per_vertex'.
    # We use Mean Curvature here as it provides a robust scalar for 'Quality'.
    ms_proxy.apply_filter('compute_curvature_principal_directions_per_vertex', 
                          method=0) # 0 = Mean Curvature
    
    # 4. Transfer Data (KNN)
    # We pull the calculated quality from the proxy back to the original geometry
    new_quality_array = transfer_curvature_to_dense(ms_proxy.current_mesh(), original_mesh)
    
    # 5. Reconstruct Original Mesh with New Quality
    # We create a new mesh object combining original geometry + new quality data
    annotated_mesh = pymeshlab.Mesh(
        vertex_matrix=original_mesh.vertex_matrix(),
        face_matrix=original_mesh.face_matrix(),
        v_quality_array=new_quality_array
    )
    
    ms_final = pymeshlab.MeshSet()
    ms_final.add_mesh(annotated_mesh)
    
    # 6. Smooth Scalars
    # The doc mentions '_smooth_scalar_cotangent_jacobi'.
    # We use Laplacian smoothing which is the standard equivalent in PyMeshLab.
    print("   > Smoothing scalar field...")
    ms_final.apply_filter('compute_scalar_by_laplacian_smoothing', steps=3)
    
    # Save the intermediate file (Heavy mesh + Quality Data)
    print(f"   > Saving annotated mesh to: {output_annotated_file}")
    ms_final.save_current_mesh(output_annotated_file)
    return output_annotated_file

def run_adaptive_decimation_phase(annotated_file, output_file, target_faces):
    """
    Phase 2: Performs the decimation weighted by the quality (curvature) map.
    """
    print(f"--- Phase 2: Adaptive Decimation to {target_faces} faces ---")
    
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(annotated_file)
    
    # EXACT KWARGS from your provided document
    kwargs = {
        'targetfacenum': target_faces,
        'qualitythr': 0.3,
        'qualityweight': True,       # CRITICAL: This enables the curvature-guided reduction
        'preserveboundary': False,
        'preservetopology': False,
        'optimalplacement': True,
        'planarquadric': False,
        'autoclean': True
    }
    
    print("   > Applying Quadric Edge Collapse with Quality Weight...")
    ms.apply_filter('meshing_decimation_quadric_edge_collapse', **kwargs)
    
    # Clean up quality attribute before saving (optional, but cleaner for final file)
    # The doc mentions 'attribdelete1' in Houdini; here we just save the geometry.
    ms.save_current_mesh(output_file)
    print(f"   > Saved Result: {output_file}")

# ==============================================================================
# MAIN EXECUTION
# ==============================================================================
if __name__ == "__main__":
    # --- CONFIGURATION ---
    INPUT_MESH = "L1CloudLow2.ply"  # Your original high-poly file
    ANNOTATED_MESH = "L1_Curvature_Map.ply" # Intermediate file
    
    # Target LODs (e.g., 100k, 80k, 60k faces)
    TARGET_LODS = [100000, 80000, 60000] 
    
    # Check if input exists
    if not os.path.exists(INPUT_MESH):
        print(f"Error: Input file '{INPUT_MESH}' not found.")
    else:
        # 1. Run Analysis (One time)
        run_curvature_analysis_phase(INPUT_MESH, ANNOTATED_MESH)
        
        # 2. Run Decimation (Multiple LODs)
        for faces in TARGET_LODS:
            output_name = f"LOD_Adaptive_{faces}.ply"
            run_adaptive_decimation_phase(ANNOTATED_MESH, output_name, faces)
            
    print("\nProcessing Complete.")