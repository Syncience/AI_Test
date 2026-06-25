import logging
import os
from datetime import datetime

class HardwareLogger:
    """
    Handles bold/colored terminal output and buffers logs in memory.
    Now properly parses multi-line inputs so every line gets formatted.
    """
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    RESET = '\033[0m'

    def __init__(self):
        self.log_dir = "local_storage/logs"
        os.makedirs(self.log_dir, exist_ok=True)
        self.session_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = None
        self.log_buffer = []

    def initialize_session(self, phase, device_model):
        filename = f"{self.session_timestamp}_{phase}_{device_model}_execution.log"
        self.log_file = os.path.join(self.log_dir, filename)
        
        self.log_buffer.append(f"=== PCIe Hardware Test Execution Log ===\n")
        self.log_buffer.append(f"Timestamp: {self.session_timestamp}\n")
        self.log_buffer.append(f"Phase: {phase} | Target: {device_model}\n")
        self.log_buffer.append(f"========================================\n\n")

    def log(self, level, tc, sub_proc, message):
        """Formats log, handles multiline breaks, and saves to buffer."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Split message by newlines to ensure formatting stays intact on errors
        lines = str(message).split('\n')
        
        for line in lines:
            if not line.strip():
                continue
                
            file_msg = f"[{timestamp}][{tc}][{sub_proc}] {level}: {line}\n"
            self.log_buffer.append(file_msg)

            # Print to Terminal with Colors
            color = self.RESET
            bold = ""
            if "PASS" in line or level == "PASS":
                color = self.GREEN
                bold = self.BOLD
            elif "FAIL" in line or level == "ERROR":
                color = self.RED
                bold = self.BOLD
            elif level == "INFO":
                color = self.CYAN

            console_msg = f"[{self.YELLOW}{timestamp}{self.RESET}][{self.BOLD}{tc}{self.RESET}][{sub_proc}] {bold}{color}{line}{self.RESET}"
            print(console_msg)

    def save_log_to_host(self):
        if self.log_file and self.log_buffer:
            with open(self.log_file, 'w') as f:
                f.writelines(self.log_buffer)
            self.log("INFO", "SYS", "Logger", f"Execution log successfully saved to host: {self.log_file}")
            
        return self.log_file

log_engine = HardwareLogger()