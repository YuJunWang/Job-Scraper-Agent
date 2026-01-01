import pandas as pd
import folium
import time
import os
from geopy.geocoders import Nominatim
from folium.plugins import MarkerCluster

# ==========================================
# 1. 設定
# ==========================================
DATA_FOLDER = "data"
# 鎖定包含 _map_data_ 的檔案
files = [f for f in os.listdir(DATA_FOLDER) if f.endswith('.csv') and '_map_data_' in f]

if not files:
    print("❌ 找不到含有 '_map_data_' 的資料檔，請確認 data 資料夾。")
    exit()
    
# 排序抓最新的
latest_file = sorted(files)[-1]
csv_path = os.path.join(DATA_FOLDER, latest_file)
print(f"📂 正在讀取資料檔: {csv_path}")

df = pd.read_csv(csv_path)

# 初始化地圖 (中心點設在台灣)
m = folium.Map(location=[23.6, 120.9], zoom_start=8)
marker_cluster = MarkerCluster().add_to(m)

geolocator = Nominatim(user_agent="job_scout_map_v2") # 改個 agent 名稱避免被 cache 擋

# ==========================================
# 2. 核心邏輯
# ==========================================
print("🌍 開始將地址轉換為經緯度 (Geocoding)...")

success_count = 0
for index, row in df.iterrows():
    # 🔥 關鍵修正：防禦性取值 🔥
    # 1. 如果是 NaN (float)，轉成空字串
    if pd.isna(row['location']):
        location_str = ""
    else:
        location_str = str(row['location']).strip() # 強制轉字串並去空白

    title = row.get('title', 'Unknown Job')
    # 這裡也要防禦，有些舊資料可能沒有 company 欄位
    company = row.get('company', 'Unknown Company') 
    if pd.isna(company): company = "Unknown Company"
        
    salary = row.get('salary_avg', 0)
    skills = row.get('skills', '[]')
    url = row.get('url', '#')
    
    # 2. 嚴格過濾無效地址
    # 如果是空字串、Unknown、None，或者長度太短(例如只寫"台灣")，就跳過
    if not location_str or location_str.lower() == 'unknown' or len(location_str) < 3:
        print(f"   ⏩ 跳過無效地址: {company} ({location_str})")
        continue
        
    try:
        # 呼叫 OpenStreetMap API
        location = geolocator.geocode(location_str, timeout=10)
        
        if location:
            lat = location.latitude
            lon = location.longitude
            
            # --- 決定標記顏色 ---
            try:
                salary_val = int(salary)
                if salary_val >= 100000:
                    color = 'red'
                    icon = 'star'
                elif salary_val >= 60000:
                    color = 'orange'
                    icon = 'briefcase'
                elif salary_val > 0:
                    color = 'blue'
                    icon = 'info-sign'
                else:
                    color = 'green'
                    icon = 'question-sign'
            except:
                color = 'green'
                icon = 'question-sign'

            # --- 建立資訊卡 ---
            popup_html = f"""
            <div style="width:300px">
                <h4><b>{company}</b></h4>
                <h5><a href="{url}" target="_blank">{title}</a></h5>
                <hr>
                <p>💰 <b>月薪:</b> {salary}</p>
                <p>📍 <b>地點:</b> {location_str}</p>
                <p>🛠 <b>技能:</b> {skills}</p>
            </div>
            """
            
            folium.Marker(
                location=[lat, lon],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"{company} - {salary}",
                icon=folium.Icon(color=color, icon=icon)
            ).add_to(marker_cluster)
            
            print(f"   ✅ 成功標記: {company} @ {location_str}")
            success_count += 1
            
            time.sleep(1) # 禮貌性延遲
        else:
            print(f"   ⚠️ 找不到座標: {location_str} (可能地址格式不正確)")
            
    except Exception as e:
        print(f"   ❌ Geocoding 錯誤: {e}")

# ==========================================
# 3. 存檔
# ==========================================
output_html = "job_map.html"
m.save(output_html)

print("\n" + "="*40)
print(f"🎉 地圖製作完成！共標記了 {success_count} 個職缺")
print(f"🗺️ 請直接打開: {os.path.abspath(output_html)}")
print("="*40)
