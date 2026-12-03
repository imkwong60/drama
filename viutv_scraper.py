import requests
import json
import os
from pywebpush import webpush, WebPushException

# 1. 配置
VIUTV_API = "https://api.viu.now.com/mobile/v1.1/category/get?category_id=5b0fa0001755f302885aa308&sort=hot"
DATA_FILE = "last_dramas.json"

VAPID_PUBLIC_KEY = "BNtUxRU1oQ_pfnfos06sCxB-wXRAXzd0NuNIm26mv7NQWpAbE8KwBTsBmRQowb1lE-aPVUQ6GiYzVb_F__u30Do"
VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY")
SUBSCRIPTION_STR = os.getenv("PUSH_SUBSCRIPTION_JSON", "{}")

def send_push(title, body):
    try:
        # 檢查是否能解析 JSON
        sub_info = json.loads(SUBSCRIPTION_STR)
        if not sub_info:
            print("錯誤: PUSH_SUBSCRIPTION_JSON 為空")
            return

        webpush(
            subscription_info=sub_info,
            data=json.dumps({"title": title, "body": body}),
            vapid_private_key=VAPID_PRIVATE_KEY,
            vapid_claims={"sub": "mailto:admin@example.com"}
        )
        print(f"成功發送推送通知: {title}")
    except json.JSONDecodeError:
        print("錯誤: PUSH_SUBSCRIPTION_JSON 格式唔正確，請檢查 Secrets 設定")
    except WebPushException as ex:
        print(f"WebPush 失敗 (可能 Key 唔夾): {ex}")
    except Exception as ex:
        print(f"發送時發生未知錯誤: {ex}")

def main():
    print("正在爬取 ViuTV...")
    try:
        response = requests.get(VIUTV_API, timeout=20)
        response.raise_for_status()
        data = response.json()
        current_dramas = {str(item['id']): item['title'] for item in data.get('data', [])}
        print(f"爬取成功，共搵到 {len(current_dramas)} 套劇集")
    except Exception as e:
        print(f"爬取失敗: {e}")
        return

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            old_dramas = json.load(f)
    else:
        old_dramas = {}

    new_ids = set(current_dramas.keys()) - set(old_dramas.keys())
    
    if new_ids:
        new_names = [current_dramas[id] for id in new_ids]
        alert_msg = f"發現新外購劇: {', '.join(new_names)}"
        print(alert_msg)
        
        send_push("ViuTV 新劇提醒", alert_msg)
        
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(current_dramas, f, ensure_ascii=False, indent=2)
        
        if 'GITHUB_ENV' in os.environ:
            with open(os.environ['GITHUB_ENV'], 'a') as env_file:
                env_file.write("HAS_NEW_DRAMA=true\n")
    else:
        print("暫時冇新劇。")

if __name__ == "__main__":
    main()
