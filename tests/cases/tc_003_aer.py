import argparse
import yaml
import re
from core.logger import log_engine
from core.ssh_manager import SSHManager

def run(ssh, config):
    """
    TC-003: AER (Advanced Error Reporting) Baseline Check
    Reads PCIe hardware error counters to ensure a clean link.
    Parses exact error counts per-port for detailed warnings.
    """
    tc = "TC-003"
    dut = config['device_under_test']
    phase = config['phase_name']
    pwd = config['ssh_target']['password']
    
    log_engine.log("INFO", tc, "Init", f"Checking Advanced Error Reporting (AER) registers for {phase}")
    
    cmd = f"echo '{pwd}' | sudo -S switchtec events {dut['switchtec_node']} --all"
    exit_code, out, err = ssh.execute_command(cmd)
    
    if exit_code != 0 and "usage:" not in err.lower():
        log_engine.log("ERROR", tc, "Eval", f"FAIL: Command failed. Error: {err}")
        return False

    aer_warnings = []
    current_context = "Global"
    
    for line in out.split('\n'):
        line = line.strip()
        
        # Track which Partition or Port block we are currently reading
        if line.startswith("Partition") or line.startswith("Port"):
            current_context = line.replace(":", "").strip()
            continue
            
        # FIX: Look for ANY all-caps hardware event flag followed by a number
        # e.g., "AER_IN_P2P   255" or "TLP_THROTTLING   255" or "HOTPLUG  1"
        match = re.match(r'^([A-Z0-9_]+)\s+(\d+)', line)
        if match:
            event_name = match.group(1)
            count = int(match.group(2))
            
            # If the count is greater than 0, add it to our table
            if count > 0:
                aer_warnings.append(f"{current_context:<20} | {event_name:<25} | {count}")

    # Evaluate pass/fail based on parsed warnings
    if not aer_warnings:
         log_engine.log("PASS", tc, "Eval", "PASS: 0 Correctable/Uncorrectable PCIe Errors found.")
         return True
         
    # Print a clean, readable table to the console and log file
    log_engine.log("WARNING", tc, "Eval", "FAIL: PCIe Events/Errors detected! See breakdown below:")
    log_engine.log("WARNING", tc, "AER-Dump", f"{'PORT/PARTITION':<20} | {'EVENT TYPE':<25} | COUNT")
    log_engine.log("WARNING", tc, "AER-Dump", "-"*60)
    for warning_row in aer_warnings:
        log_engine.log("WARNING", tc, "AER-Dump", warning_row)
        
    return False

if __name__ == "__main__":
    # Allows independent CLI execution
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/phase1_evt_config.yaml")
    args = parser.parse_args()
    
    with open(args.config, 'r') as f:
        cfg = yaml.safe_load(f)
    ssh_target = SSHManager(cfg['ssh_target']['host'], cfg['ssh_target']['username'], cfg['ssh_target']['password'])
    ssh_target.connect()
    run(ssh_target, cfg)
    ssh_target.disconnect()