# 🔍 Context-Aware PCB Defect Detection and Automated Triage System

## 📌 Overview

This repository contains the code for an end-to-end Automated Optical Inspection (AOI) pipeline for Printed Circuit Boards (PCBs). Moving beyond simple binary defect detection, this system utilizes single-stage **YOLO architectures** coupled with a **Custom Contextual Severity Engine** to assign a manufacturing severity score to each board.

The system automatically translates deep learning pixel detections into actionable factory routing events:

  * 🔴 **Critical (Score $\ge$ 1.2):** Triggers an automated SMTP protocol to request an e-waste disposal quotation with image attachments.
  * 🟠 **Moderate (0.6 $\le$ Score \< 1.2):** Pings a Slack API Webhook to auto-generate a manual rework ticket for factory floor managers.
  * 🟡 **Minor (Score \< 0.6):** Passively logs coordinates and classes into a local CSV database for Statistical Process Control (SPC).

## ✨ Key Features

  * **Multi-Model Benchmarking:** Evaluates YOLOv8 through YOLOv26. (YOLOv8 achieved the highest structural precision at 0.7622 mAP@0.5:0.95, while YOLOv9 yielded peak recall).
  * **Contextual Severity Heuristic:** Calculates defect severity based on normalized bounding box area, predefined class weights (Shorts/Opens \> Pinholes), and model confidence.
  * **Spatial Clustering Algorithm:** Includes an $O(n^2)$ context boost that penalizes PCBs with tightly clustered micro-defects.
  * **Interactive UI:** Built with Streamlit, featuring dynamic Plotly gauge meters to visualize board health in real-time.
  * **Zero-Delay Routing:** Non-blocking asynchronous API triggers for seamless factory software integration.

## 🗂️ Dataset

This project uses the **DeepPCB Dataset**, consisting of 1,500 image pairs (defect-free templates and defective tested images). The models are trained to detect six classes: `Open`, `Short`, `Mousebite`, `Spur`, `Copper`, and `Pinhole`.

  * *Data Augmentation applied:* Mosaic (100%), Horizontal/Vertical Flips (50%), Spatial Translation (10%).

## 🛠️ Installation & Setup

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/SriraamAV/Context-Aware-PCB-Triage.git
    cd Context-Aware-PCB-Triage
    ```

2.  **Create a virtual environment (Recommended):**

    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use: venv\Scripts\activate
    ```

3.  **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment Variables:**

      * Open `factory_hooks.py` and update the `WEBHOOK_URL` with your Slack integration link.
      * Update the sender email and generate an **App Password** for the SMTP mailer. *(Do not commit your raw password\!)*

## 🚀 Usage

To launch the Streamlit user interface:

```bash
streamlit run app.py
```

1.  Upload a 640x640 PCB test image via the UI.
2.  The headless YOLO engine will infer bounding boxes.
3.  The custom severity engine will calculate the total Board Score.
4.  Use the generated buttons to trigger the corresponding QA action (Email/Webhook/Log).

## 📂 Project Structure

```text
📦 Context-Aware-PCB-Triage
 ┣ 📂 weights                 # Saved YOLO .pt model weights (e.g., best.pt)
 ┣ 📂 demo_images             # Sample PCB images for testing
 ┣ 📜 app.py                  # Main Streamlit application and UI layout
 ┣ 📜 severity_engine.py      # Spatial clustering and mathematical weighting logic
 ┣ 📜 factory_hooks.py        # External API triggers (Slack Webhooks, SMTP Mailer)
 ┣ 📜 yolo_train.ipynb        # Jupyter Notebook detailing the DeepPCB training pipeline
 ┣ 📜 requirements.txt        # Python dependencies
 ┗ 📜 README.md
```

## 👨‍💻 Author

**Sriraam A V** (23BCE0929)
*Vellore Institute of Technology, School of Computer Science and Engineering*

-----

*Developed as the Course Project for BCSE417L - Machine Vision (Winter Semester 2025-26)*
