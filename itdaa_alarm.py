import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient
import time

# ==========================================
# [설정 영역]
TELEGRAM_TOKEN = '8591693660:AAEfxIObEWDFSgMktAANN42rHOcu-TIWxMo'  # 아까 복사한 긴 토큰 (따옴표 안에 넣으세요)
CHAT_ID = '8510718967'                      # 브라우저에서 확인한 숫자 ID (따옴표 안에 넣으세요)

# MongoDB 접속 설정 (로컬 DB 기준)
# 만약 Atlas를 쓴다면 "mongodb+srv://..." 주소를 넣으세요.
MONGO_URI = "mongodb+srv://dudwns1ms1234_db_user:dudwns123@cluster0.ujl2dwc.mongodb.net/?appName=Cluster0" 
DB_NAME = "itdaa_crawler"
COLLECTION_NAME = "classes"
# ==========================================

# DB 연결
client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

def send_telegram_msg(text):
    """텔레그램 메시지 전송 함수"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    params = {'chat_id': CHAT_ID, 'text': text}
    try:
        requests.get(url, params=params)
    except Exception as e:
        print(f"텔레그램 전송 실패: {e}")

def check_itdaa():
    print("🔄 사이트 확인 시작...")
    url = "https://www.itdaa.net/classes?job_type%5B%5D=17"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.encoding = 'utf-8'
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 아까 찾은 클래스 이름 사용
        items = soup.select('.live_class_item')
        
        if not items:
            print("게시글을 못 찾았습니다.")
            return

        new_count = 0
        
        # 가져온 리스트를 하나씩 돌면서 확인 (최신순이므로 위에서부터)
        for item in items:
            # 1. 정보 추출
            link_tag = item.find('a')
            if not link_tag or 'href' not in link_tag.attrs:
                continue
                
            link = "https://www.itdaa.net" + link_tag['href']
            full_text = item.get_text(strip=True)
            
            # 2. MongoDB 중복 확인 (링크를 기준으로 검색)
            # DB에 이미 이 링크가 존재하는지 확인
            existing_doc = collection.find_one({'link': link})
            
            if existing_doc:
                # 이미 DB에 있으면(예전에 알림 보낸 적 있음) -> 패스
                continue
            
            # 3. 새로운 글이면 -> 알림 보내고 저장
            print(f"✨ 새 글 발견! : {full_text[:20]}...")
            
            msg = f"🚀 [잇다] 새 클래스 알림!\n\n내용: {full_text}\n\n보러가기: {link}"
            send_telegram_msg(msg)
            
            # DB에 저장 (제목, 링크, 저장시간)
            doc = {
                'link': link,
                'content': full_text,
                'created_at': time.time()
            }
            collection.insert_one(doc)
            new_count += 1
            
            # 텔레그램 전송 간격 조절 (너무 빠르게 보내면 차단될 수 있음)
            time.sleep(1)

        if new_count == 0:
            print("✅ 새로운 글이 없습니다.")
        else:
            print(f"총 {new_count}개의 새 알림을 보냈습니다.")
            
    except Exception as e:
        print(f"에러 발생: {e}")

if __name__ == "__main__":
    check_itdaa()