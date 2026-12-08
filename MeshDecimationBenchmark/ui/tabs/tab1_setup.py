import os
import math
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QFileDialog, QSpinBox, QGroupBox, QSplitter,
    QProgressBar, QRadioButton, QButtonGroup, QDoubleSpinBox,
    QComboBox, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, QThreadPool, Signal
from pyvistaqt import QtInteractor
import pyvista as pv

from core.project_manager import ProjectManager
from backend.worker import MeshWorker, MeshLogic

class Tab1Setup(QWidget):
    mesh_generated = Signal()

    def __init__(self, project_manager: ProjectManager):
        super().__init__()
        self.pm = project_manager
        self.threadpool = QThreadPool()
        self.raw_face_count = 0
        
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # --- Controls Area (Top Bar) ---
        controls_group = QGroupBox("Import & Configuration")
        # Ensure it doesn't take too much vertical space
        controls_group.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        
        main_controls_layout = QHBoxLayout()
        main_controls_layout.setAlignment(Qt.AlignLeft)

        # Col 1: File Loading & Info
        col1_layout = QVBoxLayout()
        self.btn_load = QPushButton("Load Raw Scan (.ply)")
        self.btn_load.clicked.connect(self.load_raw_file)
        self.label_info = QLabel("No file loaded")
        self.label_counts = QLabel("Faces: -")
        
        col1_layout.addWidget(self.btn_load)
        col1_layout.addWidget(self.label_info)
        col1_layout.addWidget(self.label_counts)
        
        # Separator
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.VLine)
        sep1.setFrameShadow(QFrame.Sunken)

        # Col 2: Visualization Options
        col2_layout = QVBoxLayout()
        col2_layout.addWidget(QLabel("<b>Display Mode:</b>"))
        self.combo_display = QComboBox()
        self.combo_display.addItems(["Surface (Solid)", "Point Cloud"])
        self.combo_display.currentIndexChanged.connect(self.update_visualization_mode)
        col2_layout.addWidget(self.combo_display)
        col2_layout.addStretch()

        # Separator
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.VLine)
        sep2.setFrameShadow(QFrame.Sunken)

        # Col 3: Decimation Logic
        col3_layout = QVBoxLayout()
        
        # Radio Buttons
        radio_layout = QHBoxLayout()
        self.radio_count = QRadioButton("Target Count")
        self.radio_percent = QRadioButton("Percentage")
        self.radio_count.setChecked(True)
        
        self.bg_mode = QButtonGroup()
        self.bg_mode.addButton(self.radio_count)
        self.bg_mode.addButton(self.radio_percent)
        self.bg_mode.buttonToggled.connect(self.update_input_mode)
        
        radio_layout.addWidget(self.radio_count)
        radio_layout.addWidget(self.radio_percent)
        
        # Inputs
        input_stack_layout = QHBoxLayout()
        self.spin_target = QSpinBox()
        self.spin_target.setRange(1000, 10000000)
        self.spin_target.setValue(500000)
        self.spin_target.setSingleStep(10000)
        self.spin_target.setSuffix(" faces")
        self.spin_target.valueChanged.connect(self.update_feedback_label)
        
        self.spin_percent = QDoubleSpinBox()
        self.spin_percent.setRange(0.1, 99.9)
        self.spin_percent.setValue(50.0)
        self.spin_percent.setSuffix("%")
        self.spin_percent.setVisible(False)
        self.spin_percent.valueChanged.connect(self.update_feedback_label)

        input_stack_layout.addWidget(self.spin_target)
        input_stack_layout.addWidget(self.spin_percent)
        
        self.label_feedback = QLabel("Result: -")
        self.label_feedback.setStyleSheet("color: gray; font-style: italic;")

        col3_layout.addLayout(radio_layout)
        col3_layout.addLayout(input_stack_layout)
        col3_layout.addWidget(self.label_feedback)

        # Separator
        sep3 = QFrame()
        sep3.setFrameShape(QFrame.VLine)
        sep3.setFrameShadow(QFrame.Sunken)

        # Col 4: Action
        col4_layout = QVBoxLayout()
        self.btn_generate = QPushButton("Generate\nIntermediate Mesh")
        self.btn_generate.setStyleSheet("font-weight: bold; padding: 5px;")
        self.btn_generate.clicked.connect(self.run_generation)
        self.btn_generate.setEnabled(False)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1) # Indeterminate
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        
        col4_layout.addWidget(self.btn_generate)
        col4_layout.addWidget(self.progress_bar)

        # Assemble Main Bar
        main_controls_layout.addLayout(col1_layout)
        main_controls_layout.addWidget(sep1)
        main_controls_layout.addLayout(col2_layout)
        main_controls_layout.addWidget(sep2)
        main_controls_layout.addLayout(col3_layout)
        main_controls_layout.addWidget(sep3)
        main_controls_layout.addLayout(col4_layout)
        
        controls_group.setLayout(main_controls_layout)
        
        # Add to main layout with Stretch 0 to keep it compact
        layout.addWidget(controls_group, 0)

        # --- Viewports ---
        splitter = QSplitter(Qt.Horizontal)
        
        self.plotter_left = QtInteractor(self)
        self.plotter_right = QtInteractor(self)
        
        splitter.addWidget(self.plotter_left)
        splitter.addWidget(self.plotter_right)
        
        # Sync cameras
        self.plotter_left.camera = self.plotter_right.camera
        
        # Add splitter with Stretch 1 to take remaining space
        layout.addWidget(splitter, 1)

    def update_input_mode(self):
        is_percent = self.radio_percent.isChecked()
        self.spin_target.setVisible(not is_percent)
        self.spin_percent.setVisible(is_percent)
        self.update_feedback_label()

    def update_feedback_label(self):
        if self.raw_face_count == 0:
            self.label_feedback.setText("Result: -")
            return

        if self.radio_count.isChecked():
            # Mode: Count -> Suggest %
            target = self.spin_target.value()
            pct = (target / self.raw_face_count) * 100
            self.label_feedback.setText(f"Approx {pct:.1f}% of original")
        else:
            # Mode: Percent -> Suggest Count
            pct = self.spin_percent.value()
            target = int(self.raw_face_count * (pct / 100.0))
            self.label_feedback.setText(f"Approx {target:,} faces")

    def update_visualization_mode(self, index):
        # 0 = Surface, 1 = Points
        style = 'surface' if index == 0 else 'points'
        
        # Since we can't easily change style of existing actor without clearing,
        # we might need to reload or access actor properties.
        # PyVistaQt add_mesh returns an actor.
        
        # Simplest approach: Reload current meshes if they exist
        self.refresh()

    def load_raw_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load PLY", "", "Mesh Config (*.ply)")
        if path:
            # Clear previous mesh to release potential file locks
            self.plotter_left.clear()
            self.plotter_right.clear()
            self.raw_face_count = 0
            
            # Import via Project Manager
            new_path = self.pm.import_raw_file(path)
            if new_path:
                self.label_info.setText(os.path.basename(new_path))
                self.btn_generate.setEnabled(True)
                
                # Load into viewer & Get stats
                self.load_mesh_into_plotter(new_path, self.plotter_left, "Raw Mesh")
                
                # Read stats from the mesh object we just loaded
                # We can cheat and read it again or if we refactor load_mesh_into_plotter to return mesh
                mesh = pv.read(new_path) 
                self.raw_face_count = mesh.n_cells
                self.label_counts.setText(f"Faces: {self.raw_face_count:,}")
                
                self.update_feedback_label()
                self.refresh()

    def load_mesh_into_plotter(self, path, plotter, title):
        plotter.clear()
        plotter.set_background('#404040', top='#808080') # Dark gray gradient
        try:
            mesh = pv.read(path)
            
            # Use user preference for style
            style = 'points' if self.combo_display.currentIndex() == 1 else 'surface'
            
            # Force points if massive (>5M) and user hasn't forced surface (optional safety)
            # But user requested manual toggle, so let's respect that mostly.
            
            # Aesthetics: White w/ SSAO
            plotter.add_mesh(
                mesh, 
                show_edges=False, 
                style=style, 
                color='white',
                show_scalar_bar=False,
                ambient=0.2,
                diffuse=0.8,
                smooth_shading=True
            )
            plotter.add_text(title, font_size=10)
            
            # Enable Eye Dome Lighting (EDL) for superior depth perception on white meshes
            # This replaces SSAO with a cleaner, "clay-like" render that isn't dim/noisy.
            try:
                plotter.enable_eye_dome_lighting()
            except:
                pass
                
            plotter.reset_camera()
        except Exception as e:
            print(f"Error loading mesh for display: {e}")

    def run_generation(self):
        raw_path = self.pm.get_absolute_path("raw")
        if not raw_path or self.raw_face_count == 0:
            return

        # Determine Target Face Count
        if self.radio_count.isChecked():
            target_faces = self.spin_target.value()
        else:
            pct = self.spin_percent.value()
            target_faces = int(self.raw_face_count * (pct / 100.0))

        # Update State
        self.pm.update_param("tab1_target_faces", target_faces)
        
        output_rel = os.path.join("01_intermediate", "working_mesh.ply")
        output_abs = os.path.join(self.pm.root_path, output_rel)
        
        # UI Busy State
        self.btn_generate.setEnabled(False)
        self.btn_generate.setText("Processing...")
        self.progress_bar.setRange(0, 0) # Indeterminate animation
        self.progress_bar.show()

        worker = MeshWorker(
            MeshLogic.run_uniform_decimation, 
            raw_path, 
            output_abs, 
            target_faces
        )
        worker.signals.result.connect(self.on_generation_complete)
        worker.signals.error.connect(self.on_worker_error)
        self.threadpool.start(worker)

    def on_generation_complete(self, output_path):
        self.pm.update_path("intermediate", os.path.relpath(output_path, self.pm.root_path))
        
        # UI Reset
        self.btn_generate.setEnabled(True)
        self.btn_generate.setText("Generate\nIntermediate Mesh")
        self.progress_bar.hide()
        
        self.load_mesh_into_plotter(output_path, self.plotter_right, "Intermediate Mesh")
        self.mesh_generated.emit()

    def on_worker_error(self, err_msg):
        print(f"Worker Error: {err_msg}")
        self.btn_generate.setEnabled(True)
        self.btn_generate.setText("Generate\nIntermediate Mesh")
        self.progress_bar.hide()

    def refresh(self):
        # Restore state
        raw_path = self.pm.get_absolute_path("raw")
        if raw_path and os.path.exists(raw_path):
            self.label_info.setText(os.path.basename(raw_path))
            self.btn_generate.setEnabled(True)
            self.load_mesh_into_plotter(raw_path, self.plotter_left, "Raw Mesh")
            
            # Recalculate stats if needed
            if self.raw_face_count == 0:
                mesh = pv.read(raw_path)
                self.raw_face_count = mesh.n_cells
                self.label_counts.setText(f"Faces: {self.raw_face_count:,}")
                self.update_feedback_label()
            
        inter_path = self.pm.get_absolute_path("intermediate")
        if inter_path and os.path.exists(inter_path):
            self.load_mesh_into_plotter(inter_path, self.plotter_right, "Intermediate Mesh")
            
        params = self.pm.get_param("tab1_target_faces")
        if params:
            # We don't overwrite user selection of "percent" vs "count" mode
            # But we can update the count value
            self.spin_target.setValue(params)
