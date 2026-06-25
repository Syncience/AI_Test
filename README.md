# **PCIe AI Testing Framework**

An automated, modular Python framework designed to interface with Microchip Switchtec Gen3/Gen4/Gen5 PCIe switches. This backend replaces manual CLI diagnostics with an automated pipeline that stresses the link, captures raw hardware data, evaluates Signal Integrity mathematically, and archives the results.

## **🚀 Key Features**

* **YAML-Driven Architecture:** Zero code changes required between test phases. Swap from Gen3 Evaluation (PM50052) to Gen5 Production (PM50100) simply by pointing to a new config file.  
* **ASPM Defeat via Background Traffic:** Automatically spawns non-interactive SSH CUDA loads (nvbandwidth) to guarantee the PCIe link remains in L0 at maximum speed during signal capture.  
* **Dynamic Signal Visualizer:** \* Parses raw Switchtec ASCII matrices regardless of Gen resolution (e.g., 64x60 vs 128x120).  
  * Automatically stitches wrapped terminal outputs back into a continuous 2D Array.  
  * **Center-of-Mass Tracking:** Dynamically locates the true center of the hardware eye (bypassing CDR phase offsets) and applies a perfectly scaled PCIe Compliance Mask (e.g., 0.30 UI for Gen3, 0.15 UI for Gen5).  
* **Automated Approval Gates:** Local buffering of artifacts with seamless Google Drive archiving upon human approval.

## **📁 Project Structure**

pcie\_ai\_backend/  
├── main\_api.py                 \# Main execution runner / FastAPI entry point  
├── configs/                    \# YAML configuration rules (No logic)  
├── core/  
│   ├── logger.py               \# Standardized multi-line colored logging  
│   ├── ssh\_manager.py          \# Paramiko wrapper handling sudo & path injection  
│   └── gdrive\_api.py           \# Cloud storage synchronization  
├── tests/  
│   ├── load\_generator.py       \# CUDA / nvbandwidth async management  
│   └── cases/                  \# Isolated TC-001 through TC-008 modules  
├── utils/  
│   └── eye\_visualizer.py       \# Matplotlib & Numpy FOM Evaluation engine  
└── local\_storage/              \# Ephemeral storage for logs and matrices

## **🛠️ Installation & Setup**

1. **Clone the repository:**  
   git clone \[https://github.com/your-org/pcie\_ai\_backend.git\](https://github.com/your-org/pcie\_ai\_backend.git)  
   cd pcie\_ai\_backend

2. **Install Python Dependencies:** Requires Python 3.8+.  
   pip install paramiko pyyaml numpy matplotlib fastapi pydantic

3. **Target Node Prerequisites:** The remote Ubuntu test station must have the switchtec userspace tool installed. To utilize load generation, nvbandwidth must be accessible in the system path.

## **💻 Usage**

### **Local CLI Execution**

To run the automated suite directly from your terminal with interactive \[Y/N\] approval gates:

python main\_api.py

### **SaaS Backend Integration (FastAPI)**

The framework is designed to run headlessly behind a web dashboard.

uvicorn main\_api:app \--host 0.0.0.0 \--port 8000

Trigger tests via HTTP POST to /api/tests/start passing the desired YAML config.

## **🧠 Technical Architecture Notes**

* **SSH Login Shells:** Background traffic commands use bash \-lc to force SSH to load interactive profile environments, ensuring paths to /usr/local/bin and CUDA tools are preserved remotely.  
* **PRBS vs. TLP Traffic:** The execution sequencer in main\_api.py strictly isolates active traffic blocks (TC-002, TC-006) from Physical Layer modifications (TC-004, TC-005). Running PRBS concurrently with memory traffic will trigger 0x70b05 MRPC protection faults on Switchtec devices.  
* **Zombie Process Protection:** The load generator employs a robust killall \-9 nvbandwidth command in a finally block to prevent orphaned traffic loops from starving test station resources.