import os
from core.logger import log_engine

def run(ssh, config, session_timestamp):
    tc = "TC-006"
    dut = config['device_under_test']
    phase = config['phase_name']
    port = dut['target_port']
    pwd = config['ssh_target']['password']
    
    log_engine.log("INFO", tc, "Init", f"Capturing Eye Pattern on Port {port}")
    
    # FIX: Added explicit password echo and sudo -S to prevent hang and permission denied
    cmd = f"echo '{pwd}' | sudo -S switchtec diag eye {dut['switchtec_node']} --port {port}"
    exit_code, out, err = ssh.execute_command(cmd, timeout=120)
    
    if exit_code != 0 or not out:
        log_engine.log("ERROR", tc, "Eval", f"FAIL: Failed to capture eye matrix. Error: {err}")
        return None

    # Implement Naming Standard: <YYYYMMDD_HHMMSS>_<Phase>_port<N>_raw_matrix.txt
    filename = f"{session_timestamp}_{phase}_port{port}_raw_matrix.txt"
    filepath = os.path.join("local_storage", "pending_approval", filename)
    
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w') as f:
        f.write(out)
        
    log_engine.log("PASS", tc, "Eval", f"PASS: Eye capture complete. Raw matrix saved locally to {filename}")
    return filepath