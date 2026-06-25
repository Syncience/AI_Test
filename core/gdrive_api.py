import os
import time
import glob
from core.logger import log_engine

class GDriveArchiveManager:
    """
    Handles bulk uploads and cleanup based strictly on the Session ID.
    This guarantees we never accidentally upload files from a previous run.
    """
    def __init__(self):
        self.connected = False

    def authenticate(self):
        time.sleep(1) # Mock OAuth
        self.connected = True
        return True

    def upload_session_files(self, session_id):
        """Finds both the log file AND the heatmap/matrix files for the specific session."""
        if not self.connected:
            self.authenticate()

        # Gather files using the session_id prefix to ensure no mixing
        files_to_upload = glob.glob(f"local_storage/logs/{session_id}_*.log")
        files_to_upload.extend(glob.glob(f"local_storage/pending_approval/{session_id}_*"))

        if not files_to_upload:
            return None

        log_engine.log("INFO", "G-DRIVE", "Upload", f"Uploading {len(files_to_upload)} files for Session {session_id}...")

        uploaded_links = []
        for filepath in files_to_upload:
            filename = os.path.basename(filepath)
            time.sleep(0.5) # Mock network transfer
            uploaded_links.append(f"https://drive.google.com/file/d/mock_{filename}")
            
            # Clean up after successful upload
            os.remove(filepath)

        log_engine.log("PASS", "G-DRIVE", "Complete", f"Session {session_id} successfully archived and cleaned from host.")
        return uploaded_links

    def delete_session_files(self, session_id):
        """Called if the user clicks REJECT. Deletes files so they don't double-save later."""
        files_to_delete = glob.glob(f"local_storage/logs/{session_id}_*.log")
        files_to_delete.extend(glob.glob(f"local_storage/pending_approval/{session_id}_*"))
        
        count = 0
        for filepath in files_to_delete:
            os.remove(filepath)
            count += 1
            
        if count > 0:
            log_engine.log("INFO", "SYS", "Cleanup", f"Rejected Session {session_id}. {count} files securely deleted.")
        return count

archive_engine = GDriveArchiveManager()