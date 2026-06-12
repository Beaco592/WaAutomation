import customtkinter as ctk

from database.models import Recipient
from gui.theme import COLORS, FONT_BODY, FONT_SMALL, FONT_SUBTITLE


class RecipientsPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass, **kwargs) -> None:
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=12, **kwargs)
        self._rows: dict[int, ctk.CTkFrame] = {}
        self._build()

    def _build(self) -> None:
        ctk.CTkLabel(
            self,
            text="Destinatários (máx. 10)",
            font=FONT_SUBTITLE,
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(20, 8))

        ctk.CTkLabel(
            self,
            text="Adicione contatos que autorizaram o recebimento das mensagens.",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 12))

        form = ctk.CTkFrame(self, fg_color="transparent")
        form.pack(fill="x", padx=20, pady=(0, 8))

        self.name_entry = ctk.CTkEntry(
            form,
            placeholder_text="Nome (opcional)",
            width=180,
            height=38,
            fg_color=COLORS["bg"],
            border_color=COLORS["border"],
        )
        self.name_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        self.phone_entry = ctk.CTkEntry(
            form,
            placeholder_text="Número com DDI",
            height=38,
            fg_color=COLORS["bg"],
            border_color=COLORS["border"],
        )
        self.phone_entry.grid(row=0, column=1, padx=(0, 8), sticky="ew")

        self.add_btn = ctk.CTkButton(
            form,
            text="+ Adicionar",
            width=120,
            height=38,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["text_on_primary"],
        )
        self.add_btn.grid(row=0, column=2)

        form.grid_columnconfigure(1, weight=1)

        self.count_label = ctk.CTkLabel(
            self,
            text="0 / 10 contatos",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.count_label.pack(fill="x", padx=20, pady=(4, 8))

        self.list_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["bg"],
            corner_radius=8,
            height=200,
        )
        self.list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def get_form_values(self) -> tuple[str, str]:
        return self.name_entry.get().strip(), self.phone_entry.get().strip()

    def clear_form(self) -> None:
        self.name_entry.delete(0, "end")
        self.phone_entry.delete(0, "end")

    def render_list(self, recipients: list[Recipient], on_remove) -> None:
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        self._rows.clear()

        if not recipients:
            ctk.CTkLabel(
                self.list_frame,
                text="Nenhum contato cadastrado.",
                font=FONT_SMALL,
                text_color=COLORS["text_muted"],
            ).pack(pady=20)
        else:
            for r in recipients:
                row = ctk.CTkFrame(self.list_frame, fg_color=COLORS["surface"], corner_radius=6)
                row.pack(fill="x", pady=4, padx=4)

                label = r.name if r.name else "Sem nome"
                text = f"{label}  •  +{r.phone}"
                ctk.CTkLabel(row, text=text, font=FONT_BODY, text_color=COLORS["text"], anchor="w").pack(
                    side="left", padx=12, pady=10
                )
                btn = ctk.CTkButton(
                    row,
                    text="Remover",
                    width=80,
                    height=28,
                    fg_color=COLORS["danger"],
                    hover_color="#dc2626",
                    command=lambda rid=r.id: on_remove(rid) if r.id else None,
                )
                btn.pack(side="right", padx=8, pady=6)
                if r.id:
                    self._rows[r.id] = row

        self.count_label.configure(text=f"{len(recipients)} / 10 contatos")
