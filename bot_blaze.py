from datetime import timezone
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime, timedelta
import time
import requests
BR_TZ = timezone(timedelta(hours=-3))


# ================= VARIÁVEIS GLOBAIS =================
WIN = 0
LOSS = 0

# ================= FUNÇÃO DE ACERTIVIDADE =================
def atualizar_acertividade(resultado):
    global WIN, LOSS
    if resultado == "win":
        WIN += 1
    elif resultado == "loss":
        LOSS += 1

    total = WIN + LOSS
    porcentagem = (WIN / total * 100) if total > 0 else 0

    mensagem = (
        f"📊 <b>Acertividade</b>\n\n"
        f"✅ Win: {WIN} / ❌ Loss: {LOSS}\n"
        f"📈 Porcentagem: {porcentagem:.2f}%"
    )
    enviar_telegram(mensagem)

# ================= CONFIGURAÇÕES =================
URL = "https://www.bestblaze.com.br/doubleBrancosDia"

TELEGRAM_TOKEN = "8323627087:AAE0mRvWXf0g6lkLnaI0WUfcv_nZV-Tjva8"
CHAT_ID = "-5066982747"

# ================= TELEGRAM =================
def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": mensagem,
        "parse_mode": "HTML"
    }
    requests.post(url, data=payload)

# ================= COLETA =================
def coletar_horarios():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--log-level=3")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.get(URL)
    time.sleep(5)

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

# ================= FILTRO POR HORA =================
def brancos_da_hora_atual(horarios):
    agora = datetime.now(BR_TZ)

    inicio = agora.replace(minute=0, second=0, microsecond=0)
    fim = inicio + timedelta(hours=1)

    brancos = []
    for h in horarios:
        dt = datetime.combine(
            agora.date(),
            datetime.strptime(h, "%H:%M:%S").time()
        ).replace(tzinfo=BR_TZ)

        if inicio <= dt < fim:
            brancos.append(dt)

    return sorted(brancos)


# ================= CÁLCULO =================
def calcular_previsao(brancos):
    if len(brancos) < 2:
        return None

    primeiro = brancos[0]
    segundo = brancos[1]

    digito1 = primeiro.minute % 10
    digito2 = segundo.minute % 10

    soma_minutos = digito1 + digito2
    previsao = segundo + timedelta(minutes=soma_minutos)

    return primeiro, segundo, previsao, soma_minutos

def monitorar_branco(previsao):
    gale = 0
    max_gale = 2
    interval = 10  # minutos entre cada gale

    while gale <= max_gale:
        agora = datetime.now()
        if agora >= previsao:
            # Coletar novamente horários do site para ver se o branco saiu
            horarios = coletar_horarios()
            brancos = brancos_da_hora_atual(horarios)

            saiu = any(dt >= previsao - timedelta(minutes=1) and dt <= previsao + timedelta(minutes=1) for dt in brancos)

            if saiu:
                enviar_telegram(f"✅ Branco saiu no horário previsto! Gale {gale} não necessário.")
                atualizar_acertividade("win")
                return
            else:
                if gale < max_gale:
                    gale += 1
                    previsao += timedelta(minutes=interval)
                    enviar_telegram(f"⚠️ Branco não saiu. Vamos para Gale {gale}.\n⏰ Novo horário: {previsao.strftime('%H:%M')}")
                else:
                    enviar_telegram(f"❌ Branco não saiu nem no Gale 2. Loss.")
                    atualizar_acertividade("loss")
                    return
        time.sleep(30)  # verifica a cada 30 segundos


# ================= MAIN =================
def main():
    horarios = coletar_horarios()
    brancos = brancos_da_hora_atual(horarios)

    if len(brancos) < 2:
        enviar_telegram("⚠️ Ainda não existem 2 brancos nesta hora.")
        return

    resultado = calcular_previsao(brancos)
    if not resultado:
        enviar_telegram("❌ Não foi possível calcular a previsão.")
        return

    primeiro, segundo, previsao, soma = resultado

    mensagem = (
        "📊 <b>Branco Detectado</b>\n\n"
        f"⏰ <b>Horário Previsto:</b> {previsao.strftime('%H:%M')}\n\n"
        "⚠️ <b>Observação:</b> Proteção de 1 minuto antes e 1 minuto depois do horário previsto"
    )
    enviar_telegram(mensagem)

    # Iniciar monitoramento automático do Gale
    monitorar_branco(previsao)

if __name__ == "__main__":
    main()

