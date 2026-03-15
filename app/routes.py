def load_auxiliary_data(
        stopword_file='app/data/auxiliary/stopword.txt',
        synonym_file='app/data/auxiliary/synonym_dictionary.json'):
    """Load stopwords and synonym dictionary from specified files."""
    # Load custom stopwords
    with open(stopword_file, 'r', encoding='utf-8') as file:
        custom_stopwords = set(line.strip() for line in file.readlines())

    # Load synonym dictionary
    with open(synonym_file, 'r', encoding='utf-8') as file:
        synonym_dict = json.load(file)

    return custom_stopwords, synonym_dict


import os
import json
import random
import pandas as pd
import re
import ast

from itertools import chain
from collections import Counter
from flask import Flask, request, redirect, url_for, render_template, jsonify, send_from_directory
from dotenv import load_dotenv
from langchain_upstage import ChatUpstage
from langchain_core.messages import HumanMessage, SystemMessage
from werkzeug.utils import secure_filename

# Load stopwords and synonyms
stopwords, synonyms = load_auxiliary_data()

# Keyword 추출 Json 파일 루트 디렉토리 경로 설정
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = 'C:/Cessibong_Flask_App/app/data/keyword_data'
CONSOLIDATED_KEYWORD_DATA = os.path.join(DATA_DIR, 'consolidated_keyword_data.json')
TOPIC_KEYWORD_DATA = os.path.join(DATA_DIR, 'topic_keyword_data.json')
RELATED_KEYWORD_DATA = os.path.join(DATA_DIR, 'related_keyword.json')

# Upstage Chat Bot 연결을 위한 설정
load_dotenv()
SOLAR_API_KEY = os.getenv("SOLAR_API_KEY")
chat = ChatUpstage(upstage_api_key=SOLAR_API_KEY)

# 이미지 갤러리 경로 설정
GALLERY_FOLDER = "C:/Cessibong_Flask_App/app/static/img/gallery"
STATIC_FOLDER = "C:/Cessibong_Flask_App/app/static"
similar_keywords = {
    '연수': '어학연수',
    '어학': '어학연수',
    '트레킹': '트레킹',
    '등산': '트레킹',
    '하이킹': '트레킹',
    '한국': '국내',
    '관광': '단체여행',
    '패키지': '단체여행',
    '투어': '단체여행',
    '자유여행': '배낭여행',
    '자유 여행': '배낭여행',
    '배낭 여행': '배낭여행',
    '호텔': '숙소',
    '술관': '미술',
    '코스': '여행코스',
    '프공': '골프공',
    '리핀': '필리핀',
    '프장': '골프장',
    '그램': '프로그램',
    '어트': '리조트',
    '라운': '라운드',
    '쿠오': '쿠오레',
    '언스': '웰니스',
    '서비': '서비스',
    '버지': '골프버지',
    '스트': '스트레칭',
    '트레': '트레킹',
    '레칭': '스트레칭'
}


# JSON file을 불러오는 함수
def load_articles(filepath):
    with open(filepath, 'r', encoding='utf-8') as file:
        return json.load(file)


# JSON 파일 불러오기 함수 정의
def load_json(filepath):
    with open(filepath, 'r', encoding='utf-8') as file:
        return json.load(file)


def load_keyword_data(file_path, year_quarter=None, section=None, keyword=None):
    # JSON 파일 열기 및 데이터 로드
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if year_quarter and section:
        return data.get(year_quarter, {}).get(section, [])
    if keyword:
        return data.get(keyword, [])
    return data


def save_article_to_json(category, article_data):
    file_path = f'app/data/articles_{category}.json'
    with open(file_path, 'r+', encoding='utf-8') as file:
        articles = json.load(file)
        articles.append(article_data)
        file.seek(0)
        json.dump(articles, file, indent=4, ensure_ascii=False)


# 연관어 분석 및 추출
def extract_top_keywords(texts, n_keywords=10):
    vectorizer = CountVectorizer(max_features=n_keywords)
    matrix = vectorizer.fit_transform(texts)
    return vectorizer.get_feature_names_out()


def fetch_graph_keywords(keywords, year_quarter):
    """Generate data for the related search graph."""
    total_mentions = sum(100 - i for i in range(5)) * len(keywords)
    return {
        keyword: [
            {"related_keyword": f"{keyword}_related_{i + 1}",
             "count": 100 - i,
             "percentage": (100 - i) / total_mentions * 100}
            for i in range(5)
        ]
        for keyword in keywords
    }


# RAG 데이터 로드 함수
def load_rag_data(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()


# RAG 데이터에서 관련 정보 검색 함수
def search_rag_data(topic, rag_data):
    # 간단한 키워드 검색
    lines = rag_data.splitlines()
    return '\n'.join(line for line in lines if topic.lower() in line.lower())


# 전체 키워드에 대한 인사이트 생성 함수
def generate_insights_overall(keyword_data):
    total_mentions = sum(item[1] for item in keyword_data)
    top_keywords = sorted(keyword_data, key=lambda item: item[1], reverse=True)[:30]
    top_keywords_str = [f"{item[0]} ({item[1]}, {(item[1] / total_mentions) * 100:.2f}%)" for item in top_keywords]

    messages = [
        SystemMessage(content=(
            "당신은 시니어 라이프스타일을 파악하는 트렌드 분석가 입니다. "
            "블로그와 유튜브에서 50-70대 시니어의 취미생활, 여가활동, 건강관리, 패션트렌드 등에 대한 "
            "키워드 추출을 통한 분석 결과를 바탕으로 트렌드를 인사이트를 한국어로 제공해 주세요. "
            "전체 키워드에서 가장 많이 나온 단어가 무엇인지, 그 단어의 중요성에 대해 설명해 주세요. "
            "연관 키워드는 총 30개입니다."
        )),
        HumanMessage(content=f"다음은 전체 키워드 리스트입니다:\n{', '.join(top_keywords_str)}")
    ]

    try:
        response = chat.invoke(messages)
        insights_text = response.content

        return {
            "insights": insights_text
        }
    except Exception as e:
        return {"error": str(e)}


# 토픽별 키워드에 대한 인사이트 생성 함수
def generate_insights_by_topic(topic, keyword_data):
    top_keywords = sorted(keyword_data, key=lambda item: item[1], reverse=True)[:10]
    top_keywords_str = [item[0] for item in top_keywords]

    messages = [
        SystemMessage(content=(
            "당신은 시니어 라이프스타일을 파악하는 트렌드 분석가 입니다. "
            "블로그와 유튜브에서 50-70대 시니어의 취미생활, 여가활동, 건강관리, 패션트렌드 등에 대한 "
            "키워드 추출을 통한 분석 결과를 바탕으로 트렌드를 인사이트를 한국어로 제공해 주세요. "
            "연관 키워드는 총 10개이며 이를 주제별 그룹핑하여 insight를 3가지 제공해 주세요."
        )),
        HumanMessage(content=f"다음은 {topic}에 대한 상위 10개 키워드 리스트입니다:\n{', '.join(top_keywords_str)}")
    ]

    try:
        response = chat.invoke(messages)
        insights_text = response.content

        return {
            "insights": insights_text
        }
    except Exception as e:
        return {"error": str(e)}


# 특정 키워드에 대한 연관어 인사이트 생성 함수
def generate_insights_by_keyword(keyword, related_words):
    related_words_str = [word[0] for word in related_words]  # 수정된 부분

    messages = [
        SystemMessage(content=(
            "당신은 시니어 라이프스타일을 파악하는 트렌드 분석가 입니다. "
            "블로그와 유튜브에서 50-70대 시니어의 취미생활, 여가활동, 건강관리, 패션트렌드 등에 대한 "
            "키워드 추출을 통한 분석 결과를 바탕으로 트렌드를 인사이트를 한국어로 제공해 주세요. "
            "연관 키워드는 총 20개이며 이를 주제별 그룹핑하여 insight를 3가지 제공해 주세요."
        )),
        HumanMessage(
            content=f"다음 연관 키워드 리스트를 바탕으로 '{keyword}'에 대한 트렌드 인사이트를 3가지 제공해 주세요:\n{', '.join(related_words_str)}")
    ]

    try:
        response = chat.invoke(messages)
        insights_text = response.content

        return {
            "insights": insights_text
        }
    except Exception as e:
        return {"error": str(e)}


# 여기서 부터는 키워드 추출 함수 #

def replace_similar_keywords(keyword, similar_keywords):
    return similar_keywords.get(keyword, keyword)


def clean_text(text):
    """
    텍스트에서 특수 문자를 제거하고, 여러 공백을 하나의 공백으로 변환
    """
    text = re.sub(r"[^\w\s]", "", text)  # 특수 문자 제거
    text = re.sub(r"\s+", " ", text)  # 여러 공백을 하나의 공백으로 변환
    return text.strip()


def extract_ngrams(cleaned_list, n):
    """
    주어진 텍스트 리스트에서 n-gram을 추출
    """
    ngrams = zip(*[cleaned_list[i:] for i in range(n)])
    return [' '.join(ngram).replace(' ', '') for ngram in ngrams]  # 단어 내부의 공백 제거


def get_top_ngrams(df, stopwords, top_n=30):
    """
    데이터프레임에서 상위 n개의 1, 2-gram 키워드를 추출
    """
    all_1grams = list(chain.from_iterable(df['title_content_clean']))
    all_2grams = list(chain.from_iterable(df['title_content_clean'].apply(lambda x: extract_ngrams(x, 2))))

    all_ngrams = all_1grams + all_2grams

    # 특수 문자, 한 글자 키워드, 불용어 제거 및 유사어 대체
    filtered_ngrams = [replace_similar_keywords(ngram, similar_keywords) for ngram in all_ngrams if
                       len(ngram) > 1 and re.match(r'^[\w]+$', ngram) and ngram not in stopwords]

    keyword_counts = Counter(filtered_ngrams)

    return keyword_counts.most_common(top_n)


# 1 전체에서 키워드 추출

def analyze_all_keywords():
    """
    CSV 파일에서 데이터를 불러와 상위 30개의 1, 2-gram 키워드를 추출하고
    그 결과를 JSON 파일로 저장하는 함수
    """
    # CSV 파일 불러오기
    load_path = 'C:\\Cessibong_Flask_App\\app\\data\\raw_data\\rawdata_12gram.csv'
    try:
        df = pd.read_csv(load_path, encoding='utf-8', low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(load_path, encoding='cp949', low_memory=False)

    # 텍스트 클리닝 적용
    df['title_content_clean'] = df['title_content_clean'].apply(lambda x: clean_text(str(x)).split())

    # 불용어 파일 불러오기 및 처리
    stopword_file_path = 'C:\\Cessibong_Flask_App\\app\\data\\auxiliary\\stopword.txt'
    with open(stopword_file_path, 'r', encoding='utf-8') as file:
        stopwords = set(line.strip() for line in file.readlines())

    # top 30개의 1, 2-gram 키워드 추출
    top_ngrams = get_top_ngrams(df, stopwords, top_n=30)

    # 결과를 JSON 파일로 저장
    save_path = 'C:\\Cessibong_Flask_App\\app\\data\\keyword_data\\consolidated_keyword_data.json'
    with open(save_path, 'w', encoding='utf-8') as f:
        json.dump(top_ngrams, f, ensure_ascii=False, indent=4)


# 2 토픽별 키워드 추출 (년도, 기간별)


def analyze_keywords_by_topic_and_period():
    """
    CSV 파일에서 데이터를 불러와서 여행, 취미, 건강 키워드를 년도별, 분기별로 분석하고
    그 결과를 JSON 파일로 저장하는 함수
    """
    load_path = 'C:/Cessibong_Flask_App/app/data/raw_data/rawdata_12gram.csv'
    try:
        df = pd.read_csv(load_path, encoding='utf-8', low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(load_path, encoding='cp949', low_memory=False)

    # 데이터 타입 변환
    df['year'] = df['year'].astype(int).astype(str)
    df['month'] = df['month'].astype(int)

    # 불용어 파일 불러오기 및 처리
    stopword_file_path = 'C:/Cessibong_Flask_App/app/data/auxiliary/stopword_여행.txt'
    with open(stopword_file_path, 'r', encoding='utf-8') as file:
        stopwords = set(line.strip() for line in file.readlines())

    topics = ['여행', '취미', '건강']
    periods = {
        '1Q': [1, 2, 3],
        '2Q': [4, 5, 6],
        '3Q': [7, 8, 9],
        '4Q': [10, 11, 12]
    }

    results = {}
    top_n = 30  # 상위 n개의 키워드 수

    for year in ['2023', '2024']:
        results[year] = {}
        for period, months in periods.items():
            results[year][period] = {}
            for topic in topics:
                # 특정 토픽, 년도, 분기에 해당하는 데이터 필터링
                df_topic = df[(df['topic'] == topic) & (df['year'] == year) & (df['month'].isin(months))].copy()

                if not df_topic.empty:
                    # 상위 30개의 키워드 추출
                    keywords = get_top_ngrams(df_topic, stopwords, top_n=top_n)

                    # 유사어 대체
                    keywords = [(replace_similar_keywords(keyword, similar_keywords), count) for keyword, count in
                                keywords]

                    # 다시 빈도 수 재계산
                    keyword_counts = Counter()
                    for keyword, count in keywords:
                        keyword_counts[keyword] += count
                    keywords = keyword_counts.most_common(top_n)

                else:
                    keywords = []

                results[year][period][topic] = keywords

    # 결과를 하나의 JSON 파일로 저장
    save_path = 'C:/Cessibong_Flask_App/app/data/keyword_data/topic_keyword_data.json'
    with open(save_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=4)


# 3. 연관어 추출 함수


# 연관어 분석 함수
def analyze_related_words(df, keyword, stopwords, similar_keywords, n=20):
    # NaN 값을 빈 리스트로 대체하고 리스트 형태가 아닌 값을 변환
    df['cleaned_1-gram'] = df['cleaned_1-gram'].fillna('[]').apply(
        lambda x: x if isinstance(x, list) else ast.literal_eval(str(x)))
    df['cleaned_2-gram'] = df['cleaned_2-gram'].fillna('[]').apply(
        lambda x: x if isinstance(x, list) else ast.literal_eval(str(x)))

    filtered_1gram = df[df['cleaned_1-gram'].apply(lambda x: keyword in x)]
    filtered_2gram = df[df['cleaned_2-gram'].apply(lambda x: any(keyword in gram for gram in x))]

    related_words_1gram = [word for sublist in filtered_1gram['cleaned_1-gram'] for word in sublist if word != keyword]
    related_words_2gram = [word for sublist in filtered_2gram['cleaned_2-gram'] for word in sublist if
                           keyword not in word]

    filtered_related_words_1gram = []
    for word in related_words_1gram:
        word_lower = word.lower()
        if word_lower not in stopwords:
            filtered_related_words_1gram.append(replace_similar_keywords(word_lower, similar_keywords))

    filtered_related_words_2gram = []
    for phrase in related_words_2gram:
        words = phrase.lower().split()
        if not any(word in stopwords for word in words):
            filtered_related_words_2gram.append(replace_similar_keywords(phrase.lower(), similar_keywords))

    counter_1gram = Counter(filtered_related_words_1gram)
    counter_2gram = Counter(filtered_related_words_2gram)

    combined_counter = counter_1gram + counter_2gram

    top_related_words = combined_counter.most_common(n)

    return top_related_words


# 키워드에 대한 연관어 추출 예시
def analyze_keyword_relations():
    load_path = 'C:/Cessibong_Flask_App/app/data/raw_data/rawdata_12gram.csv'
    try:
        df = pd.read_csv(load_path, encoding='utf-8', low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(load_path, encoding='cp949', low_memory=False)

    stopword_file_path = 'C:/Cessibong_Flask_App/app/data/auxiliary/stopword_여행.txt'
    with open(stopword_file_path, 'r', encoding='utf-8') as file:
        stopwords = set(line.strip() for line in file.readlines())

    similar_keywords = {
        '연수': '어학연수',
        '어학': '어학연수',
        '트레킹': '트레킹',
        '등산': '트레킹',
        '하이킹': '트레킹',
        '한국': '국내',
        '관광': '단체여행',
        '패키지': '단체여행',
        '투어': '단체여행',
        '자유여행': '배낭여행',
        '자유 여행': '배낭여행',
        '배낭 여행': '배낭여행',
        '호텔': '숙소',
        '술관': '미술관',
        '코스': '여행코스',
        '프공': '골프공',
        '리핀': '필리핀',
        '프장': '골프장',
        '그램': '프로그램',
        '어트': '리조트',
        '라운': '라운드',
        '쿠오': '쿠오레',
        '언스': '웰니스',
        '서비': '서비스',
        '버지': '골프버지',
        '스트': '스트레칭',
        '레칭': '스트레칭'
    }

    keywords_to_analyze = [
        "가족", "강사", "건강", "결혼", "경기", "골프", "골프공", "골프버지", "골프장", "공간", "공원",
        "공항", "관리", "관절", "교육", "국내", "근육", "나무", "나이", "남자", "남편", "뉴스", "느낌",
        "다리", "다이", "단체여행", "단풍", "당뇨", "대구", "대회", "댄스", "데이", "도시", "도움",
        "동작", "라르", "라운드", "라인", "랜드", "레스", "레슨", "레이", "로그", "르고", "리아",
        "리조트", "매일", "머니", "머님", "머리", "명소", "모공", "모델", "모습", "무릎", "문제",
        "미술", "미술관", "바지", "박수", "방문", "방법", "배낭여행", "버스", "벚꽃", "보시", "보호", "부산",
        "분양", "빌라", "사랑", "사업", "상도", "상태", "샤프", "서비스", "서울", "세계", "소거",
        "소리", "수술", "숙소", "스윙", "스타", "스트레칭", "스페", "시설", "시작", "신축", "아들",
        "아버", "아주", "얘기", "어르", "어학연수", "언니", "얼굴", "여자", "여행코스", "연습",
        "영상", "영어", "예방", "예약", "오늘", "오름", "요가", "요즘", "우승", "운동", "운영",
        "움말", "웰니스", "위치", "은퇴", "음소", "음식", "음악", "이버", "이터", "일본", "입장",
        "자리", "자유", "자전", "재활", "전거", "전문", "제주", "제품", "주간", "주름", "주차",
        "준비", "중년", "지도", "지방", "진짜", "차량", "챔피", "처음", "체조", "체험", "축제",
        "취미", "치매", "친구", "카데", "컬러", "쿠오레", "퀴즈", "크림", "타일", "테스", "트레",
        "프로", "프로그램", "프트", "피부", "필드", "필라", "필리", "필리핀", "하남", "하루",
        "하체", "할머", "할아", "할인", "해상", "해외", "행사", "혈압", "호암", "화장", "활동",
        "회원", "효과", "후쿠"
    ]
    result = {}

    for keyword in keywords_to_analyze:
        top_related_words = analyze_related_words(df, keyword, stopwords, similar_keywords, n=20)
        result[keyword] = top_related_words

    # 결과를 JSON 파일로 저장
    output_path = 'C:/Cessibong_Flask_App/app/data/keyword_data/related_keyword.json'
    with open(output_path, 'w', encoding='utf-8') as json_file:
        json.dump(result, json_file, ensure_ascii=False, indent=4)


# 수동으로 전체 키워드 분석 함수 실행
# analyze_all_keywords()

# 수동으로 토픽별 키워드 분석 함수 실행
# analyze_keywords_by_topic_and_period()

# 수동으로 연관어 분석 실행
# # analyze_keyword_relations()

def load_top_articles(category, top_n=4):
    article_file_path = f'app/data/articles_{category}.json'
    with open(article_file_path, 'r', encoding='utf-8') as file:
        articles = json.load(file)[:top_n]  # Return top n articles
    return articles


def generate_article_content(subtopic, rag_data):
    relevant_info = search_rag_data(subtopic, rag_data)
    messages = [
        SystemMessage(content=(
            "당신은 시니어 라이프스타일 매거진의 기자입니다. "
            "50-70대 독자들에게 새로운 취미생활, 여가활동, 건강관리, 패션트렌드 등에 대한 "
            "유익한 정보와 영감을 주는 기사를 한국어로 작성해 주세요. "
            "어조는 상냥하고 친근한 톤으로 50-70대 독자들이 공감할 수 있게 써주세요."
        )),
        HumanMessage(content=f"다음 정보를 바탕으로 '{subtopic}'에 대한 기사를 한국어로 작성해 주세요:\n{relevant_info}")
    ]

    try:
        response = chat.invoke(messages)
        main_content = response.content.replace("\n", "<br>")

        subtopics = main_content.split('<br><br>')[:3]  # 첫 3개의 소제목 추출
        subarticles = []

        for subtopic in subtopics:
            sub_response = chat.invoke([
                HumanMessage(content=f"Please write a detailed section for this subtopic: {subtopic}")
            ])
            subarticles.append({
                "subtopic": subtopic,
                "content": sub_response.content.replace("\n", "<br>")
            })

        return {
            "content": main_content,
            "subarticles": subarticles
        }
    except Exception as e:
        return {"error": str(e)}


def generate_next_id(category):
    category_file_path = f'app/data/articles_{category}.json'
    if os.path.exists(category_file_path):
        with open(category_file_path, 'r', encoding='utf-8') as file:
            articles = json.load(file)
            if articles:
                return max(article['id'] for article in articles) + 1
    return 1


def remove_html_tags(text):
    """HTML 태그를 제거하는 함수"""
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text)


def style_text(text, tag='p'):
    """Apply style to text"""
    styles = {
        'h1': 'font-size: 24px; margin-bottom: 20px;',
        'h2': 'font-size: 18px; margin-bottom: 15px;',
        'p': 'font-size: 14px; line-height: 1.6;'
    }
    return f'<{tag} style="{styles.get(tag, "")}">{text}</{tag}>'


def init_app_routes(app):
    @app.route('/')
    def index():
        """메인 페이지를 렌더링합니다."""
        health_articles = load_articles('app/data/articles_health.json')
        travel_articles = load_articles('app/data/articles_travel.json')
        entertainment_articles = load_articles('app/data/articles_entertainment.json')

        # JSON 파일에서 데이터 읽기
        with open('app/data/keyword_data/topic_keyword_data.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 2024년 1분기 데이터 가져오기
        travel_keywords = data['2024']['1Q']['여행'][:5]
        hobby_keywords = data['2024']['1Q']['취미'][:5]
        health_keywords = data['2024']['1Q']['건강'][:5]

        # 이미지 갤러리 (예시 데이터)
        top_images = ["health1.jpg", "entertainment1.jpg", "travel1.jpg"]

        return render_template(
            'index.html',
            health=health_articles,
            travel=travel_articles,
            entertainment=entertainment_articles,
            travel_keywords=travel_keywords,
            hobby_keywords=hobby_keywords,
            health_keywords=health_keywords,
            top_images=top_images
        )

    @app.route('/<category>/<int:id>')
    def article(category, id):
        return f"Article {id} from {category}"

    @app.route('/trend_test')
    def trend_test():
        return redirect(url_for('trend_test_section', section='travel', year='2024', quarter='1Q', keyword='배낭여행'))

    @app.route('/trend_test_section', methods=['GET'])
    def trend_test_section():
        section_map = {
            'travel': '여행',
            'health': '건강',
            'entertainment': '취미'
        }

        year = request.args.get('year', '2024')
        quarter = request.args.get('quarter', '1Q')
        section_english = request.args.get('category', 'travel')
        section_korean = section_map.get(section_english, section_english)
        keyword = request.args.get('keyword', '')

        # Load consolidated keyword data and calculate total mentions
        consolidated_data = load_keyword_data(
            'C:\\Cessibong_Flask_App\\app\\data\\keyword_data\\consolidated_keyword_data.json')
        insights_overall = generate_insights_overall(consolidated_data)
        total_mentions = sum(item[1] for item in consolidated_data)

        # Load topic data for the specified year, quarter, and section
        topic_data = load_keyword_data('C:\\Cessibong_Flask_App\\app\\data\\keyword_data\\topic_keyword_data.json').get(
            year, {}).get(quarter, {}).get(section_korean, [])

        insights_by_topic = generate_insights_by_topic(section_korean, topic_data)

        # Calculate total mentions for the top 10 keywords
        top_10_data = topic_data[:10]
        top_10_total_mentions = sum(item[1] for item in top_10_data)

        # Create a new list with recalculated percentages
        top_10_with_percentages = []
        for item in top_10_data:
            percentage = (item[1] / top_10_total_mentions) * 100
            top_10_with_percentages.append([item[0], item[1], percentage])

        # Load related keyword data for the specified keyword
        related_data = []
        insights_by_keyword = {}
        if keyword:
            related_data = load_keyword_data('C:\\Cessibong_Flask_App\\app\\data\\keyword_data\\related_keyword.json',
                                             keyword=keyword)
            insights_by_keyword = generate_insights_by_keyword(keyword, related_data)

        # Load top articles for the specified section
        articles = load_top_articles(section_english)

        # Read lda_visualization.html content
        lda_html_path = os.path.join(app.root_path, 'templates', 'lda_visualization.html')
        with open(lda_html_path, 'r', encoding='utf-8') as f:
            lda_html = f.read()

        return render_template(
            'trend_test.html',
            section=section_korean,
            year=year,
            quarter=quarter,
            keyword=keyword,
            keyword_data=consolidated_data,  # 전체 키워드 데이터 전달
            topic_data=topic_data,  # 토픽별 데이터 전달
            top_10_data=top_10_with_percentages,
            insights_overall=insights_overall,
            insights_by_topic=insights_by_topic,
            related_keywords=related_data,
            insights_by_keyword=insights_by_keyword,
            articles=articles,
            section_english=section_english,
            total_mentions=total_mentions,  # 전달된 전체 언급 건수
            lda_html=lda_html  # LDA HTML content 전달
        )

    @app.route('/articles/<category>', methods=['GET'])
    def get_articles(category):
        articles = load_top_articles(category)
        return jsonify(articles)

    @app.route('/travel')
    def travel():
        articles = load_articles('app/data/articles_travel.json')
        if not articles:
            abort(404)

        featured_article = articles[0]
        related_articles = {i: article for i, article in enumerate(articles[1:], start=1)}

        return render_template('travel.html', featured_article=featured_article, related_articles=related_articles)

    @app.route('/travel/<int:article_id>')
    def travel_detail(article_id):
        json_path = os.path.join(app.root_path, 'data', 'articles_travel.json')
        articles = load_articles(json_path)
        if not articles or article_id < 1 or article_id > len(articles):
            abort(404)

        current_article = articles[article_id - 1]  # article_id는 1부터 시작하므로 인덱스는 0부터 시작
        previous_article = articles[article_id - 2] if article_id > 1 else None
        next_article = articles[article_id] if article_id < len(articles) else None

        return render_template('travel_detail.html', article=current_article, previous_article=previous_article,
                               next_article=next_article)

    @app.route('/health')
    def health():
        articles = load_articles('app/data/articles_health.json')
        if not articles:
            abort(404)

        featured_article = articles[0]
        related_articles = {i: article for i, article in enumerate(articles[1:], start=1)}

        return render_template('health.html', featured_article=featured_article, related_articles=related_articles)

    @app.route('/health/<int:article_id>')
    def health_detail(article_id):
        articles = load_articles('app/data/articles_health.json')
        if not articles or article_id < 1 or article_id > len(articles):
            abort(404)

        current_article = articles[article_id - 1]  # article_id는 1부터 시작하므로 인덱스는 0부터 시작
        previous_article = articles[article_id - 2] if article_id > 1 else None
        next_article = articles[article_id] if article_id < len(articles) else None

        return render_template('health_detail.html', article=current_article, previous_article=previous_article,
                               next_article=next_article)

    @app.route('/entertainment')
    def entertainment():
        articles = load_articles('app/data/articles_entertainment.json')
        if not articles:
            abort(404)

        featured_article = articles[0]
        related_articles = {i: article for i, article in enumerate(articles[1:], start=1)}

        return render_template('entertainment.html', featured_article=featured_article,
                               related_articles=related_articles)

    @app.route('/entertainment/<int:article_id>')
    def entertainment_detail(article_id):
        articles = load_articles('app/data/articles_entertainment.json')
        if not articles or article_id < 1 or article_id > len(articles):
            abort(404)

        current_article = articles[article_id - 1]  # article_id는 1부터 시작하므로 인덱스는 0부터 시작
        previous_article = articles[article_id - 2] if article_id > 1 else None
        next_article = articles[article_id] if article_id < len(articles) else None

        return render_template('entertainment_detail.html', article=current_article,
                               previous_article=previous_article,
                               next_article=next_article)

    conversation = [
        {'role': 'assistant', 'content': "Hello, I'm 쎄시 BOT. How can I help you today?"}
    ]

    def generate_response(message):
        messages = [
            SystemMessage(content="You are a helpful assistant."),
            HumanMessage(content=message)
        ]
        try:
            response = chat.invoke(messages)
            return response.content
        except Exception as e:
            return f"Error: {str(e)}"

    @app.route('/chatbot', methods=['POST'])
    def chatbot():
        user_message = request.form['message']

        chat = ChatUpstage(upstage_api_key=SOLAR_API_KEY)

        # Update the prompt to include concert information and booking link
        concert_info = """
        If the user asks about July trot concerts, provide the information in the following format:
        '2024년 7월 트로트 콘서트 소식은 다음과 같습니다:

        1. 나훈아 '2024 고마웠습니다-라스트 콘서트(LAST CONCERT)'
        - 장소 : 전주실내체육관
        - 일시 : 2024/07/06

        2. <미스트롯3> 전국투어 콘서트
        - 장소 : KBS창원홀
        - 일시 : 2024/07/06

        3. 2024 현역가왕 전국투어 콘서트
        - 장소 : 고양체육관
        - 일시 : 2024/07/06

        4. 진성 30주년 기념 콘서트 <진성 빅쇼>
        - 장소 : 고양아람누리 아람극장
        - 일시 : 2024/07/06

        5. 트롯걸즈재팬 1st 미니 콘서트 "The Beginning"
        - 장소 : 무신사 개러지
        - 일시 : 2024/07/13

        6. <미스트롯3> 전국투어 콘서트
        - 장소 : 김대중컨벤션센터 다목적홀
        - 일시 : 2024/07/13

        7. 2024 현역가왕 전국투어 콘서트
        - 장소 : 유관순체육관
        - 일시 : 2024/07/13

        8. 2024 이찬원 콘서트 '찬가(燦歌)'
        - 장소 : 안동 실내체육관
        - 일시 : 2024/07/13

        9. 2024 빅3 "행복한만남" <강진, 김용임, 진성>
        - 장소 : 광주예술의전당 대극장
        - 일시 : 2024/07/20

        10. 2024 현역가왕 전국투어 콘서트
        - 장소 : 울산전시컨벤션센터
        - 일시 : 2024/07/27
        '

        If the user asks to book a ticket for Na Hoon-a's concert, provide the following link:
        'You can book tickets for Na Hoon-a's concert here: [Na Hoon-a Concert Booking](http://ticket.yes24.com/Perf/49277)'
        """

        messages = [
            SystemMessage(content="You are a helpful assistant. Serve in html and reflect the spacing " + concert_info),
            HumanMessage(content=user_message)
        ]
        response = chat.invoke(messages)

        return jsonify({'response': response.content})

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    RAG_FILE_PATH = os.path.join(BASE_DIR, 'data', 'LLM_Rag_data', 'rag_travel_preparation.txt')

    try:
        rag_data = load_rag_data(RAG_FILE_PATH)
    except FileNotFoundError as e:
        print(e)
        rag_data = ""

    def remove_html_tags(text):
        clean = re.compile('<.*?>')
        return re.sub(clean, '', text)

    @app.route('/ai-article', methods=['GET', 'POST'])
    def ai_article():
        if request.method == 'POST':
            title = request.form.get('title', 'Default Title')
            summary = request.form.get('summary', 'Default Summary')
            content = request.form.get('content', 'Default Content')

            return render_template('ai_article.html', title=title, summary=summary, content=content,
                                   message="Article saved successfully!")
        else:
            return render_template('ai_article.html', title="", summary="", content="")

    @app.route('/generate-article-content', methods=['POST'])
    def generate_article_content_route():
        try:
            data = request.get_json()
            subtopic = data['subtopic']
            content = generate_article_content(subtopic, "")
            return jsonify(content)
        except Exception as e:
            return jsonify({"error": str(e)})

    @app.route('/upload-image', methods=['POST'])
    def upload_image():
        if 'image' not in request.files:
            return jsonify({"error": "No image part"})
        file = request.files['image']
        if file.filename == '':
            return jsonify({"error": "No selected file"})
        if file:
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            return jsonify({"message": f"Image uploaded successfully: {filename}"})
        return jsonify({"error": "Image upload failed"})

    @app.route('/save-article', methods=['POST'])
    def save_article():
        data = request.form
        title = data['title']
        summary = data['summary']
        category = data['category']
        content = remove_html_tags(data['content'])
        subarticles = json.loads(data['subarticles'])
        image_file = request.files.get('image')

        if image_file:
            image_filename = secure_filename(image_file.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], image_filename)
            image_file.save(image_path)
        else:
            image_filename = 'default.jpg'

        article = {
            "id": generate_next_id(category),
            "title": title,
            "summary": summary,
            "category": category,
            "content": content,
            "image": f"img/{image_filename}",
            "subarticles": []
        }

        for subarticle in subarticles:
            subarticle['content'] = remove_html_tags(subarticle['content'])
            subimage_filename = 'default.jpg'
            subimage_key = subarticle.get('image')

            if subimage_key and subimage_key in request.files:
                subimage_file = request.files[subimage_key]
                if subimage_file:
                    subimage_filename = secure_filename(subimage_file.filename)
                    subimage_path = os.path.join(app.config['UPLOAD_FOLDER'], subimage_filename)
                    subimage_file.save(subimage_path)

            subarticle['image'] = f"img/{subimage_filename}"
            article['subarticles'].append(subarticle)

        category_file_path = f'app/data/articles_{category}.json'
        os.makedirs(os.path.dirname(category_file_path), exist_ok=True)

        if not os.path.exists(category_file_path):
            with open(category_file_path, 'w', encoding='utf-8') as file:
                json.dump([], file, ensure_ascii=False)

        with open(category_file_path, 'r+', encoding='utf-8') as file:
            articles = json.load(file)
            articles.append(article)
            file.seek(0)
            json.dump(articles, file, indent=4, ensure_ascii=False)

        return jsonify({"message": "Article saved successfully!"})

    @app.route('/image_gallery')
    def image_gallery():
        image_files = os.listdir(GALLERY_FOLDER)
        image_names = [os.path.splitext(file)[0] for file in image_files]

        captions = {
            'paris': '파리',
            'rome': '로마',
            'newyork': '뉴욕',
        }

        cities = ['London', 'Berlin', 'Tokyo', 'Sydney', 'Moscow']
        image_sizes = [(name, (random.choice([1, 1, 1, 2, 1, 1, 1]), captions.get(name, random.choice(cities)))) for
                       name in image_names]

        rows = [image_sizes[i:i + 3] for i in range(0, len(image_sizes), 3)]

        return render_template('image_gallery.html', rows=rows, image_folder=GALLERY_FOLDER)

    @app.route('/gallery_image/<filename>')
    def gallery_image(filename):
        return send_from_directory(GALLERY_FOLDER, filename)

    @app.route('/lda_visualization')
    def lda_visualization():
        html_file_path = os.path.join(os.path.dirname(__file__), 'templates', 'lda_visualization.html')
        if os.path.exists(html_file_path):
            with open(html_file_path, 'r', encoding='utf-8') as f:
                lda_html = f.read()
            return render_template('lda_visualization.html', lda_html=lda_html)
        else:
            return "HTML file not found", 404
