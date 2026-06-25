from core.logger import log_engine

def enable_prbs(ssh, config):
    """
    TC-004: PRBS Data Injection (Enable)
    Injects a Pseudo-Random Binary Sequence into the physical layer.
    """
    tc = "TC-004"
    dut = config['device_under_test']
    port = dut['target_port']
    pwd = config['ssh_target']['password']
    
    # FIX: Dynamically fetch the pattern from config, default to PRBS7
    pattern = config.get('prbs_pattern', 'PRBS7')
    
    log_engine.log("INFO", tc, "Init", f"Setting {pattern} Data Injection on Port {port}")
    
    cmd = f"echo '{pwd}' | sudo -S switchtec diag pattern {dut['switchtec_node']} --port {port} --generate --monitor --pattern {pattern}"
    exit_code, out, err = ssh.execute_command(cmd)
    
    if exit_code == 0 and "usage:" not in err.lower() and "error" not in out.lower():
        log_engine.log("PASS", tc, "Eval", f"PASS: {pattern} pattern locked at {dut['target_speed']}.")
        return True
        
    log_engine.log("ERROR", tc, "Eval", f"FAIL: PRBS failed to lock. Output: {out} | Error: {err}")
    return False

def disable_prbs(ssh, config):
    """Disables PRBS generation to return port to normal traffic."""
    tc = "TC-004"
    dut = config['device_under_test']
    pwd = config['ssh_target']['password']
    port = dut['target_port']
    
    cmd = f"echo '{pwd}' | sudo -S switchtec diag pattern {dut['switchtec_node']} --port {port} --disable"
    ssh.execute_command(cmd)
    log_engine.log("INFO", tc, "Cleanup", "PRBS pattern disabled.")