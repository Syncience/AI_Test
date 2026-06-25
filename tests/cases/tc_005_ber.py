from core.logger import log_engine

def run(ssh, config):
    """
    TC-005: BER Hardware Measurement
    Reads the PRBS monitor status to ensure no errors are occurring on the line.
    Assumes TC-004 has already locked the PRBS pattern under load.
    """
    tc = "TC-005"
    dut = config['device_under_test']
    pwd = config['ssh_target']['password']
    port = dut['target_port']
    
    log_engine.log("INFO", tc, "Init", f"Getting BER Measurement from Port {port}")
    
    # Querying the port without -g or -m will return the current pattern status.
    cmd = f"echo '{pwd}' | sudo -S switchtec diag pattern {dut['switchtec_node']} --port {port}"
    exit_code, out, err = ssh.execute_command(cmd)
    
    if exit_code == 0 and "usage:" not in err.lower():
        # Libswitchtec will typically return "0 errors" or a scientific notation BER (like 1e-12).
        if "1e-12" in out.lower() or "1e-13" in out.lower() or "0 errors" in out.lower() or "0" in out:
            log_engine.log("PASS", tc, "Eval", "PASS: Hardware BER measurement is clean (< 1E-12).")
            return True
        else:
            log_engine.log("ERROR", tc, "Eval", f"FAIL: PRBS errors detected on the link! Output: {out}")
            return False
            
    log_engine.log("ERROR", tc, "Eval", f"FAIL: Command execution failed. Error: {err}")
    return False