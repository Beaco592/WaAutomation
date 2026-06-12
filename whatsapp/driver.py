import time
from enum import Enum
from pathlib import Path
from typing import Callable, Optional

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


class ConnectionStatus(str, Enum):
    DISCONNECTED = "Desconectado"
    WAITING_QR = "Aguardando QR Code"
    CONNECTED = "Conectado"


class WhatsAppDriver:
    WHATSAPP_URL = "https://web.whatsapp.com/"

    def __init__(
        self,
        profile_dir: Path,
        on_status_change: Optional[Callable[[ConnectionStatus], None]] = None,
        on_log: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.profile_dir = profile_dir
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self._on_status_change = on_status_change
        self._on_log = on_log
        self.driver: Optional[webdriver.Chrome] = None
        self._status = ConnectionStatus.DISCONNECTED

    @property
    def status(self) -> ConnectionStatus:
        return self._status

    def _set_status(self, status: ConnectionStatus) -> None:
        self._status = status
        if self._on_status_change:
            self._on_status_change(status)

    def _log(self, message: str) -> None:
        if self._on_log:
            self._on_log(message)

    def connect(self, timeout: int = 120) -> bool:
        if self.driver is not None:
            return self._status == ConnectionStatus.CONNECTED

        self._set_status(ConnectionStatus.WAITING_QR)
        self._log("Iniciando navegador Chrome...")

        options = Options()
        options.add_argument(f"--user-data-dir={self.profile_dir}")
        options.add_argument("--profile-directory=Default")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--lang=pt-BR")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            self.driver.set_window_size(1280, 900)
            self.driver.get(self.WHATSAPP_URL)
            self._log("Aguardando leitura do QR Code ou sessão existente...")

            if self._wait_until_connected(timeout):
                self._set_status(ConnectionStatus.CONNECTED)
                self._log("WhatsApp Web conectado com sucesso.")
                return True

            self._set_status(ConnectionStatus.DISCONNECTED)
            self._log("Tempo esgotado aguardando conexão.")
            return False
        except WebDriverException as exc:
            self._set_status(ConnectionStatus.DISCONNECTED)
            self._log(f"Erro ao conectar: {exc}")
            self.disconnect()
            return False

    def _wait_until_connected(self, timeout: int) -> bool:
        if not self.driver:
            return False

        end = time.time() + timeout
        while time.time() < end:
            if self.is_logged_in():
                return True
            if self._has_qr_screen():
                self._set_status(ConnectionStatus.WAITING_QR)
            time.sleep(1.5)
        return self.is_logged_in()

    def _has_qr_screen(self) -> bool:
        if not self.driver:
            return False
        try:
            self.driver.find_element(By.CSS_SELECTOR, "canvas[aria-label]")
            return True
        except Exception:
            return False

    def is_logged_in(self) -> bool:
        if not self.driver:
            return False
        try:
            WebDriverWait(self.driver, 3).until(
                EC.presence_of_element_located(
                    (
                        By.CSS_SELECTOR,
                        "#pane-side, "
                        "div[data-testid='chat-list'], "
                        "div[aria-label='Lista de conversás'], "
                        "div[aria-label='Chat list']",
                    )
                )
            )
            return True
        except TimeoutException:
            return False

    def disconnect(self) -> None:
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
        self._set_status(ConnectionStatus.DISCONNECTED)
        self._log("Sessão encerrada.")

    def open_chat(self, phone: str) -> bool:
        if not self.driver or not self.is_logged_in():
            return False

        digits = "".join(c for c in phone if c.isdigit())
        url = f"https://web.whatsapp.com/send?phone={digits}"
        self.driver.get(url)

        try:
            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located(
                    (
                        By.CSS_SELECTOR,
                        "div[contenteditable='true'][data-tab='10'], "
                        "footer div[contenteditable='true'][role='textbox'], "
                        "div[role='textbox'][contenteditable='true'], "
                        "div[aria-label='Digite uma mensagem'][contenteditable='true'], "
                        "div[aria-label='Type a message'][contenteditable='true']",
                    )
                )
            )
            time.sleep(1.5)
            return True
        except TimeoutException:
            invalid = self._invalid_number_dialog_visible()
            if invalid:
                self._log(f"Número inválido ou sem WhatsApp: {phone}")
            return False

    def _invalid_number_dialog_visible(self) -> bool:
        if not self.driver:
            return False
        try:
            body = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            keywords = ("inválido", "invalid", "não está no whatsapp", "phone number shared")
            return any(k in body for k in keywords)
        except Exception:
            return False
