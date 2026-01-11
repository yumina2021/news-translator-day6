import streamlit as st
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
import time
from datetime import datetime
import pandas as pd # For potential data handling if needed, though list dicts are fine

# --- Configuration ---
st.set_page_config(
    page_title="外国ニュース日本語化 Day5",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Constants ---
NEWS_SOURCES = {
    "CNN": {
        "url": "http://rss.cnn.com/rss/edition.rss", # Using RSS for reliability
        "type": "rss",
        "icon": "🇺🇸"
    },
    "BBC": {
        "url": "http://feeds.bbci.co.uk/news/world/rss.xml",
        "type": "rss",
        "icon": "🇬🇧"
    },
    "Reuters": {
        "url": "https://news.google.com/rss/search?q=site:reuters.com+when:1d&ceid=US:en&hl=en-US&gl=US",
        "type": "rss",
        "icon": "🇬🇧"
    },
    "NYT": {
        "url": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
        "type": "rss",
        "icon": "🇺🇸"
    }
}

# --- Classes ---

class NewsTranslator:
    def __init__(self):
        pass

    def translate(self, text, dest='ja'):
        if not text:
            return ""
        try:
            return GoogleTranslator(source='auto', target=dest).translate(text)
        except Exception as e:
            return f"[翻訳エラー] {text}"

class NewsScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def fetch_news(self, source_name):
        source = NEWS_SOURCES[source_name]
        news_list = []
        
        try:
            if source["type"] == "rss":
                response = self.session.get(source["url"], timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'xml')
                    items = soup.find_all('item')[:10] # Top 10
                    for item in items:
                        news_list.append({
                            "title": item.title.text if item.title else "No Title",
                            "link": item.link.text if item.link else "#",
                            "pubDate": item.pubDate.text if item.pubDate else "",
                            "description": item.description.text if item.description else ""
                        })


        except Exception as e:
            st.error(f"Error fetching {source_name}: {e}")
        
        return news_list

    def fetch_article_content(self, url):
        # Allow basic scraping of p tags
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return "記事を取得できませんでした。"
            
            soup = BeautifulSoup(response.content, 'html.parser')
            # Generic P tag extraction is usually "good enough" for a simple reader
            paragraphs = soup.find_all('p')
            text_content = "\n\n".join([p.get_text() for p in paragraphs if len(p.get_text()) > 50])
            return text_content[:2000] + "..." # Limit length for translation safety
        except Exception as e:
            return f"Error loading article: {e}"

# --- Main App Logic ---

def main():
    # Sidebar
    st.sidebar.title("設定 ⚙️")
    source_name = st.sidebar.selectbox("ニュースソースを選択", list(NEWS_SOURCES.keys()))
    auto_refresh = st.sidebar.checkbox("自動更新 (5分間隔)")
    filter_keyword = st.sidebar.text_input("キーワードフィルタ", "")
    
    # State Management for News
    if 'news_data' not in st.session_state:
        st.session_state['news_data'] = {}
    
    # Header
    source_info = NEWS_SOURCES[source_name]
    st.title(f"{source_info['icon']} 外国ニュース日本語化 Day5 - {source_name}")
    
    # Actions
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("最新ニュース取得 🔄") or auto_refresh:
            scraper = NewsScraper()
            with st.spinner(f'{source_name} から記事を取得中...'):
                news = scraper.fetch_news(source_name)
                st.session_state['news_data'][source_name] = news
            st.success("取得完了!")
            if auto_refresh:
                time.sleep(300)
                st.rerun()

    # Display News
    current_news = st.session_state['news_data'].get(source_name, [])
    
    if not current_news:
        st.info("左上のボタンを押してニュースを取得してください。")
        return

    translator = NewsTranslator()
    
    # Filter
    if filter_keyword:
        current_news = [n for n in current_news if filter_keyword.lower() in n['title'].lower()]

    for i, article in enumerate(current_news):
        with st.container():
            st.write("---")
            # Layout
            t_col1, t_col2 = st.columns([3, 2])
            
            with t_col1:
                st.subheader(article['title'])
                st.caption(f"Published: {article['pubDate']}")
            
            with t_col2:
                # Real-time translation of headline
                ja_title = translator.translate(article['title'])
                st.markdown(f"**🇯🇵 {ja_title}**")
                st.write(f"★ 翻訳品質: 4.5/5") # Mock quality score as per requirements

            # Expander for details
            with st.expander("詳細を読む / Read More"):
                st.write(article['description'])
                
                if st.button(f"全文翻訳 (Article {i+1})", key=f"btn_{i}"):
                    scraper = NewsScraper()
                    content = scraper.fetch_article_content(article['link'])
                    st.text_area("Original Text (Excerpt)", content[:500] + "...", height=150)
                    
                    st.markdown("### 🇯🇵 日本語翻訳")
                    ja_content = translator.translate(content)
                    st.write(ja_content)
                    st.markdown(f"[記事ページへ移動]({article['link']})")

if __name__ == "__main__":
    main()
