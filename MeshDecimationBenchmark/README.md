# Adaptive Mesh Processing GUI

## Overview
This application implements a complete pipeline for adaptive mesh decimation, guided by surface curvature. It allows you to import raw scans, clean them, analyze their curvature, and perform biased decimation to preserve details while reducing face count.

## Prerequisites
Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

## Running the Application
To start the application, run:
```bash
python main.py
```

## Workflow Guide

### 1. Project Setup
- The app operates on a **Project Folder**.
- Create a new empty folder (e.g., `MyMeshProject`) somewhere on your drive.
- In the app, go to **File > Open Project Folder...** and select it.
- The app will initialize the folder structure (`00_raw`, `01_intermediate`, etc.).

### 2. Tab 1: Setup & Denoise
1.  Click **Load Raw Scan** and select your `.ply` file.
2.  The raw mesh will appear in the Left Viewport.
3.  Set your **Target Faces** for the intermediate base mesh (e.g., 500,000).
4.  Click **Generate Intermediate Mesh**.
5.  Wait for processing. The Cleaned mesh will appear in the Right Viewport.

### 3. Tab 2: Curvature Analysis
1.  Switch to Tab 2. You will see your Intermediate mesh on the left.
2.  Adjust **Smoothing Iterations** (Default: 3) to control how "noisy" the curvature map is.
3.  Click **Calculate Curvature Map**.
4.  The result will appear on the right, colored by "Quality" (curvature). This map acts as the guide for the next step.

### 4. Tab 3: Adaptive Decimation
1.  Switch to Tab 3. The Curvature Map is shown on the left.
2.  Set your final **Target Face Count** (e.g., 50,000).
3.  Adjust **Bias**:
    *   **< 1.0**: Flattens the importance (More uniform).
    *   **> 1.0**: Increases contrast (Preserves features more aggressively, simplifies flat areas more).
4.  Click **Run Adaptive Decimation**.
5.  The final result is shown on the right. Toggle **Show Wireframe** to inspect the triangle density.

### 5. Tab 4: Comparison
- Loads the final result for inspection.
- (Future Feature) Will run a side-by-side uniform decimation to prove the benefits of the adaptive approach.

## Key Files
- `core/project_manager.py`: Handles state persistence (`project_state.json`) so you can close and reopen the app without losing progress.
- `backend/worker.py`: Contains the `pymeshlab` logic, running in background threads to keep the UI responsive.
