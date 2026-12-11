from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import requests
import asyncio
import os

TOKEN = os.environ.get("TOKEN")
MI_ID = 8516645156

def calcular_ema(precios, periodo):
    ema = [sum(precios[:periodo]) / periodo]
    k = 2 / (periodo + 1)
    for p in precios[periodo:]:
        ema.append(p * k + ema[-1] * (1 - k))
    return ema[-1]

def calcular_rsi(precios, periodo=14):
    subidas = []
    bajadas = []
    for i in range(1, len(precios)):
        dif = precios[i] - precios[i-1]
        if dif > 0:
            subidas.append(dif)
            bajadas.append(0)
        else:
            subidas.append(0)
            bajadas.append(abs(dif))
    if len(subidas) < periodo:
        return 50
    avg_sub = sum(subidas[-periodo:]) / periodo
    avg_baj = sum(bajadas[-periodo:]) / periodo
    if avg_baj == 0:
        return 100
    rs = avg_sub / avg_baj
    return 100 - (100 / (1 + rs))

async def enviar_senal(bot, manual=False):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/GC=F?range=5d&interval=5m", headers=headers, timeout=15)
        data = r.json()["chart"]["result"][0]
        precios = [x for x in data["indicators"]["quote"][0]["close"] if x is not None]
        precio = precios[-1]
        ema9 = calcular_ema(precios, 9)
        ema21 = calcular_ema(precios, 21)
        rsi = calcular_rsi(precios)
        if ema9 > ema21 and rsi < 70:
            tp1 = precio * 1.0015
            tp2 = precio * 1.003
            sl = precio * 0.9985
            texto = f"🟢 ENTRADA ORO 5m - COMPRA\n\nPrecio: ${precio:.2f}\nTendencia: Alcista (5m)\nRSI: {rsi:.1f}\n\nEntrada: ${precio:.2f}\nTP1: ${tp1:.2f}\nTP2: ${tp2:.2f}\nSL: ${sl:.2f}"
            await bot.send_message(chat_id=MI_ID, text=texto)
        elif ema9 < ema21 and rsi > 30:
            tp1 = precio * 0.9985
            tp2 = precio * 0.997
            sl = precio * 1.0015
            texto = f"🔴 ENTRADA ORO 5m - VENTA\n\nPrecio: ${precio:.2f}\nTendencia: Bajista (5m)\nRSI: {rsi:.1f}\n\nEntrada: ${precio:.2f}\nTP1: ${tp1:.2f}\nTP2: ${tp2:.2f}\nSL: ${sl:.2f}"
            await bot.send_message(chat_id=MI_ID, text=texto)
        else:
            if manual:
                await bot.send_message(chat_id=MI_ID, text=f"🟡 Todavia no hay entrada en 5m.\nPrecio: ${precio:.2f} RSI: {rsi:.1f}\nTe aviso cuando aparezca una buena.")
    except:
        if manual:
            await bot.send_message(chat_id=MI_ID, text="No pude revisar ahora, intenta de nuevo en 1 min.")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    await update.message.reply_text("Hola! Toro de Oro 🐂💛\nEntro en 5m, te aviso cada 15 min solo si hay entrada buena.\nEscribe /senal para revisar ahora.")

async def senal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    await enviar_senal(context.bot, manual=True)

async def bucle_auto(app):
    await asyncio.sleep(10)
    while True:
        await enviar_senal(app.bot, manual=False)
        await asyncio.sleep(900)

async def al_iniciar(app):
    asyncio.create_task(bucle_auto(app))

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("senal", senal))
app.post_init = al_iniciar
print("Bot encendido en la nube...")
app.run_polling()
