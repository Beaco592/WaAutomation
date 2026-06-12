"""Paleta visual inspirada no WhatsApp (tema escuro)."""

COLORS = {
    "bg": "#0B141A",
    "surface": "#111B21",
    "surface_hover": "#2A3942",
    "border": "#313D45",
    "primary": "#00A884",
    "primary_hover": "#06CF9C",
    "success": "#25D366",
    "warning": "#F7C948",
    "danger": "#F15C6D",
    "text": "#E9EDEF",
    "text_muted": "#8696A0",
    "accent": "#53BDEB",
    "text_on_primary": "#FFFFFF",
}

FONT_FAMILY = "Segoe UI"
FONT_TITLE = (FONT_FAMILY, 22, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 14, "bold")
FONT_BODY = (FONT_FAMILY, 13)
FONT_SMALL = (FONT_FAMILY, 11)

STATUS_COLORS = {
    "Desconectado": COLORS["text_muted"],
    "Aguardando QR Code": COLORS["warning"],
    "Conectado": COLORS["success"],
}
