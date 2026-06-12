from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Recipient:
    id: Optional[int]
    name: str
    phone: str
    sort_order: int


@dataclass
class MessageTemplate:
    id: Optional[int]
    text: str
    image_path: Optional[str]
    wait_after_seconds: int
    enabled: bool
    sort_order: int


@dataclass
class ExecutionRecord:
    id: Optional[int]
    started_at: datetime
    finished_at: Optional[datetime]
    total_contacts: int
    completed_contacts: int
    messages_sent: int
    errors_count: int
    log_text: str
