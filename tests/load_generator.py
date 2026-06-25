import time
from core.logger import log_engine

def start_cuda_load(ssh, config):
    """
    Starts an infinite loop of nvbandwidth to guarantee continuous PCIe traffic.
    This ensures the GPU load does not finish before TC-006 can capture the eye.
    """
    tc = "PRE-TEST"
    load_config = config.get('load_generator', {})
    cuda_args = load_config.get('args', '').strip()
    
    msg = f"Starting continuous background CUDA nvbandwidth load (Args: '{cuda_args}')" if cuda_args else "Starting continuous background CUDA nvbandwidth load..."
    log_engine.log("INFO", tc, "LoadGen", msg)
    
    # FIX: Added '-lc' to bash to force a Login Shell.
    # SSH non-interactive environments strip out custom $PATH and $LD_LIBRARY_PATH variables.
    # 'bash -lc' forces the SSH session to load the user's normal terminal environment,
    # ensuring nvbandwidth runs exactly like it does manually!
    # ALSO: Logging output to /tmp/nvbandwidth_load.log so we can debug any crashes.
    cmd = f"nohup bash -lc 'while true; do nvbandwidth {cuda_args}; sleep 0.1; done' > /tmp/nvbandwidth_load.log 2>&1 & echo $!"
    
    exit_code, out, err = ssh.execute_command(cmd)
    
    # The command returns the PID of the background bash loop
    if out.strip().isdigit():
        pid = out.strip()
        log_engine.log("INFO", tc, "LoadGen", f"Continuous CUDA load running on PID {pid}.")
        time.sleep(3)  # Give the GPU a few seconds to ramp up to maximum traffic
        return pid
        
    log_engine.log("ERROR", tc, "LoadGen", f"Failed to start load. Output: {out} | Err: {err}")
    return None

def stop_cuda_load(ssh, pid):
    """Kills the continuous background traffic loop."""
    tc = "POST-TEST"
    
    log_engine.log("INFO", tc, "LoadGen", f"Terminating continuous CUDA load (PID {pid})...")
    
    if pid:
        # Kill the infinite bash loop
        ssh.execute_command(f"kill -9 {pid} > /dev/null 2>&1")
        
    # Explicitly killall to wipe out any active nvbandwidth child processes 
    ssh.execute_command("killall -9 nvbandwidth > /dev/null 2>&1")
    
    log_engine.log("INFO", tc, "LoadGen", "CUDA load successfully terminated.")