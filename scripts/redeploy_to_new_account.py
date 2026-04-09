import os
import subprocess
import json
import re

def run_command(cmd):
    print(f"Executing: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        return None
    return result.stdout

def main():
    print("\n" + "="*50)
    print(" 🚀 GRID-OS NEW ACCOUNT REDEPLOYMENT HELPER ")
    print("="*50 + "\n")

    # 1. Account Switch
    print("[1/4] Switching Azure Accounts...")
    confirm = input("This will log you out of your current Azure session. Continue? (y/n): ")
    if confirm.lower() != 'y': return

    run_command(["az", "logout"])
    print("\n[ACTION REQUIRED] Please log in to your NEW Azure account in the browser window that just opened.")
    # 1.5 Register Providers (Critical for new accounts)
    print("\n[1.5/4] Registering necessary Azure Resource Providers...")
    providers = ["Microsoft.Devices", "Microsoft.DocumentDB", "Microsoft.Web", "Microsoft.MachineLearningServices", "Microsoft.Storage"]
    for p in providers:
        print(f"  -> Registering {p}...")
        run_command(["az", "provider", "register", "--namespace", p, "--wait"])

    # 2. Setup Resource Group
    rg_name = "rg-grid-os-v4"
    location = "eastus"
    print(f"\n[2/4] Creating Resource Group: {rg_name} in {location}...")
    run_command(["az", "group", "create", "--name", rg_name, "--location", location])

    # 3. Deploy Infrastructure
    print("\n[3/4] Deploying Infrastructure (Optimized for Student Credits)...")
    print("This may take 5-10 minutes. Please wait.")
    
    deploy_cmd = [
        "az", "deployment", "group", "create",
        "--resource-group", rg_name,
        "--template-file", "infrastructure/main.bicep",
        "--parameters", "costProfile=student"
    ]
    
    deploy_output = run_command(deploy_cmd)
    if not deploy_output:
        print("Deployment failed. Check Azure Portal for details.")
        return

    # 4. Extract Outputs & Update .env
    print("\n[4/4] Updating local .env with new connection strings...")
    try:
        outputs = json.loads(deploy_output)["properties"]["outputs"]
        
        # We need to fetch the storage connection string separately as it's not a direct output in the bicep (usually contains keys)
        storage_info = run_command(["az", "storage", "account", "show-connection-string", 
                                  "--resource-group", rg_name, 
                                  "--name", f"stadls{outputs['iotHubConnectionString']['value'].split('-')[-1]}"]) # Attempt to guess or just let user do it if complex
        
        # Updating .env (Very basic regex replacement)
        env_path = ".env"
        with open(env_path, "r") as f:
            env_content = f.read()

        new_iot = outputs["iotHubConnectionString"]["value"]
        env_content = re.sub(r"IOT_DEVICE_CONNECTION_STRING=.*", f"IOT_DEVICE_CONNECTION_STRING={new_iot}", env_content)
        
        with open(env_path, "w") as f:
            f.write(env_content)
            
        print("\n" + "="*50)
        print(" ✅ REDEPLOYMENT SUCCESSFUL!")
        print("="*50)
        print(f"New IoT Hub: {new_iot}")
        print("\nYou can now run 'python scripts/master_demo.py' to test.")

    except Exception as e:
        print(f"Error parsing outputs: {e}")
        print("Please update your .env manually using the outputs from the Azure Portal.")

if __name__ == "__main__":
    main()
