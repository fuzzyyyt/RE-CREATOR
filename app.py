import os
import html
import random
import requests
from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# ==========================================
# 1. 설정 (API 키 & DB)
# ==========================================
# 👇 발급받은 네이버 API 키를 여기에 입력하세요!
NAVER_CLIENT_ID = 'mQ3IN7YC4LQKx6NMErgS'
NAVER_CLIENT_SECRET = 'QW_Y8XLK8l'

# 데이터베이스 설정
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'recreator.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ==========================================
# 2. 데이터베이스 모델
# ==========================================
class Scrap(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    link = db.Column(db.String(500), nullable=False)
    desc = db.Column(db.Text)
    
with app.app_context():
    db.create_all()

# ==========================================
# 3. 네이버 API 호출 함수
# ==========================================
def search_naver(query, api_type='blog', display=20):
    base_url = "https://openapi.naver.com/v1/search"
    url = f"{base_url}/{api_type}.json"
    
    headers = {
        'X-Naver-Client-Id': NAVER_CLIENT_ID,
        'X-Naver-Client-Secret': NAVER_CLIENT_SECRET
    }
    params = {'query': query, 'display': display, 'sort': 'sim'}
    
    response = requests.get(url, headers=headers, params=params)
    return response.json()

# ==========================================
# 4. 라우팅 (페이지 연결)
# ==========================================

# [메인] 화면 (레벨 + 랜덤미션)
@app.route('/')
def index():
    # 1. 레벨 시스템
    count = Scrap.query.count()
    if count >= 6:
        level = '지구 지킴이 숲'
        badge = '🌳'
        msg = '와우! 당신은 진정한 환경 지킴이예요!'
        color = '#198754'
    elif count >= 3:
        level = '나무 크리에이터'
        badge = '🌿'
        msg = '무럭무럭 자라나고 있어요!'
        color = '#2DB400'
    else:
        level = '새싹 크리에이터'
        badge = '🌱'
        msg = '업사이클링의 첫걸음을 떼셨군요!'
        color = '#FFC107'

    # 2. 랜덤 미션
    missions = ["텀블러 쓰기 ☕", "플러그 뽑기 🔌", "이면지 쓰기 📝", "장바구니 쓰기 🛍️", "일회용품 거절 🍴"]
    mission = random.choice(missions)
        
    return render_template('index.html', count=count, level=level, badge=badge, msg=msg, color=color, mission=mission)

# 👇 [핵심 기능] 재료별 블로그 검색 결과 보여주기!
@app.route('/category/<keyword>')
def category(keyword):
    # 1. 지식백과
    encyc_data = search_naver(keyword, 'encyc', display=1)
    info = "관련된 환경 정보가 없습니다."
    if 'items' in encyc_data and encyc_data['items']:
        raw = encyc_data['items'][0]['description']
        info = html.unescape(raw).replace('<b>', '').replace('</b>', '')

    # 2. 블로그 (만들기 검색)
    query = f"{keyword} 업사이클링 만들기"
    blog_data = search_naver(query, 'blog')
    posts = blog_data.get('items', [])

    return render_template('card_list.html', keyword=keyword, info=info, posts=posts)

# [기능] 스크랩 저장
@app.route('/scrap', methods=['POST'])
def scrap_post():
    title = request.form['title']
    link = request.form['link']
    desc = request.form['desc']
    
    exists = Scrap.query.filter_by(link=link).first()
    if not exists:
        new_scrap = Scrap(title=title, link=link, desc=desc)
        db.session.add(new_scrap)
        db.session.commit()
        
    return redirect(url_for('my_page'))

# [마이페이지]
@app.route('/mypage')
def my_page():
    scraps = Scrap.query.order_by(Scrap.id.desc()).all()
    return render_template('mypage.html', scraps=scraps)

# [기능] 스크랩 삭제
@app.route('/delete_scrap/<int:id>')
def delete_scrap(id):
    scrap = Scrap.query.get(id)
    if scrap:
        db.session.delete(scrap)
        db.session.commit()
    return redirect(url_for('my_page'))

# [샵 찾기]
@app.route('/shops')
def shops():
    query = request.args.get('q', '서울 제로웨이스트 샵')
    shop_data = search_naver(query, 'local', display=5)
    shops = shop_data.get('items', [])
    return render_template('shops.html', shops=shops, query=query)

if __name__ == '__main__':
    app.run(debug=True)
