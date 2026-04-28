import logging
import time

# Configure logging
logger = logging.getLogger("SystemMetrics")

class SystemMetrics:
    def __init__(self, supabase_client):
        self.supabase = supabase_client

    def log_metric(self, name, value, unit=None, details=None):
        """Logs a single system metric to the health table."""
        try:
            db_row = {
                "metric_name": name,
                "metric_value": value,
                "metric_unit": unit,
                "details": details
            }
            self.supabase.table('system_health').insert(db_row).execute()
        except Exception as e:
            logger.error(f"Error logging metric {name}: {e}")

    def get_recent_success_rate(self, window_minutes=60):
        """Calculates the AI success rate over the last X minutes."""
        # TODO: Implement query to calculate rate from DB
        return 0.95

    def report_crawl_session(self, duration, articles_found, errors):
        """Reports summary of a crawl session."""
        self.log_metric("crawl_duration", duration, "seconds")
        self.log_metric("articles_discovered", articles_found, "count")
        self.log_metric("crawl_errors", errors, "count")
        
        if articles_found > 0:
            speed = duration / articles_found
            self.log_metric("avg_crawl_speed", speed, "seconds/article")

if __name__ == "__main__":
    # Test logic
    pass
