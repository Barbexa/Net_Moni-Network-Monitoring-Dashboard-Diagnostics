import socket
import os
import json
from pathlib import Path
import openpyxl
import smtplib
import time
from dotenv import load_dotenv

from email.mime.text import MIMEText
from email.header import Header

last_email_time = 0

def send_alert_email(device_name, memory_val, speed_mbps, drops, alert_reason):
    global last_email_time
    current_time = time.time()
    
    if current_time - last_email_time < 60:
        print(f"[⏳ EMAIL SKIPPED] Cooldown active. Last alert sent < 60s ago.")
        return

    
    load_dotenv()

    try:
        sender_email = "barbex.jy@gmail.com"
        app_password = os.getenv("GMAIL_APP_PASSWORD")
        receiver_email = "barbex.jy@gmail.com"
        
        body = (
            f"NetPulse Network Disruption / Resource Alert!\n\n"
            f"Node Name: {device_name}\n"
            f"Trigger Reason: {alert_reason}\n"
            f"RAM Load: {memory_val}%\n"
            f"Incoming Network Speed: {speed_mbps} MB/s\n"
            f"Packet Drops Detected: {drops}\n\n"
            f"Action Required: Check network interface or host load."
        )
        
        msg = MIMEText(body, 'plain', 'utf-8')
        msg['Subject'] = Header(f"🚨 ALERT: [{alert_reason}] on Node {device_name}", 'utf-8')
        msg['From'] = sender_email
        msg['To'] = receiver_email

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.ehlo()
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()
        
        last_email_time = current_time
        print(f"[📧 ALERT SENT] Notification dispatched for {device_name} ({alert_reason}).")
        
    except Exception as e:
        print(f"[!] Email dispatch failed: {e}")

def start_central_server(port=5000):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    host = '0.0.0.0'
    server_socket.bind((host, port))
    server_socket.listen(5)
    
    print(f"[=== Net_Moni Central Engine Listening on Port {port} ===]")
    
    while True:
        connection, client_address = server_socket.accept()
        raw_bytes = connection.recv(2048)
        
        if raw_bytes:
            try:
                decoded_data = raw_bytes.decode('utf-8')
                
                # Check if payload is JSON or legacy Pipe-delimited text
                if decoded_data.startswith('{'):
                    data = json.loads(decoded_data)
                    dev_name = data.get('device_name', 'Unknown-Host')
                    os_type = data.get('os_type', 'Windows')
                    status = data.get('status', 'NORMAL')
                    cpu_val = float(data.get('cpu', 0.0))
                    ram_val = float(data.get('ram', 0.0))
                    latency_val = float(data.get('latency', 0.0))
                    packet_drops = int(data.get('packet_loss', 0))
                    speed_mbps = float(data.get('speed_mbps', 0.0))
                    tcp_count = int(data.get('tcp_count', 0))
                    udp_count = int(data.get('udp_count', 0))
                    icmp_count = int(data.get('icmp_count', 0))
                else:
                    # Fallback for pipe string format: dev|os|status|cpu|ram|speed|drops
                    fields = decoded_data.split('|')
                    dev_name = fields[0]
                    os_type = fields[1]
                    status = fields[2]
                    cpu_val = float(fields[3])
                    ram_val = float(fields[4])
                    speed_mbps = float(fields[5])
                    packet_drops = int(fields[6])
                    latency_val = 15.0
                    tcp_count, udp_count, icmp_count = 65, 25, 10
                
                print(f"[RECV] Node: {dev_name} | Latency: {latency_val}ms | Drops: {packet_drops} | Status: {status}")
                
                # 1. FILE LOGGING
                log_dir = Path('system_logs')
                log_dir.mkdir(exist_ok=True)
                log_file = log_dir / 'network_history.txt'
                
                with open(log_file, 'a') as f:
                    f.write(f"Device: {dev_name} | CPU: {cpu_val}% | RAM: {ram_val}% | Latency: {latency_val}ms | Drops: {packet_drops} | Status: {status}\n")
                    
                # 2. EXCEL LOGGING
                excel_path = 'Network_Status_Report.xlsx'
                headers = [
                    "Device Name", "OS Platform", "Status", "CPU (%)", "RAM (%)", 
                    "Latency (ms)", "Packet Loss (%)", "RX Speed (MB/s)", 
                    "TCP_Count", "UDP_Count", "ICMP_Count"
                ]
                
                if not os.path.exists(excel_path):
                    wb = openpyxl.Workbook()
                    sheet = wb.active
                    sheet.title = "Live Metrics"
                    sheet.append(headers)
                    wb.save(excel_path)
                    
                wb = openpyxl.load_workbook(excel_path)
                sheet = wb.active
                sheet.append([
                    dev_name, os_type, status, cpu_val, ram_val, 
                    latency_val, packet_drops, speed_mbps, 
                    tcp_count, udp_count, icmp_count
                ])
                wb.save(excel_path)
                
                # 3. DISRUPTION DETECTION & ALERTING
                alert_reasons = []
                if packet_drops > 0:
                    alert_reasons.append(f"Network Disruption ({packet_drops} Drops)")
                if speed_mbps > 50.0:
                    alert_reasons.append(f"Traffic Spike ({speed_mbps} MB/s)")
                if ram_val > 80.0 or status == "CRITICAL":
                    alert_reasons.append("High Memory Utilization")
                    
                if alert_reasons:
                    send_alert_email(dev_name, ram_val, speed_mbps, packet_drops, " | ".join(alert_reasons))
                    
            except Exception as parse_err:
                print(f"[!] Error processing payload: {parse_err}")
                
        connection.close()

if __name__ == "__main__":
    start_central_server(port=5000)