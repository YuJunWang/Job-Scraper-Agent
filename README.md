# 🕵️‍♀️ Job Scraper Agent - 台灣職缺地圖爬蟲
**STILL BUILDING...**

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Playwright](https://img.shields.io/badge/Playwright-Async-green.svg)
![LangChain](https://img.shields.io/badge/LangChain-v0.1-orange.svg)

這是一個智慧型職缺爬蟲 Agent，專門針對 **104 人力銀行** 進行自動化資料搜集。
它結合了 **Playwright** (自動化瀏覽器) 與 **Qwen3-32b** 、 **Groq Llama-3 70B** (大型語言模型)，能將非結構化的職缺描述 (JD) 轉化為結構化的數據，並生成互動式地圖。

## ✨ 核心功能 (Key Features)

* **🛡️ 抗反爬蟲機制 (Anti-Scraping):** 使用 Playwright 模擬真人瀏覽行為，包含隨機延遲與自動翻頁。
* **🧠 AI 語意分析 (LLM Parsing):** 整合 LangChain + Groq API，精準萃取薪資範圍 (自動年薪換算) 與關鍵技能。
* **👀 動態視窗策略 (Adaptive Context):** 「守門員機制」，自動判斷 JD 資訊密度，動態切換省錢模式 (2.5k tokens) 或完整模式 (4k tokens)。
* **markdown 結構化清洗:** 使用 Markdownify 將 HTML 轉為 Markdown，提升 LLM 理解力並節省 Token。
* **🗺️ 地理資訊視覺化:** 自動將職缺地址轉換為經緯度，並依照薪資等級在地圖上繪製熱點。

## 🛠️ 安裝與使用 (Installation)

1.  **複製專案**
    ```bash
    git clone [https://github.com/your-username/Job-Scraper-Agent.git](https://github.com/YuJunWang/Job-Scraper-Agent.git)
    cd Job-Scraper-Agent
    ```

2.  **安裝依賴套件**
    ```bash
    pip install -r requirements.txt
    playwright install chromium
    ```

3.  **設定環境變數**
    請建立 `.env` 檔案，並填入你的 Groq API Key：
    ```text
    GROQ_API_KEY=gsk_xxxxxxxxxxxx
    ```

4.  **執行爬蟲 Agent**
    ```bash
    python agent_job_scraper.py 
    ##預設Data Scientist, 爬取10頁, 每頁取8筆
    ```

5.  **生成地圖**
    ```bash
    python job_mapper.py
    ```
    執行後將產生 `job_map.html`，請用瀏覽器開啟。

## 📂 專案結構
```text
Job Scraper Agent
├── agent_job_scraper.py  # 核心爬蟲 (Playwright + LangChain)
├── job_mapper.py         # 地圖生成器 (Folium)
├── data/                 # 存放爬取的 CSV 數據
├── .env                  # API Key (請勿上傳)
├── .gitignore            # Git 忽略清單
└── requirements.txt      # 套件清單
```
## 👤 作者 (Author)
**王譽鈞 (YuJunWang)**

* Data Engineer / Data Scientist / AI-Augmented Developer 

* [GitHub Profile](https://github.com/YuJunWang)