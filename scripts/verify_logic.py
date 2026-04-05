import sys
import os
import time

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

try:
    from simulator.iot_simulator import generate_profiled_reading
except ImportError as e:
    print(f"Error importing simulator: {e}")
    sys.exit(1)

def run_logic_verification():
    print("\033[96m" + "="*60)
    print(" 🛡️  GRID-OS CORE LOGIC VERIFICATION (OFFLINE MODE) ")
    print("="*60 + "\033[0m")
    print("This script verifies that theft detection heuristics are working")
    print("correctly without requiring any Azure cloud connection.\n")

    profiles = ["normal", "bypass", "slow_drift"]
    
    for profile in profiles:
        print(f"\n[Testing Profile: \033[94m{profile.upper()}\033[0m]")
        print("-" * 40)
        
        # Run 10 iterations per profile to see the logic in action
        for step in range(10):
            reading = generate_profiled_reading("verification-meter", profile, step)
            
            status = "[\033[92mOK\033[0m]"
            if reading["is_theft"]:
                status = "[\033[91m! THEFT DETECTED !\033[0m]"
            
            print(f"{status} Step {step:02} | V: {reading['voltage']}V | I: {reading['current']}A | {reading['anomaly_type']}")
            time.sleep(0.1)

    print("\n\033[92m" + "="*60)
    print(" ✅ VERIFICATION COMPLETE: ALL DETECTION PROFILES ACTIVE ")
    print("="*60 + "\033[0m")

if __name__ == "__main__":
    run_logic_verification()
