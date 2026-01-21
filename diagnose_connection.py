import pyodbc
import sys

# Configuration to test
server = '10.138.0.5'
# Try both database names just in case
databases = ['G_PROD_DIGITAL_ASSET_APPROVAL_PLATFORM', 'DUMMY_DIGITAL_ASSET_APPROVAL_PLATFORM']
username = 'gu_vennela_ty78'
password = 'InTel@1234'
driver = '{ODBC Driver 17 for SQL Server}'

def test_connection(connection_string, desc):
    print(f"Testing: {desc}")
    print(f"String: {connection_string}")
    try:
        conn = pyodbc.connect(connection_string, timeout=10)
        print("[SUCCESS] Connected.")
        conn.close()
        return True
    except Exception as e:
        print(f"[FAILED] Error: {e}\n")
        return False

print("--- SQL Connection Diagnostic ---\n")

# Scenario 1: Basic (Current)
for db in databases:
    conn_str_1 = f'DRIVER={driver};SERVER={server};DATABASE={db};UID={username};PWD={password};TrustServerCertificate=yes;'
    if test_connection(conn_str_1, f"Basic String with DB={db}"):
        sys.exit(0)

# Scenario 2: Escaped Password ({} braces)
for db in databases:
    # {password} -> {InTel@1234}
    conn_str_2 = f'DRIVER={driver};SERVER={server};DATABASE={db};UID={{{username}}};PWD={{{password}}};TrustServerCertificate=yes;'
    if test_connection(conn_str_2, f"Escaped Credentials with DB={db}"):
        sys.exit(0)

# Scenario 3: Exact App String (Curly Braces + Encrypt=no)
for db in databases:
    conn_str_3 = f'DRIVER={driver};SERVER={server};DATABASE={db};UID={{{username}}};PWD={{{password}}};TrustServerCertificate=yes;Encrypt=no;Connect Timeout=30;'
    if test_connection(conn_str_3, f"App Config with DB={db}"):
        sys.exit(0)

print("All attempts failed.")
