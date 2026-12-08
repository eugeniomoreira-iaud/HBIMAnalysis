import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QTabWidget, 
    QMenuBar, QMenu, QFileDialog, QMessageBox, QStatusBar
)
from PySide6.QtGui import QAction

from core.project_manager import ProjectManager
from ui.tabs.tab1_setup import Tab1Setup
from ui.tabs.tab2_curvature import Tab2Curvature
from ui.tabs.tab3_adaptive import Tab3Adaptive
from ui.tabs.tab4_compare import Tab4Compare

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Adaptive Mesh Processing App")
        self.resize(1200, 800)

        self.project_manager = ProjectManager()
        
        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.layout = QVBoxLayout(central_widget)

        # Tabs
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)

        # Initialize Tabs (Disabled until project loads)
        self.tab1 = Tab1Setup(self.project_manager)
        self.tab2 = Tab2Curvature(self.project_manager)
        self.tab3 = Tab3Adaptive(self.project_manager)
        self.tab4 = Tab4Compare(self.project_manager)

        self.tabs.addTab(self.tab1, "1. Setup & Denoise")
        self.tabs.addTab(self.tab2, "2. Curvature Analysis")
        self.tabs.addTab(self.tab3, "3. Adaptive Decimation")
        self.tabs.addTab(self.tab4, "4. Comparison")

        self.set_tabs_enabled(False)
        
        # Menu Bar
        self._create_menu()
        
        # Status Bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready. Please load or create a project folder.")
        
        # Signals
        self.tab1.mesh_generated.connect(self.on_intermediate_ready)
        self.tab2.curvature_ready.connect(self.on_curvature_ready)
        self.tab3.adaptive_ready.connect(self.on_adaptive_ready)

    def _create_menu(self):
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("&File")

        open_action = QAction("&Open Project Folder...", self)
        open_action.triggered.connect(self.open_project)
        file_menu.addAction(open_action)

        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def open_project(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Project Root Folder")
        if folder:
            success = self.project_manager.load_project(folder)
            if success:
                self.status.showMessage(f"Project loaded: {folder}")
                self.set_tabs_enabled(True)
                self.refresh_ui_from_state()
            else:
                QMessageBox.critical(self, "Error", "Failed to load project state.")

    def set_tabs_enabled(self, enabled: bool):
        for i in range(self.tabs.count()):
            self.tabs.setTabEnabled(i, enabled)
            
    def refresh_ui_from_state(self):
        # Trigger tabs to reload data from paths in project_manager
        self.tab1.refresh()
        self.tab2.refresh()
        self.tab3.refresh()
        self.tab4.refresh()

    def on_intermediate_ready(self):
        self.status.showMessage("Intermediate mesh ready.")
        self.tab2.refresh()
        
    def on_curvature_ready(self):
        self.status.showMessage("Curvature map ready.")
        self.tab3.refresh()

    def on_adaptive_ready(self):
        self.status.showMessage("Adaptive decimation complete.")
        self.tab4.refresh()
