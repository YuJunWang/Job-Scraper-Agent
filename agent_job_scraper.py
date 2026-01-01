import os
import sys
import asyncio
import pandas as pd
import random
import time
import re
import unicodedata
from datetime import datetime
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from playwright.async_api import async_playwright
from markdownify import markdownify as md

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from typing import List

# 0. 設定
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

project_root = os.getcwd()
DATA_FOLDER = os.path.join(project_root, "data")
if not os.path.exists(DATA_FOLDER): os.makedirs(DATA_FOLDER)

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# 1. Schema 定義
class JobInfo(BaseModel):
    salary_avg: int = Field(..., description="Monthly TWD integer. Annual/12. Range=Avg. 40k+=40000. Hidden=0.")
    skills: List[str] = Field(..., description="Tech skills (Python, SQL, AWS, etc).")
    experience: int = Field(0, description="Min years exp.")
    location: str = Field(..., description="TW District (台北市信義區). NO English.")
    summary: str = Field(..., description="Trad-Chinese summary (Max 30 words).")

# qwen/qwen3-32b
# llama-3.3-70b-versatile
llm = ChatGroq(
    temperature=0.1,
    model_name="qwen/qwen3-32b",
    api_key=GROQ_API_KEY,
)
structured_llm = llm.with_structured_output(JobInfo)

# 2. 資料品質檢測 (守門員)
def check_content_quality(text):
    score = 0
    missing = []
    
    # 檢查薪資
    salary_patterns = [r'\d+k', r'\d+萬', r'年薪', r'月薪', r'待遇', r'面議', r'\d{4,}元']
    has_salary = any(re.search(p, text, re.IGNORECASE) for p in salary_patterns)
    if has_salary: score += 3
    else: missing.append("No Salary")

    # 檢查英文密度 (技能)
    english_words = len(re.findall(r'[a-zA-Z]{2,}', text))
    if english_words > 10: score += 2
    else: missing.append("Low English")
        
    # 檢查長度
    if len(text) > 300: score += 1
    else: missing.append("Too Short")

    return score, missing

def clean_html_to_markdown(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    for tag in soup(["script", "style", "nav", "footer", "iframe", "noscript", "meta", "link", "button"]):
        tag.decompose()

    main = soup.find('div', class_='job-description') or soup.body
    html_str = str(main) if main else str(soup)

    md_text = md(html_str, heading_style="ATX", strip=['a', 'img', 'table', 'span', 'div'])
    full_text = md_text # 保留完整備份
    
    cut_keywords = ["### 福利", "## 福利", "福利制度", "員工福利"]
    for kw in cut_keywords:
        if kw in md_text:
            md_text = md_text.split(kw)[0]
            break
            
    md_text = re.sub(r'\n\s*\n', '\n', md_text)
    return md_text.strip(), full_text.strip()

def analyze_job_with_langchain(clean_md, full_md):
    # 🟢 預設：省錢模式 (2500字)
    candidate_text = clean_md[:2500]
    parse_mode = "Short (2.5k)"
    
    # 品質檢測
    quality_score, missing_reasons = check_content_quality(candidate_text)
    
    final_text = candidate_text
    
    # 🔴 決策：如果分數低，切換到完整模式
    if quality_score < 3:
        print(f"      ⚠️ 資訊不足 ({', '.join(missing_reasons)}) -> 切換至 Full Mode 🔄")
        final_text = full_md[:4000] # 擴充到 4000 字
        parse_mode = "Full (4k)"
    else:
        print(f"      ✨ 品質優良 (Score:{quality_score}) -> Short Mode ✅")

    system_prompt = "You are an expert HR Recruiter. Extract structured data."
    human_prompt = f"Job Content:\n{final_text}"
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", human_prompt),
    ])
    
    chain = prompt | structured_llm
    
    try:
        res = chain.invoke({})
        try: data = res.model_dump()
        except: data = res.dict()
        
        data['quality_score'] = quality_score
        data['parse_mode'] = parse_mode
        return data
        
    except Exception as e:
        if "429" in str(e):
            print("      ⏳ Rate Limit, sleeping...")
            time.sleep(10)
        return {
            "salary_avg":0, "skills":[], "location":"Unknown", "summary":"Error",
            "quality_score": 0, "parse_mode": "Error"
        }

# 3. 爬蟲主程式
async def run_scraper(keyword, pages, limit):
    print(f"🌍 Scout Agent v11.1 (驗證強化版) 啟動！")
    
    # ✅ 檔名修正：符合使用者要求的 map_data 格式
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    csv_filename = f"jobs_{keyword.replace(' ', '_')}_map_data_{timestamp}.csv"
    csv_path = os.path.join(DATA_FOLDER, csv_filename)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=["--disable-blink-features=AutomationControlled"])
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        
        for cur_page in range(1, pages + 1):
            page_results = []
            print(f"\n📄 [Page {cur_page}]")
            page = await context.new_page()
            try:
                await page.goto(f"https://www.104.com.tw/jobs/search/?keyword={keyword}&jobsource=index_2018&page={cur_page}&mode=s")
                if cur_page == 1: input("\n✋ 按 Enter 繼續: >> ")
                else: await page.wait_for_timeout(random.randint(2000, 4000))

                links = await page.locator("a").all()
                valid_links = []
                seen = set()
                for link in links:
                    href = await link.get_attribute("href")
                    if href and "/job/" in href and "/job/ad/" not in href:
                        url = href.split("?")[0]
                        if url not in seen:
                            if not url.startswith("http"): url = "https:" + url if url.startswith("//") else "https://www.104.com.tw" + url
                            valid_links.append(url)
                            seen.add(url)

                print(f"   -> 發現 {len(valid_links)} 筆")
                
                count = 0
                for href in valid_links:
                    if count >= limit: break
                    print(f"   ({count+1}/{limit}) Analyzing...")
                    
                    try:
                        await asyncio.sleep(random.uniform(2, 4))
                        np = await context.new_page()
                        await np.goto(href)
                        try: await np.wait_for_selector("h1", timeout=3000)
                        except: pass

                        raw = await np.content()
                        clean_md, full_md = clean_html_to_markdown(raw)
                        
                        data = analyze_job_with_langchain(clean_md, full_md)
                        
                        # ✅ 公司名稱修正
                        title = await np.title()
                        company_name = "Unknown"
                        if "｜" in title:
                            company_name = title.split("｜")[1].strip()
                        
                        item = {
                            "title": title,
                            "company": company_name,
                            "url": href,
                            "page": cur_page,
                            **data
                        }
                        page_results.append(item)
                        # 印出模式，方便即時監控
                        print(f"      📍 {data['location']} | 💰 {data['salary_avg']} | 📊 {data['parse_mode']}")
                        
                        await np.close()
                        count += 1
                    except Exception as e:
                        print(f"      ⚠️ Error: {e}")
                        if 'np' in locals(): await np.close()
                
                await page.close()
                if page_results:
                    df = pd.DataFrame(page_results)
                    hdr = not os.path.exists(csv_path)
                    df.to_csv(csv_path, index=False, mode='a', header=hdr, encoding="utf-8-sig")
                    print(f"💾 Saved: {csv_filename}")
                    
            except Exception as e:
                print(f"❌ Page Error: {e}")
                await page.close()

        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_scraper("Data Scientist", 10, 8))
