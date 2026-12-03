import requests
import json
import os
from pywebpush import webpush, WebPushException

# ViuTV 外購劇 API 地址
API_URL = "https://api.viu.now.com/mobile/v1.1/category/get?category_id=5b0fa0001755f302885aa308&sort=hot"
DATA_FILE = "last_dramas.json"

# 你的 VAPID 憑證
VAPID_PUBLIC_KEY = "BNtUxRU1oQ_pfnfos06sCxB-wXRAXzd0NuNIm26mv7NQWpAbE8KwBTsBmRQowb1lE-aPVUQ6GiYzVb_F__u30Do"
VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY") # 從 GitHub Secrets 讀取
# 這是你手機/電腦瀏覽器訂閱後產生的 JSON
SUBSCRIPTION_INFO = json.loads(os.getenv("PUSH_SUBSCRIPTION_JSON", "{}"))

def send_push(text):
    if not SUBSCRIPTION_INFO:
        print("未設定 PUSH_SUBSCRIPTION_JSON，跳過發送")
        return
    try:
        webpush(
            subscription_info=SUBSCRIPTION_INFO,
            data=text,
            vapid_private_key=VAPID_PRIVATE_KEY,
            vapid_claims={"sub": "mailto:your_email@example.com"}
        )
        print("Push 通知已發送")
    except WebPushException as ex:
        print(f"發送失敗: {ex}")

# 1. 爬取最新數據
res = requests.get(API_URL)
items = res.json().get('data', [])
current_dramas = {item['id']: item['title'] for item in items}

# 2. 讀取舊數據做對比
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        old_dramas = json.load(f)
else:
    old_dramas = {}

# 3. 檢查是否有新劇
new_ids = set(current_dramas.keys()) - set(old_dramas.keys())

if new_ids:
    new_names = [current_dramas[id] for id in new_ids]
    msg = f"ViuTV 有新外購劇：{', '.join(new_names)}"
    print(msg)
    send_push(msg)
    
    # 更新本地 JSON 檔案
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(current_dramas, f, ensure_ascii=False, indent=2)
    
    # 告訴 GitHub Action 有更新，需要 Commit
    os.system('echo "HAS_NEW=true" >> $GITHUB_ENV')
else:
    print("沒有新劇。")
