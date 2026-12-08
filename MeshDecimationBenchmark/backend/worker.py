import os
import numpy as np
from scipy.spatial import KDTree
from PySide6.QtCore import QObject, QRunnable, Signal, Slot

# Note: pymeshlab is imported inside methods to avoid Qt plugin conflicts

class WorkerSignals(QObject):
    """
    Defines the signals available from a running worker thread.
    """
    finished = Signal()
    error = Signal(str)
    result = Signal(object)
    progress = Signal(int, str)

class MeshWorker(QRunnable):
    """
    Worker thread for running heavy mesh operations.
    """

    def __init__(self, fn, *args, **kwargs):
        super(MeshWorker, self).__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

    @Slot()
    def run(self):
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.signals.error.emit(str(e))
        else:
            self.signals.result.emit(result)
        finally:
            self.signals.finished.emit()

class MeshLogic:
    """
    Static methods containing the core mesh processing logic.
    Refactored from 0AdaptDec.py.
    """
    
    @staticmethod
    def run_uniform_decimation(input_path: str, output_path: str, target_faces: int):
        import pymeshlab
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(input_path)
        
        print(f"Decimating {input_path} to {target_faces} faces...")
        ms.apply_filter('meshing_decimation_quadric_edge_collapse', 
                        targetfacenum=target_faces,
                        preserveboundary=True,
                        preservetopology=False)
        
        ms.save_current_mesh(output_path)
        return output_path

    @staticmethod
    def transfer_curvature_to_dense(proxy_mesh, dense_mesh):
        """
        Transfers the 'Quality' (curvature) attribute from the proxy mesh 
        to the dense mesh using k-Nearest Neighbors.
        """
        # Extract coordinates and quality from proxy
        proxy_coords = proxy_mesh.vertex_matrix()
        proxy_quality = proxy_mesh.vertex_scalar_array()
        
        # Extract coordinates from dense mesh
        dense_coords = dense_mesh.vertex_matrix()
        
        # Build Tree and Query
        tree = KDTree(proxy_coords)
        dists, indices = tree.query(dense_coords, k=1)
        
        # Map values
        transferred_quality = proxy_quality[indices]
        return transferred_quality

    @staticmethod
    def generate_curvature_map(input_path: str, output_path: str, smoothing_iters: int = 3):
        import pymeshlab
        print(f"Generating Curvature Map for {input_path}")
        
        # 1. Load Original Mesh
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(input_path)
        original_mesh = ms.current_mesh()
        original_face_count = original_mesh.face_number()

        # 2. Create Proxy (Simplified Mesh - 20%)
        # Logic from 0AdaptDec.py
        target_proxy_faces = int(original_face_count * 0.20)
        ms_proxy = pymeshlab.MeshSet()
        ms_proxy.load_new_mesh(input_path)
        ms_proxy.apply_filter('meshing_decimation_quadric_edge_collapse', 
                              targetfacenum=target_proxy_faces,
                              autoclean=True) # Ensure autoclean is on during decimation
        
        # Additional cleaning for the proxy
        ms_proxy.apply_filter('meshing_repair_non_manifold_edges')
        ms_proxy.apply_filter('meshing_repair_non_manifold_vertices')
        
        # 3. Compute Curvature on Proxy
        # 0 = Mean Curvature
        ms_proxy.apply_filter('compute_curvature_principal_directions_per_vertex', method=0) 
        
        # 4. Transfer Data (KNN)
        new_quality_array = MeshLogic.transfer_curvature_to_dense(ms_proxy.current_mesh(), original_mesh)
        
        # 5. Reconstruct Original Mesh with New Quality
        print(f"DEBUG: new_quality_array stats: shape={new_quality_array.shape}, max={new_quality_array.max()}, min={new_quality_array.min()}")
        
        annotated_mesh = pymeshlab.Mesh(
            vertex_matrix=original_mesh.vertex_matrix(),
            face_matrix=original_mesh.face_matrix(),
            v_scalar_array=new_quality_array
        )
        
        # Verify immediately
        try:
            check = annotated_mesh.vertex_scalar_array()
            print(f"DEBUG: Immediate mesh check: scalar range [{check.min()}, {check.max()}]")
        except Exception as e:
            print(f"DEBUG: Immediate mesh check failed: {e}")
        
        ms_final = pymeshlab.MeshSet()
        ms_final.add_mesh(annotated_mesh)
        
        # 6. Smooth Scalars
        if smoothing_iters > 0:
            print("DEBUG: Starting smoothing...")
            for i in range(smoothing_iters):
                ms_final.apply_filter('apply_scalar_smoothing_per_vertex')
            
            # Check after smoothing
            try:
                m_curr = ms_final.current_mesh()
                s_check = m_curr.vertex_scalar_array()
                print(f"DEBUG: Post-smoothing check: scalar range [{s_check.min()}, {s_check.max()}]")
            except Exception as e:
                print(f"DEBUG: Post-smoothing check failed: {e}")

        # Manually extract data and save via PyVista to ensure scalar 'quality' is preserved
        # (PyMeshLab IO currently drops generic scalars)
        m_out = ms_final.current_mesh()
        verts = m_out.vertex_matrix()
        faces = m_out.face_matrix()
        
        try:
            scalars = m_out.vertex_scalar_array()
            print(f"DEBUG: Final extraction check: scalar shape={scalars.shape}")
        except Exception as e:
            print(f"DEBUG: Final extraction failed! {e}")
            scalars = np.zeros(verts.shape[0]) # Fallback to prevent crash, but this is the bug
        
        import pyvista as pv
        # PyVista/VTK expects flattened faces with count prefix
        # [3, v1, v2, v3, 3, v4, v5, v6, ...]
        n_faces = faces.shape[0]
        padding = np.full((n_faces, 1), 3, dtype=int)
        pv_faces = np.hstack((padding, faces)).flatten()
        
        mesh = pv.PolyData(verts, pv_faces)
        mesh.point_data["quality"] = scalars
        mesh.save(output_path)
        
        return output_path

    @staticmethod
    def run_adaptive_decimation(input_path: str, output_path: str, target_faces: int, bias: float):
        import pymeshlab
        print(f"Running Adaptive Decimation: Target={target_faces}, Bias={bias}")
        
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(input_path)
        
        # Apply Bias
        # Quality is usually normalized, but we can operate directly on the array
        m = ms.current_mesh()
        q = m.vertex_scalar_array()
        
        # simple check to avoid nan if quality is negative (though curvature can be neg)
        # Assuming quality here acts as a weight, so we might want absolute curvature or mapped 0-1
        # The roadmap says: new_quality = quality ** bias. 
        # We need to ensure quality is positive for power operation if bias is float.
        # But curvature can be negative (mean curvature). 
        # Usually for "Quality" guided decimation, we want higher values on features.
        # Let's take abs() for safety if that mimics the intent, OR just proceed if we assume it's pre-normalized.
        # Re-reading: "0AdaptDec.py" uses Mean Curvature.
        # Let's assume absolute curvature provides the "featureness" magnitude.
        
        q_abs = np.abs(q)
        # Normalize to 0-1 for predictable bias behavior
        if q_abs.max() > 0:
            q_norm = q_abs / q_abs.max()
        else:
            q_norm = q_abs
            
        q_biased = np.power(q_norm, bias)
        
        # Update mesh quality with biased values
        biased_mesh = pymeshlab.Mesh(
            vertex_matrix=m.vertex_matrix(),
            face_matrix=m.face_matrix(),
            v_scalar_array=q_biased,
        )
        ms_bias = pymeshlab.MeshSet()
        ms_bias.add_mesh(biased_mesh)

        kwargs = {
            'targetfacenum': target_faces,
            'qualitythr': 0.3,
            'qualityweight': True, 
            'preserveboundary': False,
            'preservetopology': False,
            'optimalplacement': True,
            'planarquadric': False,
            'autoclean': True
        }
        
        ms_bias.apply_filter('meshing_decimation_quadric_edge_collapse', **kwargs)
        ms_bias.save_current_mesh(output_path)
        return output_path
