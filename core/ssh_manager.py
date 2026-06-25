import paramiko
import time

class SSHManager:
    """Robust remote execution handler for the Viavi Lab Ubuntu PC."""
    def __init__(self, host, username, password=None):
        self.host = host
        self.username = username
        self.password = password
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.connected = False

    def connect(self):
        try:
            self.client.connect(self.host, username=self.username, password=self.password)
            self.connected = True
        except Exception as e:
            raise ConnectionError(f"Failed to connect to {self.host}: {str(e)}")

    def execute_command(self, command, timeout=60):
        """Executes a blocking command and returns output."""
        if not self.connected:
            raise ConnectionError("Not connected to SSH server.")
        
        stdin, stdout, stderr = self.client.exec_command(command, timeout=timeout)
        exit_code = stdout.channel.recv_exit_status()
        
        out = stdout.read().decode('utf-8').strip()
        err = stderr.read().decode('utf-8').strip()
        
        # FIX: Clean up the hidden sudo prompt from stderr to prevent polluting the logs
        import re
        err = re.sub(r'^\[sudo\] password for .*?:\s*', '', err).strip()
        
        return exit_code, out, err

    def execute_background(self, command):
        """Executes a background process (like CUDA loads) without blocking."""
        if not self.connected:
             raise ConnectionError("Not connected to SSH server.")
        # Uses nohup to detach the process from the SSH session
        bg_cmd = f"nohup {command} > /dev/null 2>&1 & echo $!"
        stdin, stdout, stderr = self.client.exec_command(bg_cmd)
        pid = stdout.read().decode('utf-8').strip()
        return pid

    def disconnect(self):
        if self.connected:
            self.client.close()
            self.connected = False