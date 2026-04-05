import os
from azure.storage.blob import BlobServiceClient, ContentSettings
from dotenv import load_dotenv

# Load credentials
load_dotenv()
connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
file_path = "src/simulator/index.html"
container_name = "$web"

try:
    if not connection_string:
        raise ValueError("AZURE_STORAGE_CONNECTION_STRING not found in environment.")
    
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    container_client = blob_service_client.get_container_client(container_name)
    
    # Try to create container if it doesn't exist
    try:
        container_client.create_container()
        print(f"Container '{container_name}' created.")
    except Exception as e:
        print(f"Container '{container_name}' already exists or static website hosting is not enabled yet.")

    # Upload the file with correct content type
    with open(file_path, "rb") as data:
        blob_client = blob_service_client.get_blob_client(container=container_name, blob="index.html")
        cnt_settings = ContentSettings(content_type='text/html')
        blob_client.upload_blob(data, overwrite=True, content_settings=cnt_settings)
        print(f"Successfully uploaded {file_path} to Azure Storage as 'index.html'.")
        print(f"PRIMARY ENDPOINT: https://stthefteastasia464.z13.web.core.windows.net/")

except Exception as e:
    import traceback
    print(f"FATAL ERROR during deployment: {e}")
    traceback.print_exc()
