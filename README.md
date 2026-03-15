# 세시봉 (Cce Si Bong)

> 50~70대 액티브 시니어를 위한 AI 콘텐츠 큐레이션 서비스

## Overview

세시봉은 네이버 블로그, 유튜브 등에서 트렌드 데이터를 수집·분석하여 액티브 시니어에게 맞춤형 매거진 콘텐츠를 제공하는 Flask 웹 애플리케이션입니다.

### 주요 기능

- **트렌드 크롤링 & 분석** — 네이버 블로그 / 유튜브 데이터를 주간 단위로 수집, 키워드 추출
- **AI 매거진 생성** — 분석된 데이터 기반 3개월 단위 매거진 제작 (Upstage Solar LLM 활용)
- **키워드 시각화** — WordCloud, 키워드 트렌드 차트 제공
- **이미지 갤러리** — 콘텐츠 이미지 업로드 및 관리
- **RAG 기반 챗봇** — 여행 준비 등 주제별 AI 상담

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Flask · Python |
| AI/LLM | Upstage Solar (LangChain) |
| Data | BeautifulSoup4 · Pandas · WordCloud · Matplotlib |
| Frontend | Jinja2 Templates · CSS |

## Project Structure

```
├── run.py                  # App entry point
├── requirements.txt        # Dependencies
├── App-guide.txt           # Service guide document
├── app/
│   ├── __init__.py         # Flask app factory
│   ├── routes.py           # All routes & business logic
│   ├── data/
│   │   ├── keyword_data/   # Extracted keyword JSON files
│   │   ├── auxiliary/      # Stopwords, synonym dictionary
│   │   ├── LLM_Rag_data/   # RAG reference documents
│   │   └── *.json          # Article data (travel, health, entertainment)
│   ├── templates/          # Jinja2 HTML templates
│   └── static/             # CSS, JS, images
```

## Getting Started

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up environment variables
cp .env.example .env
# Edit .env and add your SOLAR_API_KEY

# 3. Run the app
python run.py
```

App runs at `http://localhost:5000`

## Environment Variables

| Variable | Description |
|----------|-------------|
| `SOLAR_API_KEY` | Upstage Solar API key for LLM features |

## Status

Work in Progress
