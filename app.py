import streamlit as st
import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image
import tempfile
import plotly.graph_objects as go
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
import requests
import csv
import os
from datetime import datetime
import threading

model = YOLO("v8_best.pt")

CLASS_WEIGHTS = {
    0: 10,  
    1: 10,  
    2: 5,
    3: 3,
    4: 2,
    5: 1
}

CLASS_NAMES = {
    0: "Open",
    1: "Short",
    2: "Mousebite",
    3: "Spur",
    4: "Copper",
    5: "Pinhole"
}

def compute_severity(box, score, cls, img_area):
    x1, y1, x2, y2 = box
    area = (x2 - x1) * (y2 - y1)
    area_norm = area / img_area
    class_weight = CLASS_WEIGHTS[int(cls)] / 10

    severity = (
        0.5 * area_norm +
        0.3 * score +
        0.2 * class_weight
    )
    return severity

def compute_context_boost(detections, i):
    current = detections[i]
    x1, y1, x2, y2 = current["box"]
    
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2

    boost = 0

    for j, other in enumerate(detections):
        if i == j:
            continue
        
        ox1, oy1, ox2, oy2 = other["box"]
        ocx = (ox1 + ox2) / 2
        ocy = (oy1 + oy2) / 2
        
        dist = ((cx - ocx)**2 + (cy - ocy)**2) ** 0.5
        
        if dist < 50:  
            boost += 0.05
    
    return min(boost, 0.2)  

def get_severity_label(sev):
    if sev > 0.7:
        return "Critical"
    elif sev > 0.5:
        return "Moderate"
    else:
        return "Minor"
    
def trigger_disposal_email(board_id, composition, quantity, image_path, receiver_email):
    """Sends an automated quotation request to an e-waste agent."""
    sender_email = "sriraamcrilley918@gmail.com" 
    password = os.getenv("APP_PASSWORD")               

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = f"Automated E-Waste Disposal Request - Batch {board_id}"

    body = f"""
    Hello E-Waste Disposal Team,

    We have a critical defect board slated for disposal. Please find the details below for a quotation:
    
    - Board ID: {board_id}
    - Quantity: {quantity} unit(s)
    - Estimated Composition: {composition}
    - Time Logged: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

    An image of the defective board is attached for your reference.
    Please reply with an estimated disposal cost.
    
    Automated QC System
    """
    msg.attach(MIMEText(body, 'plain'))

    try:
        with open(image_path, 'rb') as fp:
            img_data = fp.read()
            image = MIMEImage(img_data, name=os.path.basename(image_path))
            msg.attach(image)
            
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

def create_rework_ticket(board_id, defects):
    """Sends a payload to a ticketing system via Webhook."""
    WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL") 
        
    defect_summary = ", ".join([f"{d['class']} (Sev: {d['severity']:.2f})" for d in defects])
    
    payload = {
        "text": f"🛠️ *Rework Required: Board {board_id}*\n*Defects Found:* {defect_summary}\n*Action:* Please route to Station 4 for manual rework."
    }
    
    try:
        response = requests.post(WEBHOOK_URL, json=payload)
        return response.status_code == 200
    except Exception as e:
        print(f"Failed to create ticket: {e}")
        return False

def log_minor_defects(board_id, defects, log_file="qa_defect_log.csv"):
    """Logs minor defects to a CSV for Statistical Process Control (SPC)."""
    file_exists = os.path.isfile(log_file)
    
    with open(log_file, mode='a', newline='') as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(['Timestamp', 'Board_ID', 'Defect_Class', 'Severity_Score', 'BBox_Coords'])
            
        for d in defects:
            writer.writerow([
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                board_id,
                d['class'],
                round(d['severity'], 3),
                str(d['box'])
            ])


st.title("PCB Defect Detection with Severity Analysis")

uploaded_file = st.file_uploader("Upload PCB Image", type=["jpg", "png"])

if uploaded_file:
    tfile = tempfile.NamedTemporaryFile(delete=False)
    tfile.write(uploaded_file.read())

    img = cv2.imread(tfile.name)
    h, w = img.shape[:2]
    img_area = h * w

    st.image(img, caption="Uploaded Image", channels="BGR")

    results = model.predict(source=img, conf=0.25, verbose=False)

    processed_results = []

    for r in results:
        img = r.orig_img
        h, w = img.shape[:2]
        img_area = h * w
        
        boxes = r.boxes.xyxy.cpu().numpy()
        scores = r.boxes.conf.cpu().numpy()
        classes = r.boxes.cls.cpu().numpy()
        
        detections = []
        
        
        for box, score, cls in zip(boxes, scores, classes):
            severity = compute_severity(box, score, cls, img_area)
            
            detections.append({
                "box": box,
                "score": score,
                "class": int(cls),
                "severity": severity
            })
        
        for i in range(len(detections)):
            boost = compute_context_boost(detections, i)
            detections[i]["severity"] += boost
        
        processed_results.append((img, detections))

    
    severity_scores = [d["severity"] for d in detections]

    if len(severity_scores) > 0:
        SEVERITY_THRESHOLD = np.mean(severity_scores)
    else:
        SEVERITY_THRESHOLD = 0.3

    TOP_K = 5

    filtered = [
    d for d in detections
    if d["severity"] >= SEVERITY_THRESHOLD]

    filtered = sorted(filtered, key=lambda x: x["severity"], reverse=True)
    filtered = filtered[:TOP_K]

    
    output_img = img.copy()

    for d in detections:
        x1, y1, x2, y2 = map(int, d["box"])
        sev = d["severity"]

        if sev > 0.6:
            color = (0, 0, 255)
        elif sev > 0.4:
            color = (0, 165, 255)
        else:
            color = (0, 255, 255)

        label = f"S:{sev:.2f}"

        cv2.rectangle(output_img, (x1, y1), (x2, y2), color, 2)
        cv2.putText(output_img, label, (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

    st.image(output_img, caption="Filtered Defects (Severity-Based)", channels="BGR")

    st.subheader("Detected Defects (Ranked)")

    

    output_lines = []

    for i, d in enumerate(filtered):
        class_name = CLASS_NAMES.get(d['class'], "Unknown")
        label = get_severity_label(d["severity"])
    
        st.write(f"#{i+1} → {class_name} | {label} | Score: {d['severity']:.3f}")



    st.divider()
    st.subheader("Board Health Summary")

    if len(severity_scores) > 0:
        worst_defect = max(severity_scores)
        cumulative_penalty = sum(severity_scores) * 0.15 
        board_score = worst_defect + cumulative_penalty
    else:
        board_score = 0.0

    if board_score >= 1.2:
        board_status = "CRITICAL DEFECTS - TO BE DISCARDED"
        status_color = "#FF4B4B" # Red
    elif board_score >= 0.6:
        board_status = "MODERATE DEFECTS - TO BE REWORKED"
        status_color = "#FFA500" # Orange
    elif board_score > 0:
        board_status = "MINOR DEFECTS - TO BE INSPECTED"
        status_color = "#FACA2B" # Yellow
    else:
        board_status = "PASS - NO DEFECTS DETECTED"
        status_color = "#00CC96" # Green

    st.markdown(
        f"<h3 style='text-align: center; color: {status_color};'>{board_status}</h3>", 
        unsafe_allow_html=True
    )

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=board_score,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': "Aggregate Board Severity", 'font': {'size': 20}},
        gauge={
            'axis': {'range': [0, max(2.0, board_score + 0.5)], 'tickwidth': 1, 'tickcolor': "darkgray"},
            'bar': {'color': "skyblue"},
            'bgcolor': "white",
            'borderwidth': 2,
            'bordercolor': "gray",
            'steps': [
                {'range': [0, 0.6], 'color': "rgba(0, 204, 150, 1)"},    # Green zone
                {'range': [0.6, 1.2], 'color': "rgba(255, 165, 0, 1)"},  # Orange zone
                {'range': [1.2, max(2.0, board_score + 0.5)], 'color': "rgba(255, 75, 75, 1)"} # Red zone
            ],
            'threshold': {
                'line': {'color': "black", 'width': 4},
                'thickness': 0.75,
                'value': board_score
            }
        }
    ))

    fig.update_layout(height=400, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig, use_container_width=True)

    current_board_id = f"PCB-{datetime.now().strftime('%H%M%S')}"

    st.divider()
    st.subheader("Automated System Actions")

    
    if board_status == "CRITICAL DEFECTS - TO BE DISCARDED":
        st.error("Critical failure detected. Routing to E-Waste.")
        if st.button("Trigger E-Waste Quotation Protocol"):
            with st.spinner("Compiling email and attaching diagnostic image..."):
                temp_img_path = "temp_critical_board.jpg"
                cv2.imwrite(temp_img_path, output_img)
                
                success = trigger_disposal_email(
                    board_id=current_board_id,
                    composition="FR4, 1oz Copper, HASL Finish",
                    quantity=1,
                    image_path=temp_img_path,
                    receiver_email="sriraam.av2023@vitstudent.ac.in"
                )
                if success:
                    st.success("Quotation request sent to E-Waste Disposal Agent.")
                else:
                    st.warning("Failed to send email. Check credentials and terminal logs.")

    elif board_status == "MODERATE DEFECTS - TO BE REWORKED":
        st.warning("Action required. Routing to manual rework station.")
        if st.button("Generate Rework Ticket"):
            with st.spinner("Pinging ticketing webhook..."):
                success = create_rework_ticket(current_board_id, filtered)
                if success:
                    st.success(f"Ticket generated for Board {current_board_id}!")
                else:
                    st.info("Webhook simulated! (Replace the URL in code with a real Slack/Jira webhook to see it live).")

    elif board_status == "MINOR DEFECTS - TO BE INSPECTED":
        st.info("No immediate action required. Logging for process control.")
        if st.button("Log to QA Database"):
            log_minor_defects(current_board_id, filtered)
            st.success(f"Minor defects logged to 'qa_defect_log.csv' for SPC tracking.")
            
    else:
        st.success("Board passed. Routing to packaging.")