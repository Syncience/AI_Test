# Auto-generated file: tc_002_link_aspm.py
from core.logger import log_engine

def run(ssh, config):
    """Requires LoadGenerator to be active before calling this."""
    tc = "TC-002"
    dut = config['device_under_test']
    phase = config['phase_name']
    
    log_engine.log("INFO", tc, "Init", f"Checking Link Status & Speed ({phase})")
    pwd = config['ssh_target']['password']
    cmd = f"echo '{pwd}' | sudo -S switchtec status {dut['switchtec_node']}"
    exit_code, out, err = ssh.execute_command(cmd)
    
    # Check for L0 State, x16 width, and the target Speed
    if "L0 (L0)" in out and "x16" in out and dut['target_speed'] in out:
        log_engine.log("PASS", tc, "Eval", f"PASS: Device in L0 state, x16 width, operating at {dut['target_speed']}.")
        return True
        
    log_engine.log("ERROR", tc, "Eval", f"FAIL: Link state mismatch. {phase} expects {dut['target_speed']} at L0.")
    return False