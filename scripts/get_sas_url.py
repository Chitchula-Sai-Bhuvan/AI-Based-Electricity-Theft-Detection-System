import os
from datetime import datetime, timedelta
from azure.storage.blob import generate_blob_sas, BlobSasPermissions
from dotenv import load_dotenv

# Load credentials
load_dotenv()
connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")

# Helper to parse connection string
def get_conn_parts(conn_str):
    parts = {}
    for part in conn_str.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            parts[k] = v
    return parts

if not connection_string:
    print("ERROR: AZURE_STORAGE_CONNECTION_STRING not found.")
    exit(1)

parts = get_conn_parts(connection_string)
account_name = parts.get("AccountName")
account_key = parts.get("AccountKey")
container_name = "$web"
blob_name = "index.html"

try:
    expiry = datetime.utcnow() + timedelta(days=7)
    sas_token = generate_blob_sas(
        account_name=account_name,
        container_name=container_name,
        blob_name=blob_name,
        account_key=account_key,
        permission=BlobSasPermissions(read=True),
        expiry=expiry
    )
    
    sas_url = f"https://{account_name}.blob.core.windows.net/{container_name}/{blob_name}?{sas_token}"
    
    with open("DASHBOARD_CLOUD_LINK.txt", "w") as f:
        f.write(sas_url)
    
    print("SUCCESS: Full SAS URL written to DASHBOARD_CLOUD_LINK.txt")
except Exception as e:
    print(f"ERROR: {e}")
