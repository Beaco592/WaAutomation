import threading
from pathlib import Path
from typing import Callable, Optional

from database.db import Database
from database.models import MessageTemplate, Recipient
from whatsapp.driver import ConnectionStatus, WhatsAppDriver
from whatsapp.sender import SendProgress, WhatsAppSender


class AppController:
    MAX_RECIPIENTS = 10
    MAX_MESSAGES = 4

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.db = Database(base_dir / "data" / "app.db")
        self.logs_dir = base_dir / "logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.profile_dir = base_dir / "data" / "chrome_profile"

        self._driver: Optional[WhatsAppDriver] = None
        self._sender: Optional[WhatsAppSender] = None
        self._connect_thread: Optional[threading.Thread] = None
        self._send_thread: Optional[threading.Thread] = None
        self._execution_id: Optional[int] = None

        self.on_status_change: Optional[Callable[[ConnectionStatus], None]] = None
        self.on_log: Optional[Callable[[str], None]] = None
        self.on_progress: Optional[Callable[[SendProgress], None]] = None

    def get_settings(self) -> dict[str, str]:
        return self.db.get_all_settings()

    def save_timing_settings(
        self, interval_min: int, interval_max: int, random_interval: bool
    ) -> None:
        self.db.set_setting("interval_min_seconds", str(interval_min))
        self.db.set_setting("interval_max_seconds", str(interval_max))
        self.db.set_setting("random_interval", "1" if random_interval else "0")

    def save_owner_phone(self, phone: str) -> None:
        self.db.set_setting("owner_phone", phone.strip())

    def list_recipients(self) -> list[Recipient]:
        return self.db.list_recipients()

    def add_recipient(self, name: str, phone: str) -> tuple[bool, str, Optional[Recipient]]:
        if self.db.count_recipients() >= self.MAX_RECIPIENTS:
            return False, f"Máximo de {self.MAX_RECIPIENTS} contatos atingido.", None
        digits = "".join(c for c in phone if c.isdigit())
        if len(digits) < 10:
            return False, "Informe um número válido com DDI.", None
        recipient = self.db.add_recipient(name, digits)
        return True, "Contato adicionado.", recipient

    def remove_recipient(self, recipient_id: int) -> None:
        self.db.remove_recipient(recipient_id)

    def list_messages(self) -> list[MessageTemplate]:
        return self.db.ensure_message_slots(self.MAX_MESSAGES)

    def save_message(self, msg: MessageTemplate) -> MessageTemplate:
        return self.db.upsert_message(
            msg.id,
            msg.text,
            msg.image_path,
            msg.wait_after_seconds,
            msg.enabled,
            msg.sort_order,
        )

    @property
    def connection_status(self) -> ConnectionStatus:
        if self._driver:
            return self._driver.status
        return ConnectionStatus.DISCONNECTED

    def is_connected(self) -> bool:
        return (
            self._driver is not None
            and self._driver.status == ConnectionStatus.CONNECTED
            and self._driver.is_logged_in()
        )

    def connect_whatsapp(self) -> None:
        if self._connect_thread and self._connect_thread.is_alive():
            return

        def _run() -> None:
            self._driver = WhatsAppDriver(
                self.profile_dir,
                on_status_change=self._handle_status,
                on_log=self._handle_log,
            )
            self._driver.connect()

        self._connect_thread = threading.Thread(target=_run, daemon=True)
        self._connect_thread.start()

    def disconnect_whatsapp(self) -> None:
        if self._driver:
            self._driver.disconnect()
        self._handle_status(ConnectionStatus.DISCONNECTED)

    def start_sending(self) -> tuple[bool, str]:
        recipients = self.list_recipients()
        if not recipients:
            return False, "Adicione pelo menos um destinatário."
        if not self.is_connected():
            return False, "Conecte o WhatsApp antes de iniciar."

        messages = [m for m in self.list_messages() if m.enabled and (m.text.strip() or m.image_path)]
        if not messages:
            return False, "Habilite pelo menos uma mensagem com texto ou imagem."

        if self._send_thread and self._send_thread.is_alive():
            return False, "Já existe um envio em andamento."

        settings = self.get_settings()
        interval_min = max(1, int(settings.get("interval_min_seconds", "20")))
        interval_max = max(interval_min, int(settings.get("interval_max_seconds", "60")))
        random_interval = settings.get("random_interval", "0") == "1"

        self._execution_id = self.db.save_execution_start(len(recipients))

        def _run() -> None:
            assert self._driver is not None
            self._sender = WhatsAppSender(
                self._driver,
                on_progress=self._handle_progress,
                on_log=self._handle_log,
            )
            progress = self._sender.run(
                recipients,
                self.list_messages(),
                interval_min,
                interval_max,
                random_interval,
            )
            if self._execution_id:
                self.db.update_execution(
                    self._execution_id,
                    progress.completed_contacts,
                    progress.messages_sent,
                    progress.errors_count,
                    "\n".join(progress.log_lines),
                    finished=True,
                )
                self._write_log_file(progress)

        self._send_thread = threading.Thread(target=_run, daemon=True)
        self._send_thread.start()
        return True, "Envio iniciado."

    def stop_sending(self) -> None:
        if self._sender:
            self._sender.request_stop()

    def _write_log_file(self, progress: SendProgress) -> None:
        from datetime import datetime

        filename = self.logs_dir / f"exec_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        filename.write_text("\n".join(progress.log_lines), encoding="utf-8")

    def _handle_status(self, status: ConnectionStatus) -> None:
        if self.on_status_change:
            self.on_status_change(status)

    def _handle_log(self, message: str) -> None:
        if self.on_log:
            self.on_log(message)

    def _handle_progress(self, progress: SendProgress) -> None:
        if self._execution_id and not progress.is_running:
            pass
        elif self._execution_id:
            self.db.update_execution(
                self._execution_id,
                progress.completed_contacts,
                progress.messages_sent,
                progress.errors_count,
                "\n".join(progress.log_lines),
                finished=False,
            )
        if self.on_progress:
            self.on_progress(progress)
