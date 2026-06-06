from flask import Flask, request, jsonify
from flask_cors import CORS
import re
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)
CORS(app)

def clean_team_name(name):
    name = re.sub(r'https?://\S+', '', name)
    name = re.sub(r'[a-zA-Z0-9\-_\.]+\.(com|net|org|ly|ma|tn)', '', name)
    name = re.sub(r'/ar/match/\d+/', '', name)
    return name.strip()

def extract_match_info(url):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    try:
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        info = {"team1": "", "team2": "", "time": "", "date": "", "stadium": "", "channel": ""}
        
        # 1. استخراج أسماء الفرق من الرابط
        vs_match = re.search(r'/([^/]+)-vs-([^/]+)', url, re.I)
        if vs_match:
            info["team1"] = vs_match.group(1).replace('-', ' ').strip()
            info["team2"] = vs_match.group(2).replace('-', ' ').strip()
        
        # 2. استخراج الوقت والتاريخ والملعب والقناة
        page_text = soup.get_text()
        
        time_match = re.search(r'وقت المباراة\s+([0-9:]+)\s*(ص|م)', page_text)
        if time_match:
            info["time"] = f"{time_match.group(1)} {time_match.group(2)}اءً"
        
        date_match = re.search(r'تاريخ المباراة\s+([^\n]+)', page_text)
        if date_match:
            info["date"] = date_match.group(1).strip()
        
        stadium_match = re.search(r'ملعب\s+المباراة\s+([^\n]+)', page_text)
        if stadium_match:
            info["stadium"] = stadium_match.group(1).strip()
        
        channel_match = re.search(r'القناة\s+([^\n]+)', page_text)
        if channel_match:
            info["channel"] = channel_match.group(1).strip()
        
        # تنظيف الأسماء
        info["team1"] = clean_team_name(info["team1"])
        info["team2"] = clean_team_name(info["team2"])
        
        # تعيين قيم افتراضية
        if not info["team1"]: info["team1"] = "الفريق الأول"
        if not info["team2"]: info["team2"] = "الفريق الثاني"
        if not info["time"]: info["time"] = "وقت غير محدد"
        if not info["date"]: info["date"] = "تاريخ غير محدد"
        if not info["stadium"]: info["stadium"] = "ملعب غير محدد"
        if not info["channel"]: info["channel"] = "قناة غير محددة"
        
        return info
    except Exception as e:
        raise Exception(f"خطأ في الاستخراج: {str(e)}")

def fix_url(raw_url):
    raw_url = raw_url.strip()
    if not raw_url.startswith('http'):
        raw_url = 'https://' + raw_url
    return raw_url

@app.route('/')
def home():
    return jsonify({
        "status": "ok",
        "message": "API لمعلومات المباريات يعمل",
        "usage": "GET /?url=رابط_المباراة"
    })

@app.route('/', methods=['GET'])
def match_info():
    match_url = request.args.get('url')
    
    if not match_url:
        return jsonify({
            "success": False,
            "error": "الرجاء إدخال رابط المباراة",
            "example": "/?url=https://www.ysscores.com/ar/match/78601366/Asswehly-SC-vs-Al-Nasr-SC"
        })
    
    try:
        url = fix_url(match_url)
        info = extract_match_info(url)
        return jsonify({
            "success": True,
            "data": info
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        })

if __name__ == '__main__':
    app.run()