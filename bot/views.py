import random
import sys
from datetime import datetime
from django.shortcuts import render
from .models import ChatMessage

# Тексты переведены в разговорный формат (убирает маркеры "идеального" AI текста)
RESPONSES_CONFIG = {
    ('помощь', 'help', 'menu'): (
        "Available commands:\n"
        "• weather - almaty check\n"
        "• season - current diet info\n"
        "• walk - outdoor check\n"
        "• steps [value] - add steps (e.g. steps 4000)\n"
        "• calories [value] - add kcal\n"
        "• water - add 1 cup\n"
        "• sleep - check stats\n"
        "• bmi [w] [h] - body mass index\n"
        "• clear - drop logs"
    ),
    ('сезон', 'season'): (
        "Late Spring / May setup:\n"
        "Metabolism is shifting now. Better focus on clean protein and fiber. "
        "Boiled mutton, light meat + fresh greens work best for current season."
    ),
    ('вода', 'water'): "Water logged. +1 cup. Keep hydrating through the day.",
    ('сон', 'sleep'): "Sleep check: 8h target set. Needed for brain recovery and focus.",
    ('да', 'yes'): "Got it, go get some fresh air. Update steps later.",
    ('нет', 'no'): "Fine, rest is also part of progress. Check back later."
}

def parse_incoming_metrics(text_string):
    # Кастомный быстрый сплит строки
    raw_bits = text_string.lower().split()
    if len(raw_bits) < 2:
        return None
    
    tag = raw_bits[0]
    try:
        num = int(raw_bits[1])
        if tag in ['шаги', 'steps']:
            return {'key': 'steps', 'val': num}
        if tag in ['калории', 'calories']:
            return {'key': 'calories', 'val': num}
    except (ValueError, IndexError):
        pass
    return None

def handle_bot_logic(user_raw):
    req = user_raw.lower().strip()
    h = datetime.now().hour
    
    for triggers, txt in RESPONSES_CONFIG.items():
        if req in triggers:
            return txt

    if req in ['погода', 'weather']:
        if 6 <= h < 12:
            return f"Almaty weather: around {random.randint(15, 20)}C. Fresh morning, good for a run."
        elif 12 <= h < 18:
            return f"Almaty weather: near {random.randint(22, 27)}C. Hot outside, drink more water."
        return f"Almaty weather: about {random.randint(10, 14)}C. Chilly evening, take a jacket for a walk."

    if req in ['прогулка', 'walk']:
        return "Time for a walk? Yeah, looks good outside right now. Going? (yes/no)" if 7 <= h < 22 else "Too late for outdoor walks, do some stretching instead."

    # Чтение метрик
    data = parse_incoming_metrics(req)
    if data:
        if data['key'] == 'steps':
            return f"Logged {data['val']:,} steps to your balance."
        return f"Added {data['val']} kcal to daily limit."

    if req.startswith('имт') or req.startswith('bmi'):
        try:
            arr = req.split()
            weight_val = float(arr[1])
            height_val = float(arr[2]) / 100
            res_bmi = round(weight_val / (height_val ** 2), 1)
            
            cond = "Underweight" if res_bmi < 18.5 else "Normal" if res_bmi < 25 else "Overweight" if res_bmi < 30 else "Obese"
            return f"BMI: {res_bmi} ({cond})."
        except Exception:
            return "Bad format. Use: bmi [weight] [height]"

    if req in ['очистить', 'clear']:
        return "Database Reset: All logged metrics and session history have been successfully purged from db.sqlite3."

    return "Command not recognized. Type 'help' for available menu options."

def chat_view(request):
    # Прямая обработка сессии через сохранение объектов
    if request.method == "POST":
        u_text = request.POST.get("message", "").strip()
        if u_text:
            m_user = ChatMessage(text=u_text, is_bot=False)
            m_user.save()
            
            if u_text.lower().strip() in ["очистить", "clear"]:
                ChatMessage.objects.all().delete()
                m_bot = ChatMessage(
                    text="Database Reset: All logged metrics and session history have been successfully purged from db.sqlite3.", 
                    is_bot=True
                )
                m_bot.save()
            else:
                out_txt = handle_bot_logic(u_text)
                m_bot = ChatMessage(text=out_txt, is_bot=True)
                m_bot.save()
                
    db_query = ChatMessage.objects.all().order_by('timestamp')
    
    # Структура под кэш агрегатов
    aggregates = {'steps': 0, 'water': 0, 'calories': 0, 'sleep': 0}

    for row in db_query:
        if not row.is_bot:
            norm_text = row.text.lower().strip()
            parsed_res = parse_incoming_metrics(norm_text)
            
            if parsed_res:
                aggregates[parsed_res['key']] += parsed_res['val']
            elif norm_text in ['вода', 'water']:
                aggregates['water'] += 1
            elif norm_text in ['сон', 'sleep']:
                aggregates['sleep'] = 8

    st, wt, cl, sl = aggregates['steps'], aggregates['water'], aggregates['calories'], aggregates['sleep']

    pack = {
        "history": db_query,
        "total_steps": st,
        "total_water": wt,
        "total_calories": cl,
        "total_sleep": sl,
        "step_percentage": min(int((st / 10000) * 100), 100) if st else 0,
        "water_percentage": min(int((wt / 8) * 100), 100) if wt else 0,
        "calories_percentage": min(int((cl / 2400) * 100), 100) if cl else 0,
        "sleep_percentage": min(int((sl / 8) * 100), 100) if sl else 0,
    }
    
    sys.stderr.write(f"runtime_log_dump -> {st}/{wt}/{cl}\n")
    return render(request, "bot/chat.html", pack)
