import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSplitter
)
from PySide6.QtCore import Qt
from pyvistaqt import QtInteractor
import pyvista as pv

from core.project_manager import ProjectManager

class Tab4Compare(QWidget):
    
    def __init__(self, project_manager: ProjectManager):
        super().__init__()
        self.pm = project_manager
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Comparative Verification (Adaptive vs Uniform Control)"))
        # Viewports
        splitter = QSplitter(Qt.Horizontal)
        self.plotter_left = QtInteractor(self)
        self.plotter_right = QtInteractor(self)
        splitter.addWidget(self.plotter_left)
        splitter.addWidget(self.plotter_right)
        self.plotter_left.camera = self.plotter_right.camera
        
        layout.addWidget(splitter)
    
    def refresh(self):
        adaptive_path = self.pm.get_absolute_path("adaptive")
        
        if adaptive_path and os.path.exists(adaptive_path):
            self.plotter_left.clear()
            self.plotter_left.add_mesh(pv.read(adaptive_path), show_edges=True)
            self.plotter_left.add_text("Adaptive Result", font_size=10)
            self.plotter_left.reset_camera()
            
            # Future: Generate uniform control here
            self.plotter_right.clear()
            self.plotter_right.add_text("Uniform Control\n(Not implemented in this iteration)", font_size=10)
            
        else:
            self.plotter_left.clear()
            self.plotter_left.add_text("No Adaptive Result yet", font_size=10)
