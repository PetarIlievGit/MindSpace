from flask import Flask, render_template, request, jsonify, redirect, url_for
import json
import os
from datetime import datetime, timedelta
import random
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64

app = Flask(__name__)
DATA_FILE = 'mindspace_data.json'


WELLNESS_TIPS = {
    'low': [
        "Диши длабоко: 4 секунди вдишување, 4 задржи, 4 издишување. Повтори 5 пати.",
        "Стави раце на гради. Кажи си: 'Ова е тежок ден, но ќе помине. Јас сум безбеден/а.'",
        "Слушај една песна што те прави среќен/а. Целосно, со затворени очи.",
        "Зборувај со некого на кого му веруваш - родител, пријател, наставник.",
        "Ако чувствата се преголеми, јави се на 070 1 234 567 (линија за млади).",
    ],
    'medium': [
        "Направи кратка прошетка надвор - 10 минути свеж воздух прави разлика.",
        "Испиши ги мислите во дневник. Она што е на хартија, не те притиска толку.",
        "Пиј вода и изедни нешто здраво - телото и умот се поврзани.",
        "Направи 5 минути stretching или лесна физичка активност.",
        "Целосно исклучи го телефонот 30 минути. Одморај и мозокот.",
    ],
    'high': [
        "Убаво е што се чувствуваш добро - сподели таа енергија со некој друг денес!",
        "Забележи што точно те прави среќен/а. Запиши го - ова е твојата 'рецепт за добар ден'.",
        "Искористи ја оваа енергија за нешто креативно или физичко.",
        "Биди благодарен/а - напиши 3 работи за кои си благодарен/на денес.",
        "Помогни на некој друг - тоа ги зајакнува и твоите позитивни чувства.",
    ]
}

CHALLENGES = [
    {"id": 1, "title": "10 минути надвор", "desc": "Проведи 10 минути надвор без екран. Забележи 3 работи што ги гледаш.", "points": 10, "category": "physical"},
    {"id": 2, "title": "Дневник на благодарност", "desc": "Запиши 3 работи за кои си благодарен/а денес.", "points": 15, "category": "emotional"},
    {"id": 3, "title": "5 длабоки вдишувања", "desc": "Направи 5 длабоки вдишувања полека, фокусирани на здивот.", "points": 10, "category": "mindfulness"},
    {"id": 4, "title": "Разговор со пријател", "desc": "Јави се или пиши на пријател на кого не си му пишал/а 1 недела.", "points": 20, "category": "social"},
    {"id": 5, "title": "Испиши 1 стрес", "desc": "Земи лист хартија. Испиши го најголемиот стрес. Потоа скинај го.", "points": 15, "category": "emotional"},
    {"id": 6, "title": "Пиј 8 чаши вода", "desc": "Денеска испиј барем 8 чаши вода.", "points": 10, "category": "physical"},
    {"id": 7, "title": "30 мин без телефон", "desc": "30 минути целосно без телефон или екран. Читај, цртај, шетај.", "points": 15, "category": "digital"},
    {"id": 8, "title": "Спиј пред 22ч", "desc": "Денеска легни пред 22:00 за квалитетен сон.", "points": 20, "category": "sleep"},
    {"id": 9, "title": "Кажи нешто убаво", "desc": "Кажи комплимент на некој - родител, пријател, наставник.", "points": 10, "category": "social"},
    {"id": 10, "title": "Активност што те прави среќен/а", "desc": "Направи 15 минути активност што вистински те прави среќен/а.", "points": 15, "category": "emotional"},
]

RESOURCES = [
    {"name": "Национална линија за деца - 0800 12 12", "desc": "Бесплатна, доверлива помош за деца и млади. Достапна 24/7.", "type": "phone"},
    {"name": "Младински центар 'Сакам да знам'", "desc": "Информации за ментално здравје, стрес, односи. anonimen.mk", "type": "web"},
    {"name": "Психолог во училиште", "desc": "Секое училиште има психолог/педагог - разговарај со нив.", "type": "school"},
    {"name": "Пиши на доверлив возрасен", "desc": "Секој возрасен на кого му веруваш може да биде почетна точка.", "type": "general"},
]

BADGES = [
    {"id": "first_entry", "name": "Прв чекор", "icon": "🌱", "desc": "Го направи првиот запис"},
    {"id": "streak_3", "name": "3 дена редоследно", "icon": "🔥", "desc": "3 дена по ред записи"},
    {"id": "streak_7", "name": "Недела на грижа", "icon": "⭐", "desc": "7 дена по ред записи"},
    {"id": "challenge_5", "name": "Истраен", "icon": "💪", "desc": "Заврши 5 предизвици"},
    {"id": "challenge_10", "name": "Војник", "icon": "🏆", "desc": "Заврши 10 предизвици"},
    {"id": "points_100", "name": "100 поени", "icon": "💯", "desc": "Собере 100 wellness поени"},
    {"id": "points_300", "name": "Мозок", "icon": "🧠", "desc": "Собере 300 wellness поени"},
]


def load_data():
    if not os.path.exists(DATA_FILE):
        default = {
            "user": {"name": "", "joined": datetime.now().isoformat()},
            "entries": [],
            "completed_challenges": [],
            "points": 0,
            "badges": [],
            "settings": {"reminder_time": "20:00"}
        }
        save_data(default)
        return default
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def calculate_streak(entries):
    if not entries:
        return 0
    dates = sorted(set([e['date'] for e in entries]), reverse=True)
    streak = 0
    today = datetime.now().date()
    expected = today
    for d in dates:
        d_date = datetime.fromisoformat(d).date()
        if d_date == expected:
            streak += 1
            expected -= timedelta(days=1)
        else:
            break
    return streak

def check_new_badges(data):
    new_badges = []
    earned = set(data.get('badges', []))
    entries = data.get('entries', [])
    streak = calculate_streak(entries)
    completed = len(data.get('completed_challenges', []))
    points = data.get('points', 0)

    candidates = [
        ('first_entry', len(entries) >= 1),
        ('streak_3', streak >= 3),
        ('streak_7', streak >= 7),
        ('challenge_5', completed >= 5),
        ('challenge_10', completed >= 10),
        ('points_100', points >= 100),
        ('points_300', points >= 300),
    ]
    for badge_id, condition in candidates:
        if condition and badge_id not in earned:
            new_badges.append(badge_id)
            data['badges'].append(badge_id)
    return new_badges

def generate_recommendation(entry, all_entries):
    mood = entry['mood']
    sleep = entry.get('sleep_hours', 7)
    exercise = entry.get('exercise_min', 0)
    social = entry.get('social_interaction', 'medium')
    stress = entry.get('stress_level', 5)

    recs = []
    
    if sleep < 7:
        recs.append("😴 Спиењето е пократко од 7 часа - обиди се да легнеш 30 мин порано утре. Спиењето е #1 за ментално здравје.")
    elif sleep > 10:
        recs.append("😴 Спиеш многу - можеби телото ти кажува дека му треба одмор. Слушај го.")
    
    if exercise < 20:
        recs.append("🏃 Само 20 мин прошетка утре може да го намали стресот за 30%. Телото и умот се заедно.")
    elif exercise >= 30:
        recs.append("🏃 Одлично движење денес! Редовноста е суперсила.")
    
    if stress >= 7:
        recs.append("💭 Стресот е висок. Обиди се со 4-7-8 дишење: вдиши 4, задржи 7, издиши 8.")
        recs.append("💭 Зборувај со некој. Не мора да бидеш сам/а со тешките мисли.")
    
    if social == 'low':
        recs.append("👥 Имавме малку социјална интеракција денес. Дури и 5 мин разговор со пријател значи.")
    elif social == 'high':
        recs.append("👥 Одлична социјална енергија денес! Тоа е една од најголемите заштити за ментално здравје.")
    
    if len(all_entries) >= 3:
        recent = all_entries[-7:] if len(all_entries) >= 7 else all_entries
        avg_mood = sum(e['mood'] for e in recent) / len(recent)
        if mood > avg_mood + 0.5:
            recs.append("📈 Денес си над просекот од минатата недела. Што направи различно? Запамти го!")
        elif mood < avg_mood - 0.5:
            recs.append("📉 Денес е потежок од вообичаено. Тоа е ОК - не си сам/а, и утре е нов ден.")
    
    if not recs:
        recs.append("✨ Стабилен ден. Продолжи така - малите постојани навики прават големи разлики.")
    
    return recs

def create_mood_chart(entries):
    if not entries:
        return None
    
    recent = entries[-14:]
    dates = [datetime.fromisoformat(e['date']).strftime('%d/%m') for e in recent]
    moods = [e['mood'] for e in recent]
    
    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor('#1a1a2e')
    ax.set_facecolor('#1a1a2e')
    
    ax.plot(dates, moods, marker='o', linewidth=2.5, markersize=8, 
            color='#8b7fd6', markerfacecolor='#f0c674', markeredgecolor='#8b7fd6')
    ax.fill_between(range(len(dates)), moods, alpha=0.2, color='#8b7fd6')
    
    ax.set_ylim(1, 5.5)
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_yticklabels(['😞 Лошо', '😕 Тешко', '😐 Неутрално', '🙂 Добро', '😄 Одлично'], color='white')
    ax.set_xlabel('Дата', color='white')
    ax.set_title('Твоето расположение - 14 дена', color='white', fontsize=14, fontweight='bold')
    ax.tick_params(colors='white')
    ax.grid(True, alpha=0.2, color='white')
    
    for spine in ax.spines.values():
        spine.set_color('white')
        spine.set_alpha(0.3)
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    img = io.BytesIO()
    plt.savefig(img, format='png', facecolor='#1a1a2e', dpi=100)
    img.seek(0)
    plt.close()
    return base64.b64encode(img.getvalue()).decode()

def create_factors_chart(entries):
    if len(entries) < 2:
        return None
    
    recent = entries[-14:]
    sleep = [e.get('sleep_hours', 7) for e in recent]
    exercise = [e.get('exercise_min', 0) for e in recent]
    stress = [e.get('stress_level', 5) for e in recent]
    dates = [datetime.fromisoformat(e['date']).strftime('%d/%m') for e in recent]
    
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    fig.patch.set_facecolor('#1a1a2e')
    
    colors = ['#f0c674', '#82c4c3', '#e07b91']
    titles = ['😴 Спиење (часови)', '🏃 Физичка активност (мин)', '💭 Ниво на стрес (1-10)']
    data_series = [sleep, exercise, stress]
    ylabels = ['Часови', 'Минути', 'Стрес']
    
    for ax, data, color, title, ylabel in zip(axes, data_series, colors, titles, ylabels):
        ax.set_facecolor('#1a1a2e')
        ax.bar(dates, data, color=color, alpha=0.85, edgecolor='white', linewidth=0.5)
        ax.set_title(title, color='white', fontsize=12, loc='left', fontweight='bold')
        ax.set_ylabel(ylabel, color='white')
        ax.tick_params(colors='white')
        ax.grid(True, alpha=0.2, color='white', axis='y')
        for spine in ax.spines.values():
            spine.set_color('white')
            spine.set_alpha(0.3)
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    img = io.BytesIO()
    plt.savefig(img, format='png', facecolor='#1a1a2e', dpi=100)
    img.seek(0)
    plt.close()
    return base64.b64encode(img.getvalue()).decode()

@app.route('/')
def index():
    data = load_data()
    entries = data.get('entries', [])
    streak = calculate_streak(entries)
    today = datetime.now().date().isoformat()
    today_entry = next((e for e in entries if e['date'] == today), None)
    
    return render_template('index.html',
                         user=data.get('user', {}),
                         entries=entries,
                         streak=streak,
                         points=data.get('points', 0),
                         today_entry=today_entry,
                         badges=[b for b in BADGES if b['id'] in data.get('badges', [])],
                         challenges=random.sample(CHALLENGES, min(3, len(CHALLENGES))))

@app.route('/checkin', methods=['GET', 'POST'])
def checkin():
    if request.method == 'POST':
        data = load_data()
        entry = {
            'date': request.form.get('date', datetime.now().date().isoformat()),
            'mood': int(request.form.get('mood', 3)),
            'mood_note': request.form.get('mood_note', '').strip(),
            'sleep_hours': float(request.form.get('sleep_hours', 7)),
            'sleep_quality': int(request.form.get('sleep_quality', 3)),
            'exercise_min': int(request.form.get('exercise_min', 0)),
            'social_interaction': request.form.get('social_interaction', 'medium'),
            'stress_level': int(request.form.get('stress_level', 5)),
            'screen_time': float(request.form.get('screen_time', 2)),
            'gratitude': request.form.get('gratitude', '').strip(),
            'timestamp': datetime.now().isoformat()
        }
        
        data['entries'] = [e for e in data['entries'] if e['date'] != entry['date']]
        data['entries'].append(entry)
        data['entries'].sort(key=lambda x: x['date'])
        
        data['points'] = data.get('points', 0) + 5
        
        recommendations = generate_recommendation(entry, data['entries'])
        new_badges = check_new_badges(data)
        
        save_data(data)
        return render_template('checkin_result.html',
                             entry=entry,
                             recommendations=recommendations,
                             new_badges=[b for b in BADGES if b['id'] in new_badges],
                             points=data.get('points', 0),
                             streak=calculate_streak(data['entries']))
    
    return render_template('checkin.html', today=datetime.now().date().isoformat())

@app.route('/dashboard')
def dashboard():
    data = load_data()
    entries = data.get('entries', [])
    mood_chart = create_mood_chart(entries) if entries else None
    factors_chart = create_factors_chart(entries) if len(entries) >= 2 else None
    
    stats = {}
    if entries:
        stats['total_entries'] = len(entries)
        stats['avg_mood'] = round(sum(e['mood'] for e in entries) / len(entries), 2)
        stats['avg_sleep'] = round(sum(e.get('sleep_hours', 7) for e in entries) / len(entries), 1)
        stats['avg_stress'] = round(sum(e.get('stress_level', 5) for e in entries) / len(entries), 1)
        stats['avg_exercise'] = round(sum(e.get('exercise_min', 0) for e in entries) / len(entries), 1)
        stats['streak'] = calculate_streak(entries)
        stats['best_mood'] = max(e['mood'] for e in entries)
        stats['recent_7_avg'] = round(sum(e['mood'] for e in entries[-7:]) / min(7, len(entries)), 2)
    
    return render_template('dashboard.html',
                         entries=entries,
                         mood_chart=mood_chart,
                         factors_chart=factors_chart,
                         stats=stats,
                         points=data.get('points', 0))

@app.route('/challenges')
def challenges():
    data = load_data()
    completed_ids = set(data.get('completed_challenges', []))
    return render_template('challenges.html',
                         challenges=CHALLENGES,
                         completed_ids=completed_ids,
                         points=data.get('points', 0))

@app.route('/complete_challenge/<int:challenge_id>', methods=['POST'])
def complete_challenge(challenge_id):
    data = load_data()
    challenge = next((c for c in CHALLENGES if c['id'] == challenge_id), None)
    if not challenge:
        return jsonify({'error': 'Challenge not found'}), 404
    
    if challenge_id not in data.get('completed_challenges', []):
        data.setdefault('completed_challenges', []).append(challenge_id)
        data['points'] = data.get('points', 0) + challenge['points']
        new_badges = check_new_badges(data)
        save_data(data)
        return jsonify({
            'success': True,
            'points_added': challenge['points'],
            'total_points': data['points'],
            'new_badges': [b for b in BADGES if b['id'] in new_badges]
        })
    return jsonify({'success': False, 'message': 'Веќе завршено'})

@app.route('/resources')
def resources():
    return render_template('resources.html', resources=RESOURCES)

@app.route('/badges')
def badges():
    data = load_data()
    earned = data.get('badges', [])
    return render_template('badges.html',
                         badges=BADGES,
                         earned=earned,
                         points=data.get('points', 0))

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/api/insight')
def api_insight():
    data = load_data()
    entries = data.get('entries', [])
    if not entries:
        return jsonify({'insight': 'Направи го првиот преглед за да добиеш увид.'})
    
    last7 = entries[-7:] if len(entries) >= 7 else entries
    avg = sum(e['mood'] for e in last7) / len(last7)
    
    if avg >= 4:
        insight = "Одлично се грижиш за себе. Редовноста е суперсила."
    elif avg >= 3:
        insight = "Стабилно. Мали подобрувања се можни - обиди се со 1 предизвик дневно."
    else:
        insight = "Изгледа дека моментално е потешко. Тоа е ОК. Зборувај со некој на кого му веруваш."
    
    return jsonify({'insight': insight, 'avg_mood': round(avg, 2)})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
