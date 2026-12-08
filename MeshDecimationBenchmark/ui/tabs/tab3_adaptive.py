import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QSlider, QGroupBox, QSplitter, QSpinBox, QCheckBox
)
from PySide6.QtCore import Qt, QThreadPool, Signal
from pyvistaqt import QtInteractor
import pyvista as pv

from core.project_manager import ProjectManager
from backend.worker import MeshWorker, MeshLogic

class Tab3Adaptive(QWidget):
    adaptive_ready = Signal()

    def __init__(self, project_manager: ProjectManager):
        super().__init__()
        self.pm = project_manager
        self.threadpool = QThreadPool()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Controls
        controls_group = QGroupBox("Adaptive Reduction")
        controls_layout = QHBoxLayout()
        
        self.spin_target = QSpinBox()
        self.spin_target.setRange(1000, 10000000)
        self.spin_target.setValue(100000)
        self.spin_target.setPrefix("Target: ")
        
        self.slider_bias = QSlider(Qt.Horizontal)
        self.slider_bias.setRange(1, 20) # 0.1 to 2.0 -> /10
        self.slider_bias.setValue(8) # 0.8
        self.label_bias = QLabel("Bias: 0.8")
        self.slider_bias.valueChanged.connect(self.update_bias_label)
        
        self.btn_run = QPushButton("Run Adaptive Decimation")
        self.btn_run.clicked.connect(self.run_process)
        self.btn_run.setEnabled(False)

        controls_layout.addWidget(self.spin_target)
        controls_layout.addWidget(QLabel("Bias:"))
        controls_layout.addWidget(self.slider_bias)
        controls_layout.addWidget(self.label_bias)
        controls_layout.addWidget(self.btn_run)
        controls_group.setLayout(controls_layout)
        
        layout.addWidget(controls_group)
        
        # Vis Controls
        vis_group = QGroupBox("Visualization")
        vis_layout = QHBoxLayout()
        self.check_wireframe = QCheckBox("Show Wireframe (A)")
        self.check_wireframe.stateChanged.connect(self.update_vis)
        
        vis_layout.addWidget(self.check_wireframe)
        vis_group.setLayout(vis_layout)
        layout.addWidget(vis_group)

        # Viewports
        splitter = QSplitter(Qt.Horizontal)
        self.plotter_left = QtInteractor(self)
        self.plotter_right = QtInteractor(self)
        splitter.addWidget(self.plotter_left)
        splitter.addWidget(self.plotter_right)
        self.plotter_left.camera = self.plotter_right.camera
        
        layout.addWidget(splitter)

    def update_bias_label(self, val):
        self.label_bias.setText(f"Bias: {val/10.0}")

    def run_process(self):
        curv_path = self.pm.get_absolute_path("curvature")
        if not curv_path:
            return
            
        target = self.spin_target.value()
        bias = self.slider_bias.value() / 10.0
        
        self.pm.update_param("tab3_bias", bias)
        
        output_rel = os.path.join("03_adaptive", "adaptive_result.ply")
        output_abs = os.path.join(self.pm.root_path, output_rel)
        
        self.btn_run.setEnabled(False)
        self.btn_run.setText("Decimating...")
        
        worker = MeshWorker(
            MeshLogic.run_adaptive_decimation,
            curv_path,
            output_abs,
            target,
            bias
        )
        worker.signals.result.connect(self.on_process_complete)
        worker.signals.error.connect(self.on_worker_error)
        self.threadpool.start(worker)

    def on_process_complete(self, output_path):
        self.pm.update_path("adaptive", os.path.relpath(output_path, self.pm.root_path))
        self.btn_run.setEnabled(True)
        self.btn_run.setText("Run Adaptive Decimation")
        self.load_result_mesh(output_path)
        self.adaptive_ready.emit()
        
    def on_worker_error(self, err_msg):
        print(f"Tab 3 Error: {err_msg}")
        self.btn_run.setEnabled(True)
        self.btn_run.setText("Run Adaptive Decimation")

    def load_result_mesh(self, path):
        self.plotter_right.clear()
        self.plotter_right.set_background('#404040', top='#808080')
        try:
            mesh = pv.read(path)
            show_wire = self.check_wireframe.isChecked()
            
            self.plotter_right.enable_lightkit()
            self.plotter_right.add_mesh(
                mesh, 
                show_edges=show_wire,
                color='white',
                ambient=0.2, 
                diffuse=0.8,
                smooth_shading=True
            )
            # Enable EDL for consistent "clay" look
            try:
                self.plotter_right.enable_eye_dome_lighting()
            except:
                pass
                
            self.plotter_right.add_text(f"Adaptive Result ({mesh.n_cells} faces)", font_size=10)
            self.plotter_right.reset_camera()
        except Exception as e:
            print(f"Error loading adaptive mesh: {e}")
            
    def update_vis(self):
        # Simply reload current mesh if available
        # In a real app we'd keep the mesh object in memory to avoid IO
        adaptive_path = self.pm.get_absolute_path("adaptive")
        if adaptive_path and os.path.exists(adaptive_path):
            self.load_result_mesh(adaptive_path)

    def refresh(self):
        curv_path = self.pm.get_absolute_path("curvature")
        if curv_path and os.path.exists(curv_path):
            self.btn_run.setEnabled(True)
            self.plotter_left.set_background('#404040', top='#808080')
            try:
                self.plotter_left.enable_lightkit()
                mesh = pv.read(curv_path)
                if "quality" in mesh.point_data:
                    self.plotter_left.add_mesh(mesh, scalars="quality", cmap="jet", ambient=0.2, diffuse=0.8, smooth_shading=True)
                else:
                    self.plotter_left.add_mesh(mesh, color="white", ambient=0.2, diffuse=0.8, smooth_shading=True)
                    print("Warning: 'quality' scalar missing from curvature map.")
                
                # Enable EDL
                self.plotter_left.enable_eye_dome_lighting()
            except:
                pass
            self.plotter_left.add_text("Input Curvature Map", font_size=10)
            self.plotter_left.reset_camera()
            
        adaptive_path = self.pm.get_absolute_path("adaptive")
        if adaptive_path and os.path.exists(adaptive_path):
            self.load_result_mesh(adaptive_path)
            
        bias = self.pm.get_param("tab3_bias")
        if bias:
            self.slider_bias.setValue(int(bias * 10))
