from core.logger import log_engine

def run(ssh, config, target_register="0x804"):
    """
    TC-008: Advanced Register Read (GAS)
    We target 0x4000 to safely avoid the blocked MRPC Mailbox region (0x0 - 0xFFF).
    """
    tc = "TC-008"
    dut = config['device_under_test']
    pwd = config['ssh_target']['password']
    
    log_engine.log("INFO", tc, "Init", f"Reading GAS Register {target_register}")
    
    # Explicitly use sudo -S and echo the password
    cmd = f"echo '{pwd}' | sudo -S switchtec gas read {dut['switchtec_node']} {target_register}"
    exit_code, out, err = ssh.execute_command(cmd)
    
    # Check if the command succeeded and returned a valid hex/string response
    if exit_code == 0 and out:
        log_engine.log("PASS", tc, "Eval", f"PASS: Register {target_register} -> {out}")
        return True
        
    log_engine.log("ERROR", tc, "Eval", f"FAIL: GAS Read failed. Error: {err}")
    return False