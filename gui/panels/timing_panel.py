import customtkinter as ctk

from gui.theme import COLORS, FONT_BODY, FONT_SMALL, FONT_SUBTITLE


class TimingPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass, on_save, **kwargs) -> None:
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=12, **kwargs)
        self.on_save = on_save
        self._build()

    def _build(self) -> None:
        ctk.CTkLabel(
            self,
            text="Intervalo entre contatos",
            font=FONT_SUBTITLE,
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(20, 8))

        ctk.CTkLabel(
            self,
            text="Defina o tempo em segundos entre o envio para cada contato.",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 16))

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(grid, text="Mínimo (s)", font=FONT_BODY, text_color=COLORS["text_muted"]).grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=6
        )
        self.min_entry = ctk.CTkEntry(grid, width=100, height=38, fg_color=COLORS["bg"])
        self.min_entry.grid(row=0, column=1, sticky="w", pady=6)

        ctk.CTkLabel(grid, text="Máximo (s)", font=FONT_BODY, text_color=COLORS["text_muted"]).grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=6
        )
        self.max_entry = ctk.CTkEntry(grid, width=100, height=38, fg_color=COLORS["bg"])
        self.max_entry.grid(row=1, column=1, sticky="w", pady=6)

        self.random_var = ctk.BooleanVar(value=False)
        self.random_switch = ctk.CTkSwitch(
            self,
            text="Usar intervalo aleatório entre mínimo e máximo",
            variable=self.random_var,
            progress_color=COLORS["primary"],
            font=FONT_BODY,
        )
        self.random_switch.pack(anchor="w", padx=20, pady=(8, 16))

        example = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=8)
        example.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkLabel(
            example,
            text="Exemplo: mínimo 20s, máximo 60s com aleatório ativo\n"
            "→ cada pausa será um valor entre 20 e 60 segundos.",
            font=FONT_SMALL,
            text_color=COLORS["text_muted"],
            justify="left",
        ).pack(padx=16, pady=14, anchor="w")

        ctk.CTkButton(
            self,
            text="Salvar intervalos",
            height=40,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["text_on_primary"],
            command=self.on_save,
        ).pack(padx=20, pady=(0, 20), anchor="w")

    def load_settings(self, settings: dict[str, str]) -> None:
        self.min_entry.delete(0, "end")
        self.min_entry.insert(0, settings.get("interval_min_seconds", "20"))
        self.max_entry.delete(0, "end")
        self.max_entry.insert(0, settings.get("interval_max_seconds", "60"))
        self.random_var.set(settings.get("random_interval", "0") == "1")

    def get_values(self) -> tuple[int, int, bool]:
        try:
            min_v = max(1, int(self.min_entry.get().strip() or "20"))
        except ValueError:
            min_v = 20
        try:
            max_v = max(min_v, int(self.max_entry.get().strip() or "60"))
        except ValueError:
            max_v = 60
        return min_v, max_v, self.random_var.get()
