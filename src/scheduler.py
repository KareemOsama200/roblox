import schedule
import time
import logging
from typing import Callable
from datetime import datetime

from src.config import UPDATE_INTERVAL_MINUTES

logger = logging.getLogger(__name__)


class Scheduler:
    
    def __init__(self, interval_minutes: int = None):
        self.interval_minutes = interval_minutes or UPDATE_INTERVAL_MINUTES
        self.job = None
        self.running = False
        self.run_count = 0
        self.last_run = None
    
    def schedule_job(self, job_func: Callable) -> None:
        def wrapped_job():
            self.run_count += 1
            self.last_run = datetime.now()
            logger.info(f"Starting scheduled run #{self.run_count}")
            try:
                job_func()
                logger.info(f"Completed scheduled run #{self.run_count}")
            except Exception as e:
                logger.error(f"Scheduled run #{self.run_count} failed: {e}")
        
        self.job = schedule.every(self.interval_minutes).minutes.do(wrapped_job)
        logger.info(f"Scheduled job to run every {self.interval_minutes} minutes")
    
    def run_now(self, job_func: Callable) -> None:
        self.run_count += 1
        self.last_run = datetime.now()
        logger.info(f"Running job immediately (run #{self.run_count})")
        try:
            job_func()
            logger.info(f"Completed immediate run #{self.run_count}")
        except Exception as e:
            logger.error(f"Immediate run #{self.run_count} failed: {e}")
            raise
    
    def start(self, job_func: Callable, run_immediately: bool = True) -> None:
        if run_immediately:
            self.run_now(job_func)
        
        self.schedule_job(job_func)
        self.running = True
        
        logger.info("Scheduler started. Press Ctrl+C to stop.")
        
        try:
            while self.running:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
            self.stop()
    
    def stop(self) -> None:
        self.running = False
        schedule.clear()
        logger.info("Scheduler stopped")
    
    def get_status(self) -> dict:
        return {
            "running": self.running,
            "interval_minutes": self.interval_minutes,
            "run_count": self.run_count,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "next_run": schedule.next_run().isoformat() if schedule.next_run() else None
        }
