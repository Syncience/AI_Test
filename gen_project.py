#!/usr/bin/env python3

import os
import sys

def build_project_tree():
    """
    Creates the complete pcie_ai_backend directory structure 
    and initializes all required files for the SaaS backend.
    """
    base_dir = "pcie_ai_backend"
    
    # 1. Define all necessary directories
    directories = [
        base_dir,
        f"{base_dir}/configs",
        f"{base_dir}/core",
        f"{base_dir}/tests",
        f"{base_dir}/tests/cases",
        f"{base_dir}/utils",
        f"{base_dir}/local_storage",
        f"{base_dir}/local_storage/logs",
        f"{base_dir}/local_storage/pending_approval"
    ]

    # 2. Define all files (Adding __init__.py makes folders importable as Python modules)
    files = [
        f"{base_dir}/main_api.py",
        
        # Configs
        f"{base_dir}/configs/phase1_evt_config.yaml",
        f"{base_dir}/configs/phase2_prd_config.yaml",
        
        # Core
        f"{base_dir}/core/__init__.py",
        f"{base_dir}/core/ssh_manager.py",
        f"{base_dir}/core/logger.py",
        f"{base_dir}/core/gdrive_api.py",
        
        # Tests & Automation
        f"{base_dir}/tests/__init__.py",
        f"{base_dir}/tests/executor.py",
        f"{base_dir}/tests/load_generator.py",
        
        # Isolated Test Cases
        f"{base_dir}/tests/cases/__init__.py",
        f"{base_dir}/tests/cases/tc_001_discovery.py",
        f"{base_dir}/tests/cases/tc_002_link_aspm.py",
        f"{base_dir}/tests/cases/tc_003_aer.py",
        f"{base_dir}/tests/cases/tc_004_prbs.py",
        f"{base_dir}/tests/cases/tc_005_ber.py",
        f"{base_dir}/tests/cases/tc_006_eye_capture.py",
        f"{base_dir}/tests/cases/tc_008_gas.py",
        
        # Utils
        f"{base_dir}/utils/__init__.py",
        f"{base_dir}/utils/eye_visualizer.py"
    ]

    print("🚀 Initializing PCIe Testing AI Backend Structure...")

    # Create Directories
    for folder in directories:
        os.makedirs(folder, exist_ok=True)
        print(f"📁 Created directory: {folder}")

    # Create Files
    for file_path in files:
        if not os.path.exists(file_path):
            with open(file_path, 'w') as f:
                # Add basic docstrings to __init__.py files
                if file_path.endswith("__init__.py"):
                    f.write('"""Module Initialization"""\n')
                else:
                    f.write(f'# Auto-generated file: {os.path.basename(file_path)}\n')
            print(f"📄 Created file: {file_path}")
        else:
            print(f"⏩ Skipped (Already exists): {file_path}")

    print("\n✅ Project structure generated successfully! You can now drop the Python code into these files.")

if __name__ == "__main__":
    build_project_tree()