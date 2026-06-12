from pathlib import Path
from tkinter import filedialog
from typing import Callable

import customtkinter as ctk

from database.models import MessageTemplate
from gui.theme import COLORS, FONT_BODY, FONT_SMALL, FONT_SUBTITLE


class MessageCard(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTkBaseClass,
        index: int,
        on_change: Callable[[], None],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=8, **kwargs)
        self.index = index
        self.on_change = on_change
        self.message_id: int | None = None
        self._image_path: str | None = None
        self._build()

    def _build(self) -> None:
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(12, 6))

        ctk.CTkLabel(
            top,
            text=f"Mensagem {self.index + 1}",
            font=FONT_SUBTITLE,
            text_color=COLORS["accent"],
        ).pack(side="left")

        self.enabled_var = ctk.BooleanVar(value=False)
        self.enabled_switch = ctk.CTkSwitch(
            top,
            text="Ativa",
            variable=self.enabled_var,
            command=self.on_change,
            progress_color=COLORS["primary"],
        )
        self.enabled_switch.pack(side="right")

        self.text_box = ctk.CTkTextbox(
            self,
            height=70,
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            font=FONT_BODY,
        )
        self.text_box.pack(fill="x", padx=12, pady=(0, 8))
        self.text_box.bind("<KeyRelease>", lambda _e: self.on_change())

        img_row = ctk.CTkFrame(self, fg_color="transparent")
        img_row.pack(fill="x", padx=12, pady=(0, 8))

        self.image_label = ctk.CTkLabel(
            img_row,
            text="Sem imagem",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.image_label.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            img_row,
            text="Imagem",
            width=80,
            height=30,
            fg_color=COLORS["surface_hover"],
            hover_color=COLORS["border"],
            command=self._pick_image,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            img_row,
            text="Limpar",
            width=70,
            height=30,
            fg_color=COLORS["surface_hover"],
            hover_color=COLORS["border"],
            command=self._clear_image,
        ).pack(side="left")

        wait_row = ctk.CTkFrame(self, fg_color="transparent")
        wait_row.pack(fill="x", padx=12, pady=(0, 12))

        ctk.CTkLabel(
            wait_row,
            text="Espera após envio (s):",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
        ).pack(side="left")

        self.wait_entry = ctk.CTkEntry(wait_row, width=60, height=30, fg_color=COLORS["surface"])
        self.wait_entry.insert(0, "5")
        self.wait_entry.pack(side="left", padx=8)
        self.wait_entry.bind("<KeyRelease>", lambda _e: self.on_change())

    def _pick_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Selecionar imagem",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.gif *.webp"), ("Todos", "*.*")],
        )
        if path:
            self._image_path = path
            self.image_label.configure(text=Path(path).name)
            self.on_change()

    def _clear_image(self) -> None:
        self._image_path = None
        self.image_label.configure(text="Sem imagem")
        self.on_change()

    def load(self, msg: MessageTemplate) -> None:
        self.message_id = msg.id
        self.enabled_var.set(msg.enabled)
        self.text_box.delete("1.0", "end")
        self.text_box.insert("1.0", msg.text)
        self._image_path = msg.image_path
        self.image_label.configure(
            text=Path(msg.image_path).name if msg.image_path else "Sem imagem"
        )
        self.wait_entry.delete(0, "end")
        self.wait_entry.insert(0, str(msg.wait_after_seconds))

    def to_template(self, sort_order: int) -> MessageTemplate:
        try:
            wait = max(0, int(self.wait_entry.get().strip() or "0"))
        except ValueError:
            wait = 5
        return MessageTemplate(
            id=self.message_id,
            text=self.text_box.get("1.0", "end").strip(),
            image_path=self._image_path,
            wait_after_seconds=wait,
            enabled=self.enabled_var.get(),
            sort_order=sort_order,
        )


class MessagesPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass, on_save: Callable[[], None], **kwargs) -> None:
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=12, **kwargs)
        self.on_save = on_save
        self.cards: list[MessageCard] = []
        self._build()

    def _build(self) -> None:
        ctk.CTkLabel(
            self,
            text="Mensagens (até 4)",
            font=FONT_SUBTITLE,
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(20, 8))

        ctk.CTkLabel(
            self,
            text="Configure texto, imagem opcional e tempo de espera após cada envio.",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 12))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=420)
        scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        for i in range(4):
            card = MessageCard(scroll, index=i, on_change=self.on_save)
            card.pack(fill="x", pady=6)
            self.cards.append(card)

        ctk.CTkButton(
            self,
            text="Salvar mensagens",
            height=40,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["text_on_primary"],
            command=self.on_save,
        ).pack(padx=20, pady=(0, 20))

    def load_messages(self, messages: list[MessageTemplate]) -> None:
        for i, card in enumerate(self.cards):
            if i < len(messages):
                card.load(messages[i])

    def collect_messages(self) -> list[MessageTemplate]:
        return [card.to_template(i) for i, card in enumerate(self.cards)]
