import os
from azure.storage.blob import BlobServiceClient, ContentSettings
from dotenv import load_dotenv

# Load connection string from .env
load_dotenv()
connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")

files_to_upload = [
    {"local": "deploy/index.html", "remote": "index.html", "type": "text/html"},
    {"local": "deploy/presentation.html", "remote": "presentation.html", "type": "text/html"}
]

container_name = "$web"

try:
    if not connection_string:
        raise ValueError("AZURE_STORAGE_CONNECTION_STRING not found in environment")
        
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    container_client = blob_service_client.get_container_client(container_name)
    
    # Try to create container if it doesn't exist (only works if static website is enabled)
    try:
        container_client.create_container()
        print(f"Container '{container_name}' created.")
    except Exception:
        pass

    for item in files_to_upload:
        if os.path.exists(item["local"]):
            blob_client = blob_service_client.get_blob_client(container=container_name, blob=item["remote"])
            cnt_settings = ContentSettings(content_type=item["type"])
            with open(item["local"], "rb") as data:
                blob_client.upload_blob(data, overwrite=True, content_settings=cnt_settings)
            print(f"Successfully uploaded {item['local']} to Azure Storage as '{item['remote']}'.")
        else:
            print(f"Warning: {item['local']} not found.")

    print(f"\n🚀 DEPLOYMENT SUCCESSFUL!")
    print(f"PRIMARY ENDPOINT: https://stthefteastasia464.z13.web.core.windows.net/")

except Exception as e:
    print(f"FATAL ERROR during deployment: {e}")
