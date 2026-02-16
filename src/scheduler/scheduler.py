"""
Scheduler Service
=================

Task scheduling using APScheduler.

Manages:
- One-time reminders
- Recurring jobs
- Heartbeat checks
"""

from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger

from src.utils.config import SchedulerConfig
from src.utils.logger import get_logger


class SchedulerService:
    """
    Task scheduler service.
    
    Manages scheduled jobs and reminders.
    
    Usage:
        scheduler = SchedulerService(config)
        await scheduler.initialize()
        
        # Schedule a reminder
        job_id = await scheduler.schedule_reminder(
            message="Send email",
            when=datetime.now() + timedelta(minutes=5),
        )
    """
    
    def __init__(self, config: SchedulerConfig):
        """
        Initialize scheduler service.
        
        Args:
            config: Scheduler configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="scheduler")
        
        self._scheduler: Optional[AsyncIOScheduler] = None
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize the scheduler."""
        if self._initialized:
            return
        
        self.logger.debug("Initializing scheduler...")
        
        self._scheduler = AsyncIOScheduler(
            timezone=self.config.timezone,
        )
        self._scheduler.start()
        
        self._initialized = True
        self.logger.info("Scheduler initialized")
    
    async def shutdown(self) -> None:
        """Shutdown the scheduler."""
        if self._scheduler:
            self._scheduler.shutdown()
        self._initialized = False
    
    async def schedule_reminder(
        self,
        message: str,
        when: datetime,
        callback: Optional[Callable] = None,
    ) -> str:
        """
        Schedule a one-time reminder.
        
        Args:
            message: Reminder message
            when: When to trigger
            callback: Function to call
            
        Returns:
            Job ID
        """
        job_id = f"reminder_{datetime.now().timestamp()}"
        
        async def reminder_job():
            self.logger.info(f"Reminder: {message}")
            if callback:
                await callback(message)
        
        self._scheduler.add_job(
            reminder_job,
            trigger=DateTrigger(run_date=when),
            id=job_id,
            replace_existing=True,
        )
        
        self.logger.info(f"Scheduled reminder for {when}", job_id=job_id)
        return job_id
    
    async def schedule_recurring(
        self,
        name: str,
        schedule: str,
        callback: Callable,
        args: Optional[tuple] = None,
    ) -> str:
        """
        Schedule a recurring job.
        
        Args:
            name: Job name
            schedule: Cron expression (e.g., "0 10 * * *" for 10am daily)
            callback: Function to call
            args: Arguments for callback
            
        Returns:
            Job ID
        """
        job_id = f"recurring_{name}_{datetime.now().timestamp()}"
        
        self._scheduler.add_job(
            callback,
            trigger=CronTrigger.from_crontab(schedule),
            id=job_id,
            args=args,
            replace_existing=True,
        )
        
        self.logger.info(f"Scheduled recurring job: {name}", schedule=schedule)
        return job_id
    
    def cancel_job(self, job_id: str) -> bool:
        """
        Cancel a scheduled job.
        
        Args:
            job_id: Job ID to cancel
            
        Returns:
            True if cancelled, False if not found
        """
        job = self._scheduler.get_job(job_id)
        if job:
            job.remove()
            return True
        return False
    
    def get_jobs(self) -> list:
        """Get list of scheduled jobs."""
        return self._scheduler.get_jobs()
    
    def get_job(self, job_id: str) -> Optional[Any]:
        """Get a specific job."""
        return self._scheduler.get_job(job_id)
