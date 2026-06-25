import argparse
import yaml
from core.logger import log_engine
from core.ssh_manager import SSHManager

def run(ssh, config):
    tc = "TC-001"
    dut = config['device_under_test']
    phase = config['phase_name']
    
    log_engine.log("INFO", tc, "Init", f"Starting Dynamic Device Discovery for {phase}")
    
    # FIX: Explicitly echo the password into sudo -S to simulate pressing "Enter"
    pwd = config['ssh_target']['password']
    cmd = f"echo '{pwd}' | sudo -S switchtec list"
    exit_code, out, err = ssh.execute_command(cmd)
    
    # Use Python to evaluate the raw Linux output
    if dut['switchtec_node'] in out and dut['expected_model'] in out:
        log_engine.log("PASS", tc, "Eval", f"PASS: Found {dut['switchtec_node']} matching target ({dut['expected_model']})")
        return True
    
    log_engine.log("ERROR", tc, "Eval", f"FAIL: Expected {dut['expected_model']}. Output: {out}")
    return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/phase1_evt_config.yaml")
    args = parser.parse_args()
    
    with open(args.config, 'r') as f:
        cfg = yaml.safe_load(f)
    
    ssh_target = SSHManager(cfg['ssh_target']['host'], cfg['ssh_target']['username'], cfg['ssh_target']['password'])
    ssh_target.connect()
    
    log_engine.initialize_session(cfg['phase_name'], cfg['device_under_test']['expected_model'])
    run(ssh_target, cfg)
    ssh_target.disconnect()