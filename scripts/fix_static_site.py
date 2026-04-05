import os
from azure.storage.blob import BlobServiceClient, StaticWebsite, ContentSettings
from dotenv import load_dotenv

# Load credentials
load_dotenv()
connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")

if not connection_string:
    print("ERROR: AZURE_STORAGE_CONNECTION_STRING not found in .env")
    exit(1)

try:
    # Initialize service client
    service_client = BlobServiceClient.from_connection_string(connection_string)
    
    # 1. Enable Static Website
    print("[*] Enabling Static Website feature...")
    static_website = StaticWebsite(enabled=True, index_document="index.html", error_document404_path="index.html")
    service_client.set_service_properties(static_website=static_website)
    print("[OK] Static Website enabled (Index: index.html)")

    # 2. Upload latest files to $web
    print("[*] Uploading dashboard files to '$web' container...")
    container_client = service_client.get_container_client("$web")
    
    # Try to create container (it should be auto-created by enabling static website, but let's be safe)
    try:
        container_client.create_container()
        print("[OK] '$web' container created.")
    except Exception:
        pass

    files_to_upload = {
        "deploy/index.html": "index.html"
    }

    for local_path, remote_path in files_to_upload.items():
        if os.path.exists(local_path):
            blob_client = container_client.get_blob_client(remote_path)
            with open(local_path, "rb") as data:
                blob_client.upload_blob(data, overwrite=True, content_settings=ContentSettings(content_type="text/html"))
            print(f"[OK] Uploaded {local_path} -> {remote_path}")
        else:
            print(f"[WARN] Local file missing: {local_path}")

    # 3. Get the Primary Endpoint
    account_name = connection_string.split("AccountName=")[1].split(";")[0]
    print(f"\n🚀 DEPLOYMENT SUCCESSFUL!")
    print(f"URL: https://{account_name}.z13.web.core.windows.net/")
    print(f"FALLBACK: https://{account_name}.web.core.windows.net/")

except Exception as e:
    print(f"FATAL ERROR: {e}")
