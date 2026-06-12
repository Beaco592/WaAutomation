import customtkinter as ctk

from gui.theme import COLORS, FONT_BODY, FONT_SMALL, FONT_SUBTITLE, STATUS_COLORS


class ConnectionPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass, **kwargs) -> None:
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=12, **kwargs)
        self._build()

    def _build(self) -> None:
        header = ctk.CTkLabel(
            self,
            text="Conexão WhatsApp",
            font=FONT_SUBTITLE,
            text_color=COLORS["text"],
            anchor="w",
        )
        header.pack(fill="x", padx=20, pady=(20, 8))

        desc = ctk.CTkLabel(
            self,
            text="Informe seu número e conecte via QR Code no Chrome.",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        desc.pack(fill="x", padx=20, pady=(0, 16))

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(row, text="Seu número (DDI)", font=FONT_BODY, text_color=COLORS["text_muted"]).pack(
            side="left", padx=(0, 8)
        )
        self.phone_entry = ctk.CTkEntry(
            row,
            placeholder_text="Ex: 5511999999999",
            width=280,
            height=40,
            fg_color=COLORS["bg"],
            border_color=COLORS["border"],
        )
        self.phone_entry.pack(side="left", fill="x", expand=True)

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 16))

        self.connect_btn = ctk.CTkButton(
            btn_row,
            text="Conectar WhatsApp",
            height=42,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["text_on_primary"],
            font=FONT_BODY,
        )
        self.connect_btn.pack(side="left", padx=(0, 10))

        self.disconnect_btn = ctk.CTkButton(
            btn_row,
            text="Desconectar",
            height=42,
            fg_color=COLORS["surface_hover"],
            hover_color=COLORS["border"],
            font=FONT_BODY,
        )
        self.disconnect_btn.pack(side="left")

        status_frame = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=8)
        status_frame.pack(fill="x", padx=20, pady=(0, 20))

        ctk.CTkLabel(
            status_frame,
            text="Status:",
            font=FONT_BODY,
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=16, pady=14)

        self.status_label = ctk.CTkLabel(
            status_frame,
            text="Desconectado",
            font=FONT_BODY,
            text_color=STATUS_COLORS["Desconectado"],
        )
        self.status_label.pack(side="left", padx=(0, 16), pady=14)

        self.status_dot = ctk.CTkLabel(
            status_frame,
            text="●",
            font=("Segoe UI", 18),
            text_color=STATUS_COLORS["Desconectado"],
        )
        self.status_dot.pack(side="right", padx=16)

    def set_status(self, status_text: str) -> None:
        color = STATUS_COLORS.get(status_text, COLORS["text_muted"])
        self.status_label.configure(text=status_text, text_color=color)
        self.status_dot.configure(text_color=color)

    def get_phone(self) -> str:
        return self.phone_entry.get().strip()

    def set_phone(self, phone: str) -> None:
        self.phone_entry.delete(0, "end")
        self.phone_entry.insert(0, phone)
