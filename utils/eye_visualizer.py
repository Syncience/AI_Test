import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import re
import os
from core.logger import log_engine

# ==============================================================================
# REFERENCE: FOM (Figure of Merit) & BER Calculation
# ------------------------------------------------------------------------------
# In PCIe testing, the FOM represents the robustness of the Eye Pattern.
# Theoretical FOM = (Eye_Width_ps * Eye_Height_mV) - Target_Jitter_Penalty
# ==============================================================================

def analyze_and_plot(matrix_filepath, ber_threshold=0, debug=True):
    """
    Parses ASCII matrix dynamically, tracks the true center of mass of the eye,
    applies the standard PCIe UI mask, and generates a heatmap PNG.
    """
    tc = "TC-007"
    log_engine.log("INFO", tc, "Analysis", f"Parsing matrix with BER Threshold: {ber_threshold}")
    
    matrix_dict = {}  
    gen_speed = 4 # Default fallback
    
    if debug: log_engine.log("INFO", tc, "Debug", f"Opening file for parsing: {matrix_filepath}")
    
    try:
        with open(matrix_filepath, 'r') as f:
            for line in f:
                sline = line.strip()
                
                # Dynamically extract PCIe Generation from the Switchtec header
                if "Gen " in sline and "Eye Observation" in sline:
                    match = re.search(r'Gen\s+(\d+)', sline)
                    if match:
                        gen_speed = int(match.group(1))
                        if debug: log_engine.log("INFO", tc, "Debug", f"Detected PCIe Generation: Gen {gen_speed}")
                
                # Skip column headers
                if sline.startswith("0 0") or sline.startswith("0 1"):
                    continue
                    
                # Match: Optional leading space -> Row Index -> AT LEAST TWO spaces -> Data
                match = re.match(r'^\s*(\d+)\s{2,}([\.\d\s]+)$', line.rstrip('\n\r'))
                if match:
                    row_idx = int(match.group(1))
                    data_str = match.group(2)
                    parts = data_str.split()
                    
                    # Convert '.' to 0, otherwise keep the integer hit count
                    row_data = [0 if p == '.' else int(p) for p in parts if p == '.' or p.isdigit()]
                    
                    if len(row_data) > 0:
                        if row_idx not in matrix_dict:
                            matrix_dict[row_idx] = []
                        # Extend the row with the newly found columns to build the full width
                        matrix_dict[row_idx].extend(row_data)
                            
    except FileNotFoundError:
        log_engine.log("ERROR", tc, "Parse", f"Matrix file not found: {matrix_filepath}")
        return False, None
                    
    if not matrix_dict:
        log_engine.log("ERROR", tc, "Parse", "No valid matrix data found in file.")
        return False, None

    # Sort rows from highest index (e.g., 63) down to lowest (0)
    sorted_rows = sorted(matrix_dict.keys(), reverse=True)
    matrix = [matrix_dict[r] for r in sorted_rows]

    # Standardize row lengths to create a perfect 2D Numpy array
    # FIX 1: Pad with the maximum error value (instead of 0) so we don't accidentally create fake "open eye" space on the edges!
    fallback_pad = max([max(row) for row in matrix if row]) if matrix else 9
    max_len = max(len(row) for row in matrix)
    padded_matrix = [row + [fallback_pad]*(max_len - len(row)) for row in matrix]
    np_matrix = np.array(padded_matrix)

    total_height, total_width = np_matrix.shape
    
    # FIX 2: Dynamic Eye Centering (Center of Mass)
    # Hardware CDRs have a phase offset, meaning the true eye is rarely at exactly total_width / 2.
    # We find the median coordinates of all '0' (error-free) pixels to lock onto the true eye center.
    zero_coords = np.argwhere(np_matrix == 0)
    if len(zero_coords) > 0:
        center_y = int(np.median(zero_coords[:, 0]))
        center_x = int(np.median(zero_coords[:, 1]))
        if debug: log_engine.log("INFO", tc, "Debug", "True Eye Center calculated via Center of Mass (0-error median).")
    else:
        # Fallback if the eye is completely closed and noisy
        center_y, center_x = total_height // 2, total_width // 2
        if debug: log_engine.log("WARNING", tc, "Debug", "Eye is completely closed. Falling back to geometric center.")
    
    # True Hardware Mask calculation based on actual PCIe UI Specifications
    # Gen3 = 0.30 UI, Gen4 = 0.20 UI, Gen5 = 0.15 UI
    ui_multipliers = {3: 0.30, 4: 0.20, 5: 0.15}
    ui_width = ui_multipliers.get(gen_speed, 0.20)
    
    mask_w = max(4, int(total_width * ui_width))
    mask_h = max(4, int(total_height * 0.25))
    
    if debug: 
        log_engine.log("INFO", tc, "Debug", f"Hardware Spec Target: {ui_width*100}% UI Width")
        log_engine.log("INFO", tc, "Debug", f"Reconstructed Matrix Shape: {total_width}w x {total_height}h")
        log_engine.log("INFO", tc, "Debug", f"Geometric Grid Center: ({total_width // 2}, {total_height // 2})")
        log_engine.log("INFO", tc, "Debug", f"Calculated True Eye Center: ({center_x}, {center_y})")
        log_engine.log("INFO", tc, "Debug", f"Calculated Mask Size: {mask_w}w x {mask_h}h")
    
    center_region = np_matrix[
        max(0, center_y - mask_h//2) : min(total_height, center_y + mask_h//2),
        max(0, center_x - mask_w//2) : min(total_width, center_x + mask_w//2)
    ]
    
    # Judge result based on dynamic threshold from the FastAPI/YAML config
    error_sum = np.sum(center_region)
    if debug: log_engine.log("INFO", tc, "Debug", f"Total Error Sum inside Center Region: {error_sum}")
    
    ber_pass = error_sum <= ber_threshold
    
    if ber_pass:
        log_engine.log("PASS", tc, "Eval", f"PASS: Inner mask errors ({error_sum}) within threshold ({ber_threshold}).")
    else:
        log_engine.log("ERROR", tc, "Eval", f"FAIL: Mask errors ({error_sum}) exceeded threshold ({ber_threshold}). Poor FOM.")

    # Safely handle custom manual file names like 'man_eye.txt'
    img_filename = os.path.basename(matrix_filepath).replace("_raw_matrix.txt", "_heatmap.png").replace(".txt", "_heatmap.png")
    img_filepath = os.path.join(os.path.dirname(matrix_filepath), img_filename)

    # Plot the Heatmap using Matplotlib
    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(np_matrix, cmap='hot', interpolation='nearest', aspect='auto')
    plt.colorbar(im, label='Bit Error Intensity')
    
    # Draw the Compliance Mask bounding box
    rect = patches.Rectangle(
        (center_x - mask_w/2, center_y - mask_h/2), mask_w, mask_h,
        linewidth=2, edgecolor='cyan', facecolor='none', linestyle='--'
    )
    ax.add_patch(rect)
    
    # Plot a small green dot exactly at the Center of Mass
    ax.plot(center_x, center_y, 'go', markersize=5, label="Center of Mass")
    ax.legend(loc="upper right")
    
    plt.title(f'PCIe Gen {gen_speed} Eye Diagram ({total_width}x{total_height})')
    plt.savefig(img_filepath)
    plt.close()
    
    log_engine.log("INFO", tc, "Visualizer", f"Heatmap generated: {img_filename}")
    
    return ber_pass, img_filepath