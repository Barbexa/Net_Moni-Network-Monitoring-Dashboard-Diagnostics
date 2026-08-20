import streamlit as st
import pandas as pd
import os
import time

st.set_page_config(page_title="NetPulse Security & Health", layout="wide")

st.title("Net_Moni: Network Monitoring Dashboard & Diagnostics")
st.markdown("### Active Host Tracking & Port Audit Dashboard")

excel_file = 'Network_Status_Report.xlsx'

if os.path.exists(excel_file):
    df = pd.read_excel(excel_file)
    
    if not df.empty:
        latest = df.iloc[-1]
        
        # Safe column definitions across schema updates
        ram_col = 'RAM (%)' if 'RAM (%)' in df.columns else 'Memory Usage (%)'
        cpu_col = 'CPU (%)' if 'CPU (%)' in df.columns else 'CPU Load (%)'
        latency_col = 'Latency (ms)' if 'Latency (ms)' in df.columns else 'Ping Latency (ms)'
        loss_col = 'Packet Loss (%)' if 'Packet Loss (%)' in df.columns else 'Loss (%)'
        
        # -------------------------------------------------------------
        # 1. HEADER: GLOBAL STATUS & ALERTS
        # -------------------------------------------------------------
        latest_status = latest.get('Status', 'NORMAL')
        active_alerts = len(df[df['Status'] == 'CRITICAL']) if 'Status' in df.columns else 0
        
        status_color = "🟢 HEALTHY" if latest_status == "NORMAL" else "🔴 ATTENTION REQUIRED"
        
        h1, h2, h3 = st.columns(3)
        h1.metric("Global Network Status", status_color)
        h2.metric("Active Alert Events", f"{active_alerts} Events logged")
        h3.metric("Last Audited Host", latest.get('Device Name', '127.0.0.1'))

        st.divider()

        # -------------------------------------------------------------
        # 2. MAIN VIEW: ANALYTICS & CHARTS
        # -------------------------------------------------------------
        c1, c2 = st.columns([2, 1])

        with c1:
            st.subheader("📈 Host Diagnostics Overview")
            valid_overview_cols = [c for c in [latency_col, ram_col, cpu_col] if c in df.columns]
            if valid_overview_cols:
                st.line_chart(df[valid_overview_cols])
            else:
                st.caption("Awaiting telemetry metrics for overview chart...")

        with c2:
            st.subheader("📊 Protocol Distribution")
            
            # Detect protocol column in your dataset
            proto_col = 'Protocol' if 'Protocol' in df.columns else ('Transport' if 'Transport' in df.columns else None)
            
            if proto_col:
                # Dynamically count TCP, UDP, and ICMP occurrences across log entries
                counts = df[proto_col].value_counts().to_dict()
                
                protocol_data = pd.DataFrame({
                    "Protocol": ["TCP", "UDP", "ICMP"],
                    "Packets": [
                        counts.get("TCP", 0),
                        counts.get("UDP", 0),
                        counts.get("ICMP", 0)
                    ]
                })
            else:
                # If separate columns are used in latest row payload
                tcp_val = int(latest.get('TCP_Count', latest.get('TCP', 0)))
                udp_val = int(latest.get('UDP_Count', latest.get('UDP', 0)))
                icmp_val = int(latest.get('ICMP_Count', latest.get('ICMP', 0)))
                
                protocol_data = pd.DataFrame({
                    "Protocol": ["TCP", "UDP", "ICMP"],
                    "Packets": [tcp_val, udp_val, icmp_val]
                })

            st.vega_lite_chart(protocol_data, {
                'mark': {'type': 'arc', 'innerRadius': 40},
                'encoding': {
                    'theta': {'field': 'Packets', 'type': 'quantitative'},
                    'color': {'field': 'Protocol', 'type': 'nominal'}
                }
            }, use_container_width=True)

        st.divider()

        # Detailed Side-by-Side Diagnostic Charts
        g1, g2 = st.columns(2)

        with g1:
            st.write("### Resource Utilization Over Time")
            valid_resource_cols = [c for c in [ram_col, cpu_col] if c in df.columns]
            if valid_resource_cols:
                st.line_chart(df[valid_resource_cols])
            else:
                st.caption("No resource columns found in log file.")

        with g2:
            st.write("### Network Latency & Packet Loss")
            valid_net_cols = [c for c in [latency_col, loss_col] if c in df.columns]
            if valid_net_cols:
                st.line_chart(df[valid_net_cols])
            else:
                st.caption("No network latency columns found in log file.")

        st.divider()

        # -------------------------------------------------------------
        # 3. BOTTOM VIEW: DATA TABLES & SECURITY EVENT LOGS
        # -------------------------------------------------------------
        t1, t2 = st.columns(2)

        with t1:
            st.subheader("🖥️ Active Monitored Hosts")
            host_cols = [c for c in ['Device Name', 'Status', ram_col, cpu_col] if c in df.columns]
            if host_cols:
                st.dataframe(df.tail(5)[host_cols])
            else:
                st.dataframe(df.tail(5))

        with t2:
            st.subheader("📋 Security & System Log Feed")
            
            def highlight_critical(val):
                color = '#ff4b4b' if val == 'CRITICAL' else '#21c354'
                return f'background-color: {color}; color: white; font-weight: bold;'

            if 'Status' in df.columns:
                styled_df = df.tail(5).style.map(highlight_critical, subset=['Status'])
                st.dataframe(styled_df)
            else:
                st.dataframe(df.tail(5))

        # Refresh UI cycle
        time.sleep(3)
        st.rerun()

    else:
        st.info("⌛ Telemetry log file is empty. Waiting for network socket data...")
        time.sleep(3)
        st.rerun()
else:
    st.info("⌛ Awaiting incoming socket telemetry data... Start client and server scripts to begin.")
    time.sleep(3)
    st.rerun()