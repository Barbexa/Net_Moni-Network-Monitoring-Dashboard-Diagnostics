import socket

def audit_open_ports(host="127.0.0.1", target_ports=[22, 80, 443, 3389, 8080]):
    """
    Audits common target ports using non-blocking TCP socket connections.
    Returns a list of active open ports.
    """
    open_ports = []
    for port in target_ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.5)  # Fast connection timeout
        result = sock.connect_ex((host, port))
        if result == 0:
            open_ports.append(port)
        sock.close()
    return open_ports