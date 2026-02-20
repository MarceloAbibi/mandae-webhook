from flask import Flask, request, jsonify
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import os
import json

app = Flask(__name__)

# ─── CONFIGURAÇÕES ────────────────────────────────────────────────
SPREADSHEET_ID = "SEU_ID_DA_PLANILHA_AQUI"
SHEET_NAME = "Página1"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
# ──────────────────────────────────────────────────────────────────

def get_sheet():
    creds_json = os.environ.get("GOOGLE_CREDENTIALS")
    if creds_json:
        creds_dict = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
    else:
        creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)
    return sheet


def extrair_dados_mandae(payload):
    nome_cliente = (
        payload.get("shipper", {}).get("name") or
        payload.get("receiver", {}).get("name") or
        payload.get("customer", {}).get("name") or
        payload.get("nome_cliente") or
        "N/A"
    )
    codigo_rastreio = (
        payload.get("trackingCode") or
        payload.get("tracking_code") or
        payload.get("codigo_rastreio") or
        payload.get("id") or
        "N/A"
    )
    valor = (
        payload.get("price") or
        payload.get("value") or
        payload.get("valor") or
        payload.get("totalValue") or
        "N/A"
    )
    status = (
        payload.get("status") or
        payload.get("statusCode") or
        "Coletado"
    )
    return nome_cliente, codigo_rastreio, valor, status


@app.route("/webhook/mandae", methods=["POST"])
def webhook_mandae():
    try:
        payload = request.get_json(force=True)
        if not payload:
            return jsonify({"erro": "Payload vazio ou inválido"}), 400

        print(f"[Webhook recebido] {datetime.now()} → {payload}")

        nome_cliente, codigo_rastreio, valor, status = extrair_dados_mandae(payload)
        data_hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        try:
            valor_fmt = f"R$ {float(valor):.2f}".replace(".", ",")
        except (ValueError, TypeError):
            valor_fmt = str(valor)

        nova_linha = [data_hora, nome_cliente, codigo_rastreio, valor_fmt, status]

        sheet = get_sheet()
        sheet.append_row(nova_linha)

        print(f"[Planilha atualizada] {nova_linha}")
        return jsonify({"sucesso": True, "dados": nova_linha}), 200

    except Exception as e:
        print(f"[ERRO] {e}")
        return jsonify({"erro": str(e)}), 500


@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "online", "servico": "Mandae Webhook → Google Sheets"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
