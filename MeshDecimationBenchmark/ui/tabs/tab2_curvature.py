import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QSlider, QGroupBox, QSplitter, QProgressBar,
    QSizePolicy, QFrame
)
from PySide6.QtCore import Qt, QThreadPool, Signal
from pyvistaqt import QtInteractor
import pyvista as pv

from core.project_manager import ProjectManager
from backend.worker import MeshWorker, MeshLogic

class Tab2Curvature(QWidget):
    curvature_ready = Signal()

    def __init__(self, project_manager: ProjectManager):
        super().__init__()
        self.pm = project_manager
        self.threadpool = QThreadPool()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # --- Controls Area (Top Bar) ---
        controls_group = QGroupBox("Curvature Analysis")
        controls_group.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        
        main_controls_layout = QHBoxLayout()
        main_controls_layout.setAlignment(Qt.AlignLeft)

        # Col 1: Settings
        col1_layout = QHBoxLayout() # Horizontal for this simple slider
        
        self.slider_smooth = QSlider(Qt.Horizontal)
        self.slider_smooth.setRange(0, 10)
        self.slider_smooth.setValue(3)
        self.slider_smooth.setFixedWidth(150)
        
        self.label_smooth = QLabel(f"Smoothing: {3}")
        self.slider_smooth.valueChanged.connect(
            lambda v: self.label_smooth.setText(f"Smoothing: {v}")
        )
        
        col1_layout.addWidget(QLabel("Smoothing Iters:"))
        col1_layout.addWidget(self.slider_smooth)
        col1_layout.addWidget(self.label_smooth)

        # Separator
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.VLine)
        sep1.setFrameShadow(QFrame.Sunken)
        
        # Col 2: Action
        col2_layout = QVBoxLayout()
        self.btn_calc = QPushButton("Calculate Curvature Map")
        self.btn_calc.setStyleSheet("font-weight: bold; padding: 5px;")
        self.btn_calc.clicked.connect(self.run_analysis)
        self.btn_calc.setEnabled(False)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1) # Indeterminate
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        
        col2_layout.addWidget(self.btn_calc)
        col2_layout.addWidget(self.progress_bar)

        # Assemble Main Bar
        main_controls_layout.addLayout(col1_layout)
        main_controls_layout.addStretch() # Spacer
        main_controls_layout.addWidget(sep1)
        main_controls_layout.addLayout(col2_layout)
        
        controls_group.setLayout(main_controls_layout)
        
        layout.addWidget(controls_group, 0) # Stretch 0

        # --- Viewports ---
        splitter = QSplitter(Qt.Horizontal)
        self.plotter_left = QtInteractor(self)
        self.plotter_right = QtInteractor(self)
        splitter.addWidget(self.plotter_left)
        splitter.addWidget(self.plotter_right)
        self.plotter_left.camera = self.plotter_right.camera
        
        layout.addWidget(splitter, 1) # Stretch 1

    def run_analysis(self):
        inter_path = self.pm.get_absolute_path("intermediate")
        if not inter_path:
            return

        smoothing = self.slider_smooth.value()
        
        output_rel = os.path.join("02_analysis", "curvature_map.ply")
        output_abs = os.path.join(self.pm.root_path, output_rel)
        
        # UI Busy State
        self.btn_calc.setEnabled(False)
        self.btn_calc.setText("Analyzing...")
        self.progress_bar.show()

        worker = MeshWorker(
            MeshLogic.generate_curvature_map, 
            inter_path, 
            output_abs, 
            smoothing
        )
        worker.signals.result.connect(self.on_analysis_complete)
        worker.signals.error.connect(self.on_worker_error)
        self.threadpool.start(worker)

    def on_analysis_complete(self, output_path):
        self.pm.update_path("curvature", os.path.relpath(output_path, self.pm.root_path))
        
        # UI Reset
        self.btn_calc.setEnabled(True)
        self.btn_calc.setText("Calculate Curvature Map")
        self.progress_bar.hide()
        
        self.load_curvature_mesh(output_path)
        self.curvature_ready.emit()

    def on_worker_error(self, err_msg):
        print(f"Tab 2 Error: {err_msg}")
        self.btn_calc.setEnabled(True)
        self.btn_calc.setText("Calculate Curvature Map")
        self.progress_bar.hide()

    def load_curvature_mesh(self, path):
        self.plotter_right.clear()
        self.plotter_right.set_background('#404040', top='#808080')
        try:
            mesh = pv.read(path)
            
            # Use LightKit for lighting
            self.plotter_right.enable_lightkit()
            
            # Visualize "quality" scalar if present
            if "quality" in mesh.point_data:
                self.plotter_right.add_mesh(
                    mesh, 
                    scalars="quality", 
                    cmap="jet", 
                    show_scalar_bar=True,
                    ambient=0.2, 
                    diffuse=0.8
                )
            else:
                self.plotter_right.add_mesh(
                    mesh, 
                    color="white",
                    ambient=0.2, 
                    diffuse=0.8
                )
                print("Warning: 'quality' scalar missing from curvature map.")
            self.plotter_right.add_text("Curvature Map", font_size=10)
            self.plotter_right.reset_camera()
        except Exception as e:
            print(f"Error loading curvature mesh: {e}")

    def refresh(self):
        inter_path = self.pm.get_absolute_path("intermediate")
        if inter_path and os.path.exists(inter_path):
            self.btn_calc.setEnabled(True)
            self.plotter_left.clear()
            self.plotter_left.set_background('#404040', top='#808080')
            
            try:
                self.plotter_left.enable_lightkit()
                # For input mesh: White + SSAO (like Tab 1)
                self.plotter_left.add_mesh(
                    pv.read(inter_path), 
                    show_edges=False, 
                    color='white',
                    ambient=0.2,
                    diffuse=0.8
                )
                self.plotter_left.enable_eye_dome_lighting()
            except:
                pass
                
            self.plotter_left.add_text("Intermediate Mesh", font_size=10)
            self.plotter_left.reset_camera()

        curv_path = self.pm.get_absolute_path("curvature")
        if curv_path and os.path.exists(curv_path):
            self.load_curvature_mesh(curv_path)
