import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from database.models import MessageTemplate, Recipient
from whatsapp.driver import WhatsAppDriver


@dataclass
class SendProgress:
    total_contacts: int = 0
    completed_contacts: int = 0
    pending_contacts: int = 0
    messages_sent: int = 0
    errors_count: int = 0
    current_contact: str = ""
    is_running: bool = False
    log_lines: list[str] = field(default_factory=list)

    def snapshot(self) -> "SendProgress":
        return SendProgress(
            total_contacts=self.total_contacts,
            completed_contacts=self.completed_contacts,
            pending_contacts=self.pending_contacts,
            messages_sent=self.messages_sent,
            errors_count=self.errors_count,
            current_contact=self.current_contact,
            is_running=self.is_running,
            log_lines=list(self.log_lines),
        )


class WhatsAppSender:
    def __init__(
        self,
        driver: WhatsAppDriver,
        on_progress: Optional[Callable[[SendProgress], None]] = None,
        on_log: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.driver = driver
        self._on_progress = on_progress
        self._on_log = on_log
        self._stop_requested = False
        self.progress = SendProgress()

    def request_stop(self) -> None:
        self._stop_requested = True

    def _log(self, message: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        line = f"[{timestamp}] {message}"
        self.progress.log_lines.append(line)
        if len(self.progress.log_lines) > 500:
            self.progress.log_lines = self.progress.log_lines[-500:]
        if self._on_log:
            self._on_log(line)
        self._emit_progress()

    def _emit_progress(self) -> None:
        if self._on_progress:
            self._on_progress(self.progress.snapshot())

    def run(
        self,
        recipients: list[Recipient],
        messages: list[MessageTemplate],
        interval_min: int,
        interval_max: int,
        random_interval: bool,
    ) -> SendProgress:
        self._stop_requested = False
        enabled_messages = [m for m in messages if m.enabled and (m.text.strip() or m.image_path)]

        self.progress = SendProgress(
            total_contacts=len(recipients),
            completed_contacts=0,
            pending_contacts=len(recipients),
            is_running=True,
        )
        self._emit_progress()

        if not self.driver.driver or not self.driver.is_logged_in():
            self._log("WhatsApp não está conectado.")
            self.progress.errors_count += 1
            self.progress.is_running = False
            self._emit_progress()
            return self.progress

        if not enabled_messages:
            self._log("Nenhuma mensagem habilitada para envio.")
            self.progress.errors_count += 1
            self.progress.is_running = False
            self._emit_progress()
            return self.progress

        for recipient in recipients:
            if self._stop_requested:
                self._log("Envio interrompido pelo usuário.")
                break

            label = recipient.name or recipient.phone
            self.progress.current_contact = label
            self._log(f"Iniciando envio para {label} ({recipient.phone})...")

            if not self.driver.open_chat(recipient.phone):
                self.progress.errors_count += 1
                self._log(f"Falha ao abrir conversa com {label}.")
                self._finish_contact()
                self._wait_between_contacts(interval_min, interval_max, random_interval)
                continue

            for msg in enabled_messages:
                if self._stop_requested:
                    break
                try:
                    if msg.image_path and Path(msg.image_path).exists():
                        self._send_image_with_caption(msg.image_path, msg.text)
                    elif msg.text.strip():
                        self._send_text(msg.text)
                    else:
                        continue
                    self.progress.messages_sent += 1
                    self._log(f"Mensagem enviada para {label}.")
                    wait_time = max(0, msg.wait_after_seconds)
                    if wait_time > 0:
                        self._log(f"Aguardando {wait_time}s após mensagem...")
                        self._sleep_interruptible(wait_time)
                except (TimeoutException, WebDriverException) as exc:
                    self.progress.errors_count += 1
                    self._log(f"Erro ao enviar para {label}: {exc}")

            self._finish_contact()
            self._wait_between_contacts(interval_min, interval_max, random_interval)

        self.progress.is_running = False
        self.progress.current_contact = ""
        self._log("Processo de envio finalizado.")
        self._emit_progress()
        return self.progress

    def _finish_contact(self) -> None:
        self.progress.completed_contacts += 1
        self.progress.pending_contacts = max(
            0, self.progress.total_contacts - self.progress.completed_contacts
        )
        self._emit_progress()

    def _wait_between_contacts(
        self, interval_min: int, interval_max: int, random_interval: bool
    ) -> None:
        if self._stop_requested:
            return
        if self.progress.pending_contacts <= 0:
            return

        if random_interval and interval_max > interval_min:
            wait_seconds = random.randint(interval_min, interval_max)
        else:
            wait_seconds = interval_min

        if wait_seconds > 0:
            self._log(f"Intervalo entre contatos: {wait_seconds}s")
            self._sleep_interruptible(wait_seconds)

    def _sleep_interruptible(self, seconds: int) -> None:
        for _ in range(seconds):
            if self._stop_requested:
                return
            time.sleep(1)

    def _send_text(self, text: str) -> None:
        web_driver = self.driver.driver
        if not web_driver:
            raise WebDriverException("Driver não disponível")

        input_box = self._find_message_input(web_driver)
        input_box.click()
        time.sleep(0.5)

        lines = text.split("\n")
        for i, line in enumerate(lines):
            if line:
                input_box.send_keys(line)
            if i < len(lines) - 1:
                input_box.send_keys(Keys.SHIFT, Keys.ENTER)

        time.sleep(0.3)
        send_btn = self._find_send_button()
        if send_btn:
            send_btn.click()
        else:
            input_box.send_keys(Keys.ENTER)
        time.sleep(1.0)

    def _send_image_with_caption(self, image_path: str, caption: str) -> None:
        web_driver = self.driver.driver
        if not web_driver:
            raise WebDriverException("Driver não disponível")

        # Tenta clicar no botão de anexar (ícone de clipe/plus)
        attach_btn = WebDriverWait(web_driver, 15).until(
            EC.element_to_be_clickable(
                (
                    By.CSS_SELECTOR,
                    "span[data-icon='plus'], "
                    "span[data-icon='attach-menu-plus'], "
                    "span[data-icon='clip'], "
                    "button[aria-label='Anexar']",
                )
            )
        )
        attach_btn.click()
        time.sleep(0.8)

        # Busca o input de arquivo (pode estar oculto)
        file_input = WebDriverWait(web_driver, 10).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "input[type='file'][accept*='image'], input[type='file']")
            )
        )
        file_input.send_keys(str(Path(image_path).resolve()))
        time.sleep(2.0)

        if caption.strip():
            caption_box = WebDriverWait(web_driver, 12).until(
                EC.presence_of_element_located(
                    (
                        By.CSS_SELECTOR,
                        "div[contenteditable='true'][data-tab='10'], "
                        "div.copyable-text[contenteditable='true'], "
                        "div[aria-label='Adicionar uma legenda'], "
                        "div[aria-label='Add a caption']",
                    )
                )
            )
            caption_box.click()
            time.sleep(0.3)
            caption_box.send_keys(caption)
            time.sleep(0.3)

        send_btn = WebDriverWait(web_driver, 15).until(
            EC.element_to_be_clickable(
                (
                    By.CSS_SELECTOR,
                    "span[data-icon='send'], "
                    "div[aria-label='Enviar'], "
                    "button[aria-label='Enviar']",
                )
            )
        )
        send_btn.click()
        time.sleep(1.5)

    def _find_message_input(self, web_driver):
        """Localiza a caixa de texto de mensagem com múltiplos seletores de fallback."""
        selectors = [
            "footer div[contenteditable='true'][role='textbox']",
            "div[contenteditable='true'][data-tab='10']",
            "div[role='textbox'][contenteditable='true']",
            "div[aria-label='Digite uma mensagem'][contenteditable='true']",
            "div[aria-label='Type a message'][contenteditable='true']",
            "div[aria-placeholder][contenteditable='true']",
        ]
        # Tenta via CSS
        for selector in selectors:
            try:
                el = WebDriverWait(web_driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                return el
            except Exception:
                continue
        # Fallback via XPath
        return WebDriverWait(web_driver, 15).until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[@contenteditable='true' and @role='textbox']")
            )
        )

    def _find_send_button(self):
        web_driver = self.driver.driver
        if not web_driver:
            return None
        selectors = [
            "span[data-icon='send']",
            "button[aria-label='Enviar']",
            "div[aria-label='Enviar']",
            "button[aria-label='Send']",
            "span[data-icon='send-light']",
        ]
        for selector in selectors:
            try:
                return web_driver.find_element(By.CSS_SELECTOR, selector)
            except Exception:
                continue
        return None
