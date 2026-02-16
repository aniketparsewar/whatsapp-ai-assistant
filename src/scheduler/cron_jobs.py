"""
Cron Job Manager
================

Manages cron job definitions and execution.
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from src.scheduler.scheduler import SchedulerService
from src.utils.logger import get_logger


@dataclass
class CronJob:
    """Definition of a cron job."""
    name: str
    schedule: str  # Cron expression
    callback: Callable
    args: tuple = ()
    enabled: bool = True


class CronJobManager:
    """
    Manages predefined cron jobs.
    
    Usage:
        manager = CronJobManager(scheduler)
        
        manager.add_job(CronJob(
            name="daily_standup",
            schedule="0 10 * * *",
            callback=send_standup_message,
        ))
        
        await manager.start_all()
    """
    
    def __init__(self, scheduler: SchedulerService):
        """
        Initialize cron job manager.
        
        Args:
            scheduler: Scheduler service
        """
        self.scheduler = scheduler
        self.logger = get_logger(__name__, component="cron_jobs")
        
        self._jobs: Dict[str, CronJob] = {}
        self._job_ids: Dict[str, str] = {}
    
    def add_job(self, job: CronJob) -> None:
        """
        Add a cron job definition.
        
        Args:
            job: Cron job definition
        """
        self._jobs[job.name] = job
        self.logger.debug(f"Added job: {job.name}")
    
    def remove_job(self, name: str) -> bool:
        """
        Remove a job definition.
        
        Args:
            name: Job name
            
        Returns:
            True if removed, False if not found
        """
        if name in self._jobs:
            # Cancel if running
            if name in self._job_ids:
                self.scheduler.cancel_job(self._job_ids[name])
                del self._job_ids[name]
            
            del self._jobs[name]
            return True
        return False
    
    async def start_job(self, name: str) -> Optional[str]:
        """
        Start a specific job.
        
        Args:
            name: Job name
            
        Returns:
            Job ID if started, None if not found or disabled
        """
        job = self._jobs.get(name)
        if not job or not job.enabled:
            return None
        
        job_id = await self.scheduler.schedule_recurring(
            name=job.name,
            schedule=job.schedule,
            callback=job.callback,
            args=job.args,
        )
        
        self._job_ids[name] = job_id
        self.logger.info(f"Started job: {name}")
        return job_id
    
    async def start_all(self) -> List[str]:
        """
        Start all enabled jobs.
        
        Returns:
            List of started job IDs
        """
        job_ids = []
        for name, job in self._jobs.items():
            if job.enabled:
                job_id = await self.start_job(name)
                if job_id:
                    job_ids.append(job_id)
        
        return job_ids
    
    def stop_job(self, name: str) -> bool:
        """
        Stop a running job.
        
        Args:
            name: Job name
            
        Returns:
            True if stopped, False if not running
        """
        if name in self._job_ids:
            self.scheduler.cancel_job(self._job_ids[name])
            del self._job_ids[name]
            self.logger.info(f"Stopped job: {name}")
            return True
        return False
    
    def stop_all(self) -> None:
        """Stop all running jobs."""
        for name in list(self._job_ids.keys()):
            self.stop_job(name)
    
    def list_jobs(self) -> List[Dict[str, Any]]:
        """List all job definitions and their status."""
        return [
            {
                "name": name,
                "schedule": job.schedule,
                "enabled": job.enabled,
                "running": name in self._job_ids,
            }
            for name, job in self._jobs.items()
        ]
