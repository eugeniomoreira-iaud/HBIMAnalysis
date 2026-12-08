import json
import os
import shutil
from typing import Dict, Any

class ProjectManager:
    """
    Manages the project state and directory structure for the Adaptive Mesh Processing App.
    """
    REQUIRED_FOLDERS = [
        "00_raw",
        "01_intermediate",
        "02_analysis",
        "03_adaptive",
        "04_comparison"
    ]

    DEFAULT_STATE = {
        "status": "fresh",
        "paths": {
            "raw": "",
            "intermediate": "",
            "curvature": "",
            "adaptive": ""
        },
        "params": {
            "tab1_target_faces": 500000,
            "tab2_curvature_scale": 1.2,
            "tab3_bias": 0.8
        }
    }

    def __init__(self, root_path: str = None):
        self.root_path = root_path
        self.state_file = None
        self.state_data = self.DEFAULT_STATE.copy()

    def load_project(self, root_path: str) -> bool:
        """
        Loads a project from the given root path.
        Creates directories if they don't exist.
        Loads state from project_state.json if it exists.
        """
        self.root_path = root_path
        self.state_file = os.path.join(root_path, "project_state.json")
        
        # Ensure directory structure
        if not os.path.exists(root_path):
            os.makedirs(root_path)
            
        for folder in self.REQUIRED_FOLDERS:
            folder_path = os.path.join(self.root_path, folder)
            if not os.path.exists(folder_path):
                os.makedirs(folder_path)

        # Load state
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    loaded_state = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    self.state_data.update(loaded_state)
            except Exception as e:
                print(f"Error loading project state: {e}")
                return False
        else:
            self.save_state()
            
        return True

    def save_state(self):
        """Saves the current state to project_state.json."""
        if not self.state_file:
            return
            
        with open(self.state_file, 'w') as f:
            json.dump(self.state_data, f, indent=2)

    def update_path(self, key: str, relative_path: str):
        """Updates a file path in the state."""
        self.state_data["paths"][key] = relative_path
        self.save_state()
        
    def get_absolute_path(self, key: str) -> str:
        """Returns the absolute path for a given key, or None if not set."""
        rel_path = self.state_data["paths"].get(key)
        if not rel_path:
            return None
        return os.path.normpath(os.path.join(self.root_path, rel_path))

    def import_raw_file(self, source_path: str) -> str:
        """Copies the source file to 00_raw and updates the state."""
        if not self.root_path:
            return None
            
        filename = os.path.basename(source_path)
        dest_rel = os.path.join("00_raw", filename)
        dest_abs = os.path.join(self.root_path, dest_rel)
        
        if os.path.abspath(source_path) == os.path.abspath(dest_abs):
            # If the file is already in the right place, just update the state
            self.update_path("raw", dest_rel)
            return dest_abs
            
        shutil.copy2(source_path, dest_abs)
        self.update_path("raw", dest_rel)
        return dest_abs

    def update_param(self, key: str, value: Any):
        """Updates a parameter in the state."""
        self.state_data["params"][key] = value
        self.save_state()

    def get_param(self, key: str) -> Any:
        return self.state_data["params"].get(key)
