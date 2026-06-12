import sys
from pathlib import Path

import customtkinter as ctk

from gui.controller import AppController
from gui.panels import (
    ConnectionPanel,
    ExecutionPanel,
    MessagesPanel,
    RecipientsPanel,
    TimingPanel,
)
from gui.theme import COLORS, FONT_TITLE
from whatsapp.driver import ConnectionStatus
from whatsapp.sender import SendProgress


class WhatsAppAutomationApp(ctk.CTk):
    def __init__(self, base_dir: Path | None = None) -> None:
        super().__init__()
        self.base_dir = base_dir or Path(__file__).resolve().parent.parent
        self.controller = AppController(self.base_dir)

        self.title("WhatsApp Automation")
        self.geometry("1180x820")
        self.minsize(960, 700)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")
        self.configure(fg_color=COLORS["bg"])

        self._setup_callbacks()
        self._build_ui()
        self._load_data()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_callbacks(self) -> None:
        self.controller.on_status_change = lambda s: self.after(0, lambda: self._on_status(s))
        self.controller.on_log = lambda msg: self.after(0, lambda: self.execution_panel.append_log(msg))
        self.controller.on_progress = lambda p: self.after(0, lambda: self._on_progress(p))

    def _build_ui(self) -> None:
        sidebar = ctk.CTkFrame(self, width=220, fg_color=COLORS["surface"], corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text="WPP Auto",
            font=FONT_TITLE,
            text_color=COLORS["primary"],
        ).pack(padx=24, pady=(28, 4), anchor="w")

        ctk.CTkLabel(
            sidebar,
            text="Automação responsável",
            font=("Segoe UI", 11),
            text_color=COLORS["text_muted"],
        ).pack(padx=24, pady=(0, 24), anchor="w")

        nav_items = [
            ("Conexão", "connection"),
            ("Destinatários", "recipients"),
            ("Mensagens", "messages"),
            ("Intervalos", "timing"),
            ("Execução", "execution"),
        ]
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        for label, key in nav_items:
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                anchor="w",
                height=40,
                fg_color="transparent",
                text_color=COLORS["text"],
                hover_color=COLORS["surface_hover"],
                command=lambda k=key: self._show_page(k),
            )
            btn.pack(fill="x", padx=16, pady=4)
            self._nav_buttons[key] = btn

        disclaimer = ctk.CTkLabel(
            sidebar,
            text="Use apenas com contatos que autorizaram o recebimento, em conformidade com os termos do WhatsApp.",
            font=("Segoe UI", 10),
            text_color=COLORS["text_muted"],
            wraplength=180,
            justify="left",
        )
        disclaimer.pack(side="bottom", padx=16, pady=20)

        self.content = ctk.CTkFrame(self, fg_color=COLORS["bg"])
        self.content.pack(side="left", fill="both", expand=True, padx=20, pady=20)

        scroll = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        self.connection_panel = ConnectionPanel(scroll)
        self.recipients_panel = RecipientsPanel(scroll)
        self.messages_panel = MessagesPanel(scroll, on_save=self._save_messages)
        self.timing_panel = TimingPanel(scroll, on_save=self._save_timing)
        self.execution_panel = ExecutionPanel(scroll)

        self._pages = {
            "connection": self.connection_panel,
            "recipients": self.recipients_panel,
            "messages": self.messages_panel,
            "timing": self.timing_panel,
            "execution": self.execution_panel,
        }

        self.connection_panel.connect_btn.configure(command=self._connect)
        self.connection_panel.disconnect_btn.configure(command=self._disconnect)
        self.recipients_panel.add_btn.configure(command=self._add_recipient)
        self.execution_panel.start_btn.configure(command=self._start_send)
        self.execution_panel.stop_btn.configure(command=self._stop_send)

        self._show_page("connection")

    def _show_page(self, key: str) -> None:
        for name, frame in self._pages.items():
            if name == key:
                frame.pack(fill="both", expand=True, pady=(0, 12))
                self._nav_buttons[name].configure(
                    fg_color=COLORS["primary"],
                    text_color=COLORS["text_on_primary"],
                )
            else:
                frame.pack_forget()
                self._nav_buttons[name].configure(
                    fg_color="transparent",
                    text_color=COLORS["text"],
                )

    def _load_data(self) -> None:
        settings = self.controller.get_settings()
        self.connection_panel.set_phone(settings.get("owner_phone", ""))
        self.timing_panel.load_settings(settings)
        self.messages_panel.load_messages(self.controller.list_messages())
        self._refresh_recipients()

    def _refresh_recipients(self) -> None:
        self.recipients_panel.render_list(
            self.controller.list_recipients(),
            on_remove=self._remove_recipient,
        )

    def _connect(self) -> None:
        phone = self.connection_panel.get_phone()
        if phone:
            self.controller.save_owner_phone(phone)
        self.execution_panel.append_log("Conectando ao WhatsApp Web...")
        self.controller.connect_whatsapp()

    def _disconnect(self) -> None:
        self.controller.disconnect_whatsapp()

    def _on_status(self, status: ConnectionStatus) -> None:
        self.connection_panel.set_status(status.value)

    def _add_recipient(self) -> None:
        name, phone = self.recipients_panel.get_form_values()
        ok, message, _ = self.controller.add_recipient(name, phone)
        self.execution_panel.append_log(message)
        if ok:
            self.recipients_panel.clear_form()
            self._refresh_recipients()
        else:
            self._show_toast(message)

    def _remove_recipient(self, recipient_id: int) -> None:
        self.controller.remove_recipient(recipient_id)
        self._refresh_recipients()
        self.execution_panel.append_log("Contato removido.")

    def _save_messages(self) -> None:
        for msg in self.messages_panel.collect_messages():
            self.controller.save_message(msg)
        self.execution_panel.append_log("Mensagens salvas.")

    def _save_timing(self) -> None:
        min_v, max_v, random_i = self.timing_panel.get_values()
        self.controller.save_timing_settings(min_v, max_v, random_i)
        self.execution_panel.append_log(
            f"Intervalos salvos: {min_v}s - {max_v}s"
            + (" (aleatório)" if random_i else "")
        )

    def _start_send(self) -> None:
        self._save_messages()
        self._save_timing()
        self.execution_panel.clear_log()
        ok, message = self.controller.start_sending()
        self.execution_panel.append_log(message)
        if not ok:
            self._show_toast(message)

    def _stop_send(self) -> None:
        self.controller.stop_sending()
        self.execution_panel.append_log("Solicitação de parada enviada.")

    def _on_progress(self, progress: SendProgress) -> None:
        self.execution_panel.update_progress(progress)

    def _show_toast(self, message: str) -> None:
        toast = ctk.CTkToplevel(self)
        toast.title("")
        toast.geometry("360x80")
        toast.configure(fg_color=COLORS["surface"])
        toast.attributes("-topmost", True)
        ctk.CTkLabel(toast, text=message, wraplength=320, text_color=COLORS["text"]).pack(
            expand=True, padx=16, pady=16
        )
        toast.after(2500, toast.destroy)

    def _on_close(self) -> None:
        self.controller.stop_sending()
        self.controller.disconnect_whatsapp()
        self.destroy()
        sys.exit(0)


def run_app() -> None:
    app = WhatsAppAutomationApp()
    app.mainloop()
