import os
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient
import time

# ==========================================
# [환경 변수 설정] GitHub Secrets에서 가져오기
# ==========================================
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN')
CHAT_ID = os.environ.get('CHAT_ID')
MONGO_URI = os.environ.get('MONGO_URI')

# (로컬 테스트용 예외 처리)
if not TELEGRAM_TOKEN or not MONGO_URI:
    print("환경 변수가 설정되지 않았습니다.")

# DB 연결
client = MongoClient(MONGO_URI)
db = client['itdaa_crawler']
collection = db['classes']

def send_telegram_msg(text):
    """텔레그램 메시지 전송 함수"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    params = {'chat_id': CHAT_ID, 'text': text}
    try:
        requests.get(url, params=params)
    except Exception as e:
        print(f"텔레그램 전송 실패: {e}")

def check_itdaa():
    # ★ 수정된 부분: 확인할 주소들을 리스트로 만듭니다 ★
    target_urls = [
        "https://www.itdaa.net/classes?job_type%5B%5D=17",  # 기존 (개발 직무)
        "https://www.itdaa.net/classes"                     # 추가 (전체 클래스)
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    # 리스트에 있는 주소를 하나씩 꺼내서 반복
    for url in target_urls:
        print(f"\n🔄 확인 중: {url}")
        
        try:
            response = requests.get(url, headers=headers)
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')
            
            items = soup.select('.live_class_item')
            
            if not items:
                print("  -> 게시글을 못 찾았습니다.")
                continue

            new_count = 0
            
            for item in items:
                # 1. 정보 추출
                link_tag = item.find('a')
                if not link_tag or 'href' not in link_tag.attrs:
                    continue
                    
                link = "https://www.itdaa.net" + link_tag['href']
                full_text = item.get_text(strip=True)
                
                # 2. MongoDB 중복 확인 (이미 저장된 링크면 패스)
                existing_doc = collection.find_one({'link': link})
                
                if existing_doc:
                    continue
                
                # 3. 새로운 글이면 -> 알림 보내고 저장
                print(f"  ✨ 새 글 발견! : {full_text[:20]}...")
                
                msg = f"🚀 [잇다] 새 클래스 알림!\n\n내용: {full_text[:100]}...\n\n보러가기: {link}"
                send_telegram_msg(msg)
                
                # DB에 저장
                doc = {
                    'link': link,
                    'content': full_text,
                    'created_at': time.time()
                }
                collection.insert_one(doc)
                new_count += 1
                
                time.sleep(1) # 전송 간격 조절

            if new_count == 0:
                print("  -> 새로운 글이 없습니다.")
            else:
                print(f"  -> 총 {new_count}개의 알림을 보냈습니다.")
                
        except Exception as e:
            print(f"  -> 에러 발생: {e}")

if __name__ == "__main__":
    check_itdaa()
