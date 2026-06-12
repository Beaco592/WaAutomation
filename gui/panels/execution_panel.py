import customtkinter as ctk

from gui.theme import COLORS, FONT_BODY, FONT_SMALL, FONT_SUBTITLE
from whatsapp.sender import SendProgress


class ExecutionPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass, **kwargs) -> None:
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=12, **kwargs)
        self._build()

    def _build(self) -> None:
        header_row = ctk.CTkFrame(self, fg_color="transparent")
        header_row.pack(fill="x", padx=20, pady=(20, 12))

        ctk.CTkLabel(
            header_row,
            text="Painel de execução",
            font=FONT_SUBTITLE,
            text_color=COLORS["text"],
        ).pack(side="left")

        self.start_btn = ctk.CTkButton(
            header_row,
            text="▶ Iniciar envio",
            height=42,
            width=140,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["text_on_primary"],
            font=FONT_BODY,
        )
        self.start_btn.pack(side="right", padx=(8, 0))

        self.stop_btn = ctk.CTkButton(
            header_row,
            text="■ Parar",
            height=42,
            width=100,
            fg_color=COLORS["danger"],
            hover_color="#D64A5A",
            text_color=COLORS["text_on_primary"],
            font=FONT_BODY,
        )
        self.stop_btn.pack(side="right")

        stats = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=8)
        stats.pack(fill="x", padx=20, pady=(0, 12))

        self.stat_labels: dict[str, ctk.CTkLabel] = {}
        items = [
            ("total", "Total de contatos", "0"),
            ("completed", "Concluídos", "0"),
            ("pending", "Pendentes", "0"),
            ("messages", "Mensagens enviadas", "0"),
            ("errors", "Erros", "0"),
        ]
        for i, (key, title, default) in enumerate(items):
            cell = ctk.CTkFrame(stats, fg_color="transparent")
            cell.grid(row=0, column=i, padx=12, pady=16, sticky="nsew")
            stats.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(cell, text=title, font=FONT_SMALL, text_color=COLORS["text_muted"]).pack()
            lbl = ctk.CTkLabel(
                cell, text=default, font=("Segoe UI", 20, "bold"), text_color=COLORS["text"]
            )
            lbl.pack()
            self.stat_labels[key] = lbl

        self.current_label = ctk.CTkLabel(
            self,
            text="Aguardando início...",
            font=FONT_BODY,
            text_color=COLORS["accent"],
            anchor="w",
        )
        self.current_label.pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkLabel(
            self,
            text="Log em tempo real",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", padx=20)

        self.log_box = ctk.CTkTextbox(
            self,
            height=220,
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            font=("Consolas", 11),
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(8, 20))
        self.log_box.configure(state="disabled")

    def update_progress(self, progress: SendProgress) -> None:
        self.stat_labels["total"].configure(text=str(progress.total_contacts))
        self.stat_labels["completed"].configure(text=str(progress.completed_contacts))
        self.stat_labels["pending"].configure(text=str(progress.pending_contacts))
        self.stat_labels["messages"].configure(text=str(progress.messages_sent))
        self.stat_labels["errors"].configure(text=str(progress.errors_count))

        if progress.is_running and progress.current_contact:
            self.current_label.configure(
                text=f"Enviando para: {progress.current_contact}",
                text_color=COLORS["warning"],
            )
        elif progress.is_running:
            self.current_label.configure(text="Processando...", text_color=COLORS["warning"])
        else:
            self.current_label.configure(text="Aguardando início...", text_color=COLORS["accent"])

    def append_log(self, line: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", line + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def clear_log(self) -> None:
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
