# WhatsApp Automation Desktop

Aplicação desktop em Python para automação de envio de mensagens pelo **WhatsApp Web** via Selenium, com interface  e persistência em SQLite.


## Requisitos

- Python 3.12+
- Google Chrome instalado
- Windows, macOS ou Linux

## Instalação

```bash
cd d:\wpp
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Execução

```bash
python main.py
```

## Estrutura do projeto

```
wpp/
├── main.py
├── requirements.txt
├── gui/                 # Interface CustomTkinter
├── whatsapp/            # Driver Selenium e envio
├── database/            # SQLite
├── assets/
├── data/                # Banco e perfil Chrome (gerado)
└── logs/                # Logs de execução
```

## Fluxo de uso

1. Informe seu número (DDI) e clique em **Conectar WhatsApp**.
2. Escaneie o QR Code no Chrome (ou use sessão já salva no perfil local).
3. Cadastre de **1 a 10** destinatários com DDI.
4. Configure até **4 mensagens** (texto, imagem opcional, espera após envio).
5. Defina intervalos entre contatos (fixo ou aleatório).
6. Na aba **Execução**, clique em **Iniciar envio** e acompanhe o progresso.

## Observações técnicas

- O WhatsApp Web altera seletores com frequência; se algo falhar após uma atualização do site, pode ser necessário ajustar `whatsapp/driver.py` e `whatsapp/sender.py`.
- O perfil do Chrome fica em `data/chrome_profile` para reutilizar a sessão.
- O banco SQLite fica em `data/app.db`.
