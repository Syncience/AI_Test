import yaml
import time
import glob
import os
from datetime import datetime
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from core.logger import log_engine
from core.ssh_manager import SSHManager
from core.gdrive_api import archive_engine
from tests.load_generator import start_cuda_load, stop_cuda_load

# Import all Standalone Test Modules
from tests.cases import tc_001_discovery, tc_002_link_aspm, tc_003_aer, tc_004_prbs, tc_005_ber, tc_006_eye_capture, tc_008_gas
from utils import eye_visualizer

app = FastAPI(title="PCIe Testing SaaS Backend")

# ==========================================
# SAAS WEB DASHBOARD ENDPOINTS
# ==========================================

class TestRequest(BaseModel):
    config_path: str = "configs/phase1_evt_config.yaml"
    tests_to_run: Optional[List[str]] = None # If null, reads from the YAML config
    ber_threshold: int = 0

@app.post("/api/tests/start")
async def trigger_tests(request: TestRequest, background_tasks: BackgroundTasks):
    """
    Step 1: Frontend requests a test. We generate a unique Session ID,
    start the hardware test in the background, and return the ID to the UI.
    """
    session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    background_tasks.add_task(
        execute_test_suite, 
        session_id,
        request.config_path, 
        request.tests_to_run, 
        request.ber_threshold, 
        interactive=False
    )
    return {"status": "Testing started in background", "session_id": session_id}

@app.get("/api/tests/{session_id}/status")
async def check_status(session_id: str):
    """
    Step 2: Frontend polls this to see if the execution log exists yet.
    If it exists, the test is done and is waiting in the "Pending Approval" state.
    """
    logs = glob.glob(f"local_storage/logs/{session_id}_*.log")
    heatmaps = glob.glob(f"local_storage/pending_approval/{session_id}_*_heatmap.png")
    
    if not logs:
        return {"status": "Running", "message": "Hardware tests are still executing..."}
        
    return {
        "status": "Pending Approval", 
        "log_file": logs[0],
        "has_heatmap": len(heatmaps) > 0,
        "heatmap_file": heatmaps[0] if heatmaps else None
    }

@app.post("/api/tests/{session_id}/approve")
async def approve_session(session_id: str):
    """
    Step 3 (Yes): Frontend user clicked "Approve". Uploads BOTH the log and the heatmap.
    """
    links = archive_engine.upload_session_files(session_id)
    if not links:
        raise HTTPException(status_code=404, detail="No files found for this session ID.")
    return {"status": "Archived Successfully", "drive_links": links}

@app.post("/api/tests/{session_id}/reject")
async def reject_session(session_id: str):
    """
    Step 3 (No): Frontend user clicked "Reject". Deletes all files so they don't double-save later.
    """
    deleted_count = archive_engine.delete_session_files(session_id)
    return {"status": "Rejected and Cleaned Up", "deleted_files": deleted_count}


# ==========================================
# CORE EXECUTION ENGINE
# ==========================================
def execute_test_suite(session_id, config_path, requested_tests=None, ber_threshold=0, interactive=True):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
        
    tests_to_run = requested_tests if requested_tests else config.get('tests_to_run', [])
    
    ssh = SSHManager(config['ssh_target']['host'], config['ssh_target']['username'], config['ssh_target']['password'])
    
    # Sync the logger's timestamp to the FastAPI Session ID to prevent double/mixed saving
    log_engine.session_timestamp = session_id
    log_engine.initialize_session(config['phase_name'], config['device_under_test']['expected_model'])
    
    matrix_path = None
    cuda_pid = None
    prbs_active = False
    
    try:
        log_engine.log("INFO", "SYS", "Main", f"Session {session_id}: Connecting to Remote Station...")
        ssh.connect()
        
        if "TC-001" in tests_to_run:
            if not tc_001_discovery.run(ssh, config):
                raise Exception("Device Discovery Failed.")
                
        if "TC-008" in tests_to_run:
            tc_008_gas.run(ssh, config)
            
        if "TC-003" in tests_to_run:
            tc_003_aer.run(ssh, config)

        # 1. ACTIVE TRAFFIC BLOCK (Requires nvbandwidth)
        needs_load = any(tc in tests_to_run for tc in ["TC-002", "TC-006"])
        if needs_load:
            # Note: start_cuda_load now uses (ssh, config) as we updated earlier!
            cuda_pid = start_cuda_load(ssh, config)
            time.sleep(3) 
            
            if "TC-002" in tests_to_run:
                tc_002_link_aspm.run(ssh, config)
                
            if "TC-006" in tests_to_run:
                matrix_path = tc_006_eye_capture.run(ssh, config, session_id)
                
            # Stop load BEFORE running PRBS to prevent MRPC 0x70b05 Hardware Protection Error
            stop_cuda_load(ssh, cuda_pid)
            cuda_pid = None

        # 2. PRBS PHYSICAL LAYER BLOCK (Requires idle link)
        if "TC-004" in tests_to_run or "TC-005" in tests_to_run:
            prbs_active = tc_004_prbs.enable_prbs(ssh, config)
            
            if "TC-005" in tests_to_run and prbs_active:
                time.sleep(2)
                tc_005_ber.run(ssh, config)
                
            if prbs_active:
                tc_004_prbs.disable_prbs(ssh, config)
                prbs_active = False

        # 3. POST-PROCESSING BLOCK
        if matrix_path and ("TC-006" in tests_to_run or "TC-007" in tests_to_run):
            eye_visualizer.analyze_and_plot(matrix_path, ber_threshold)

    except Exception as e:
        log_engine.log("ERROR", "SYS", "Exception", str(e))
    finally:
        try:
            if prbs_active: tc_004_prbs.disable_prbs(ssh, config)
            if cuda_pid: stop_cuda_load(ssh, cuda_pid)
        except: pass
        ssh.disconnect()
        
        # Saves the execution log directly into local_storage/logs/
        final_log_path = log_engine.save_log_to_host()
        
        if interactive:
            print("\n" + "="*50)
            print(f"TESTING COMPLETE. Pending Approval for Session: {session_id}")
            user_input = input("REVIEW COMPLETE: Do you approve these results for G-Drive bulk upload? (Y/N): ")
            if user_input.strip().upper() == 'Y':
                archive_engine.upload_session_files(session_id)
            else:
                archive_engine.delete_session_files(session_id)
                print("Archiving aborted. Files deleted.")

if __name__ == "__main__":
    # Local CLI execution
    execute_test_suite(
        session_id=datetime.now().strftime("%Y%m%d_%H%M%S"),
        config_path="configs/phase1_evt_config.yaml", 
        interactive=True
    )