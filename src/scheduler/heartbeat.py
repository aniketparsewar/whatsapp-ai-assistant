"""
Heartbeat Monitor
=================

Monitors periodic tasks and triggers checks.
"""

from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from src.scheduler.scheduler import SchedulerService
from src.utils.logger import get_logger


class HeartbeatMonitor:
    """
    Monitors and triggers periodic checks.
    
    Used for:
    - Checking reminders
    - Running indexing
    - Memory maintenance
    
    Usage:
        monitor = HeartbeatMonitor(scheduler)
        await monitor.start()
        
        monitor.register_check("reminders", check_reminders_func)
    """
    
    def __init__(self, scheduler: SchedulerService, interval_seconds: int = 60):
        """
        Initialize heartbeat monitor.
        
        Args:
            scheduler: Scheduler service
            interval_seconds: Check interval
        """
        self.scheduler = scheduler
        self.interval = interval_seconds
        self.logger = get_logger(__name__, component="heartbeat")
        
        self._checks: Dict[str, Callable] = {}
        self._job_id: Optional[str] = None
    
    def register_check(self, name: str, callback: Callable) -> None:
        """
        Register a check to run on heartbeat.
        
        Args:
            name: Check name
            callback: Async function to call
        """
        self._checks[name] = callback
        self.logger.debug(f"Registered check: {name}")
    
    async def start(self) -> None:
        """Start the heartbeat monitor."""
        # Schedule recurring heartbeat check
        self._job_id = await self.scheduler.schedule_recurring(
            name="heartbeat",
            schedule=f"*/{self.interval // 60} * * * *",  # Every N minutes
            callback=self._run_checks,
        )
        self.logger.info("Heartbeat monitor started")
    
    async def stop(self) -> None:
        """Stop the heartbeat monitor."""
        if self._job_id:
            self.scheduler.cancel_job(self._job_id)
        self.logger.info("Heartbeat monitor stopped")
    
    async def _run_checks(self) -> None:
        """Run all registered checks."""
        self.logger.debug("Running heartbeat checks")
        
        for name, callback in self._checks.items():
            try:
                await callback()
                self.logger.debug(f"Check passed: {name}")
            except Exception as e:
                self.logger.error(f"Check failed: {name}", error=str(e))
