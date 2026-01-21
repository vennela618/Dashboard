import socket
import sys
import time

host = '10.138.0.5'
port = 1433
timeout = 10

print(f"--- Network Connectivity Test ---")
print(f"Target: {host}:{port}")
print(f"Timeout: {timeout} seconds")
print("Attempting raw TCP connection (bypassing ODBC driver)...")

start_time = time.time()
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    result = sock.connect_ex((host, port))
    end_time = time.time()
    duration = end_time - start_time
    
    if result == 0:
        print(f"[SUCCESS]: Connection established in {duration:.2f}s!")
        print("This means the network is FINE. The issue is likely in the Connection String/Driver.")
    else:
        # result is an error code (errno)
        import errno
        error_name = errno.errorcode.get(result, str(result))
        print(f"[FAILED]: Error Code {result} ({error_name})")
        print(f"Time taken: {duration:.2f}s")
        print("This means the Server is UNREACHABLE. Possible causes:")
        print("1. VPN is not routing traffic to 10.138.x.x")
        print("2. Firewall is blocking port 1433")
        print("3. Server IP is incorrect")
    sock.close()
except Exception as e:
    print(f"[EXCEPTION]: {e}")

input("\nPress Enter to exit...")
