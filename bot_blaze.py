from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime, timedelta, timezone
import time
import requests

# ================= TIMEZONE BRASIL =================
BR_TZ = timezone(timedelta(hours=-3))

# ================= VARIÁVEIS GLOBAIS =================
WIN = 0
LOSS = 0

# ================= CONFIGURAÇÕES =================
URL = "https://www.bestblaze.com.br/doubleBrancosDia"

TELEGRAM_TOKEN = "SEU_TOKEN_AQUI"
CHAT_ID = "SEU_CHAT_ID_AQUI"

# ================= TELEGRAM =================
def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": mensagem,
        "parse_mode": "HTML"
    }
    requests.post(url, data=payload)

# ================= ACERTIVIDADE =================
def atualizar_acertividade(resultado):
    global WIN, LOSS

    if resultado == "win":
        WIN += 1
    else:
        LOSS += 1

    total = WIN + LOSS
    porcentagem = (WIN / total * 100) if total > 0 else 0

    mensagem = (
        f"📊 <b>Acertividade</b>\n\n"
        f"✅ Win: {WIN}\n"
        f"❌ Loss: {LOSS}\n"
        f"📈 {porcentagem:.2f}%"
    )
    enviar_telegram(mensagem)

# ================= COLETA =================
def coletar_horarios():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--log-level=3")
    options.add_argument("--lang=pt-BR")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.get(URL)
    time.sleep(6)

    horarios = []

    elementos = driver.find_elements(By.XPATH, "//*[contains(text(), ':')]")
    for el in elementos:
        txt = el.text.strip()
        if len(txt) == 8 and txt.count(":") == 2:
            try:
                datetime.strptime(txt, "%H:%M:%S")
                horarios.append(txt)
            except:
                pass

    driver.quit()
    return sorted(horarios)

# ================= ÚLTIMOS 2 BRANCOS =================
def ultimos_dois_brancos(horarios):
    agora = datetime.now(BR_TZ)
    brancos = []

    for h in horarios:
        dt = datetime.combine(
            agora.date(),
            datetime.strptime(h, "%H:%M:%S").time()
        ).replace(tzinfo=BR_TZ)
        brancos.append(dt)

    return sorted(brancos)[-2:]

# ================= CÁLCULO =================
def calcular_previsao(brancos):
    primeiro, segundo = brancos

    dig1 = primeiro.minute % 10
    dig2 = segundo.minute % 10

    soma = dig1 + dig2
    previsao = segundo + timedelta(minutes=soma)

    return primeiro, segundo, previsao, soma

# ================= MONITORAMENTO =================
def monitorar_branco(previsao):
    gale = 0
    max_gale = 2
    intervalo = 10  # minutos

    while gale <= max_gale:
        agora = datetime.now(BR_TZ)

        if agora >= previsao:
            horarios = coletar_horarios()
            brancos = ultimos_dois_brancos(horarios)

            saiu = any(
                previsao - timedelta(minutes=1) <= b <= previsao + timedelta(minutes=1)
                for b in brancos
            )

            if saiu:
                enviar_telegram(f"✅ Branco confirmado! Gale {gale}")
                atualizar_acertividade("win")
                return
            else:
                if gale < max_gale:
                    gale += 1
                    previsao += timedelta(minutes=intervalo)
                    enviar_telegram(
                        f"⚠️ Não saiu. Gale {gale}\n"
                        f"⏰ Novo horário: {previsao.strftime('%H:%M')}"
                    )
                else:
                    enviar_telegram("❌ Branco não saiu. LOSS.")
                    atualizar_acertividade("loss")
                    return

        time.sleep(30)

# ================= MAIN =================
def main():
    horarios = coletar_horarios()

    if len(horarios) < 2:
        enviar_telegram("⚠️ Ainda não existem 2 brancos no histórico.")
        return

    brancos = ultimos_dois_brancos(horarios)

    primeiro, segundo, previsao, soma = calcular_previsao(brancos)

    mensagem = (
        "📊 <b>Branco Detectado</b>\n\n"
        f"🕒 Últimos brancos:\n"
        f"• {primeiro.strftime('%H:%M:%S')}\n"
        f"• {segundo.strftime('%H:%M:%S')}\n\n"
        f"⏰ <b>Previsão:</b> {previsao.strftime('%H:%M')}\n"
        "⚠️ Proteção ±1 minuto"
    )

    enviar_telegram(mensagem)
    monitorar_branco(previsao)

if __name__ == "__main__":
    main()
