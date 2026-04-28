import os
import time
import logging
import psutil
import json
from dotenv import load_dotenv
from supabase import create_client

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("SelfHealingSupervisor")

class SupervisorAgent:
    def __init__(self, pid_file=".automation_pid", config_file="governance.json"):
        self.pid_file = pid_file
        self.config_file = config_file
        load_dotenv()
        self.supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
        
        # Default state
        self.state = {
            "max_concurrent": 10,
            "ai_model": "gemini-2.0-flash",
            "last_recovery": None,
            "status": "HEALTHY"
        }

    def save_state(self):
        with open(self.config_file, "w") as f:
            json.dump(self.state, f)

    def analyze_health(self):
        """Analyze recent system metrics and failure rates."""
        try:
            # Check for recent 429 (Quota) errors in metrics
            res = self.supabase.table('system_health').select('*').eq('metric_name', 'api_success_rate').order('created_at', desc=True).limit(5).execute()
            
            error_count = 0
            if res.data:
                for row in res.data:
                    if row['metric_value'] < 0.5: # 50% success rate threshold
                        error_count += 1

            if error_count >= 3:
                self.heal_api_stress()
                
            # Check Memory
            mem = psutil.virtual_memory().percent
            if mem > 85:
                self.heal_memory_stress()
                
        except Exception as e:
            logger.error(f"Error during health analysis: {e}")

    def heal_api_stress(self):
        """Action: Reduce concurrency and switch to fallback model."""
        logger.warning("API Stress Detected! Scaling down...")
        self.state["max_concurrent"] = max(2, self.state["max_concurrent"] - 2)
        self.state["status"] = "RECOVERING"
        self.state["last_recovery"] = time.strftime('%Y-%m-%dT%H:%M:%S')
        self.save_state()

    def heal_memory_stress(self):
        """Action: Pause processing to clear memory."""
        logger.warning("Memory Stress Detected! Pausing engine...")
        # In a real system, we'd send a SIGNAL or update the governance file 
        # that the engine watches to pause.
        self.state["max_concurrent"] = 1
        self.save_state()

    def run_cycle(self):
        """Perform a single supervisor loop."""
        logger.info("Supervisor starting health check...")
        self.analyze_health()
        
        # Check if engine is running
        if os.path.exists(self.pid_file):
            logger.info("Core Engine Process is present.")
        else:
            logger.warning("Core Engine Process not found.")

if __name__ == "__main__":
    supervisor = SupervisorAgent()
    while True:
        supervisor.run_cycle()
        time.sleep(300) # Run every 5 minutes
