from scapy.all import sniff, IP, TCP, UDP, ICMP

def capture_protocol_breakdown(packet_count=50):
    """
    Captures a small sample of network traffic and categorizes by protocol.
    Requires Admin privileges.
    """
    counts = {"TCP": 0, "UDP": 0, "ICMP": 0, "Other": 0}
    
    try:
        packets = sniff(count=packet_count, timeout=2)
        for pkt in packets:
            if pkt.haslayer(TCP):
                counts["TCP"] += 1
            elif pkt.haslayer(UDP):
                counts["UDP"] += 1
            elif pkt.haslayer(ICMP):
                counts["ICMP"] += 1
            else:
                counts["Other"] += 1
    except PermissionError:
        # Graceful fallback if not run as Administrator
        return None 
        
    return counts