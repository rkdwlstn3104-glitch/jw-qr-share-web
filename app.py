import html
import json
import os
import re
import sqlite3
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from flask import Flask, jsonify, request, send_from_directory
import requests
from bible_books import ALIAS_TO_BOOK
from jworg_map import JWORG_URL_MAP

app = Flask(__name__)

DATA_DIR = os.environ.get("DATA_DIR", ".")
DB_PATH = os.path.join(DATA_DIR, "jw_items.db")

DEFAULT_ITEMS = [
    {
        "id": "builtin-military-th",
        "topic": "여호와의 증인은 왜 군대에 가지 않나요?",
        "lang": "태국어",
        "lang_code": "th",
        "source_title": "여호와의 증인이 전쟁에 참여하지 않는 이유는 무엇입니까? (공식 FAQ)",
        "summary": "1. 하느님께 순종 (이사야 2:4 — 칼을 쳐서 보습을 만들고 다시는 전쟁을 배우지 않음)\n2. 예수께 순종과 정치적 중립 (마태 26:52, 요한 17:16 — 무기를 들지 않고 정부 권위는 존중)\n3. 국제적 형제애와 이웃 사랑 (요한 13:34-35)\n4. 초기 그리스도인들의 본을 따름",
        "article_url": "https://wol.jw.org/th/wol/d/r113/lp-si/502013257",
        "article_title": "ทำไมพยานพระยะโฮวาไม่เข้าร่วมในสงคราม?",
        "video_url": "",
        "video_title": "",
        "created_at": "2026-12-11"
    },
    {
        "id": "builtin-hope-th",
        "topic": "미래에 대한 희망",
        "lang": "태국어",
        "lang_code": "th",
        "source_title": "행복한 삶을 영원히 누리십시오! 02과 · 성경은 미래에 대한 희망을 줍니다",
        "summary": "1. 하느님은 우리에게 밝은 '미래와 희망'을 약속하십니다 (예레미야 29:11, 12)\n2. 죽음·슬픔·질병·전쟁·불공정이 없는 낙원이 된 땅에서 영원히 살게 됩니다 (계시록 21:4, 시편 37:11, 29)\n3. 성경을 조사해 보면 이 약속이 믿을 만하며 지금도 힘이 됩니다 (로마 12:12)",
        "article_url": "https://www.jw.org/th/%E0%B8%AB%E0%B9%89%E0%B8%AD%E0%B8%87%E0%B8%AA%E0%B8%A1%E0%B8%B8%E0%B8%94/%E0%B8%AB%E0%B8%99%E0%B8%B1%E0%B8%87%E0%B8%AA%E0%B8%B7%E0%B8%AD/%E0%B8%A1%E0%B8%B5%E0%B8%8A%E0%B8%B5%E0%B8%A7%E0%B8%B4%E0%B8%95%E0%B8%A1%E0%B8%B5%E0%B8%84%E0%B8%A7%E0%B8%B2%E0%B8%A1%E0%B8%AA%E0%B8%B8%E0%B8%82%E0%B8%95%E0%B8%A5%E0%B8%AD%E0%B8%94%E0%B9%84%E0%B8%9B/%E0%B8%AA%E0%B9%88%E0%B8%A7%E0%B8%99-1/%E0%B8%9A%E0%B8%97-02/",
        "article_title": "คัมภีร์ไบเบิลช่วยให้มีความหวัง (บท 02)",
        "video_url": "",
        "video_title": "",
        "created_at": "2026-12-11"
    },
    {
        "id": "builtin-suffering-tl",
        "topic": "왜 세상에 고통이 있나요?",
        "lang": "필리핀어",
        "lang_code": "tl",
        "source_title": "하느님은 왜 고난을 허용하십니까?",
        "summary": "1. 하느님은 고통의 원인이 아니시며 사랑의 하느님이십니다 (야고보 1:13, 요한 첫째 4:8)\n2. 고통의 배후에는 이 세상의 통치자 사탄 마귀가 있습니다 (요한 8:44, 12:31)\n3. 아무도 멸망하지 않고 회개에 이르도록 인내하고 계십니다 (베드로 후서 3:9)\n4. 곧 하느님의 왕국이 모든 눈물과 고통을 없애실 것입니다 (계시록 21:3, 4)",
        "article_url": "https://www.jw.org/tl/library/magasin/wp20121101/bakit-hinahayaan-ng-diyos-pagdurusa/",
        "article_title": "Bakit Hinahayaan ng Diyos ang Pagdurusa?",
        "video_url": "https://www.jw.org/tl/library/video/Magandang-Balita-Mula-sa-Diyos-Video/video-bakit-pagdurusa/",
        "video_title": "Bakit Hinahayaan ng Diyos ang Pagdurusa? (동영상)",
        "created_at": "2026-12-11"
    },
    {
        "id": "builtin-suffering-chs",
        "topic": "왜 세상에 고통이 있나요?",
        "lang": "중국어(간체)",
        "lang_code": "zh-hans",
        "source_title": "하느님에게서 온 좋은 소식 08과 · 하느님은 왜 악과 고난을 허용하십니까?",
        "summary": "1. 악과 고난은 사탄의 거짓말과 반역에서 시작됐습니다 (창세기 3:1-6, 요한 14:30)\n2. 하느님은 사랑으로 순종할 수 있도록 자유 의지를 주셨습니다 (신명기 32:4-5)\n3. 6천 년의 역사는 인간 스스로의 통치로 문제를 해결할 수 없음을 보여 줍니다 (예레미야 10:23, 다니엘 2:44)\n4. 하느님은 인내하시며 우리가 지상 낙원을 선택하길 바라십니다 (요한 3:16)",
        "article_url": "https://www.jw.org/cmn-hans/%E5%A4%9A%E5%AA%92%E4%BD%93%E5%9B%BE%E4%B9%A6%E9%A6%86/%E4%B9%A6%E7%B1%8D/%E6%9D%A5%E8%87%AA%E4%B8%8A%E5%B8%9D%E7%9A%84%E5%A5%BD%E6%B6%88%E6%81%AF/%E4%B8%8A%E5%B8%9D%E4%B8%BA%E4%BB%80%E4%B9%88%E5%AE%B9%E8%AE%B8%E7%BD%AA%E6%81%B6%E5%92%8C%E8%8B%A6%E9%9A%BE%E5%AD%98%E5%9C%A8/",
        "article_title": "上帝为什么容许罪恶和苦难存在？",
        "video_url": "https://www.jw.org/cmn-hans/%E5%A4%9A%E5%AA%92%E4%BD%93%E5%9B%BE%E4%B9%A6%E9%A6%86/%E5%BD%B1%E7%89%87/%E6%9D%A5%E8%87%AA%E4%B8%8A%E5%B8%9D%E7%9A%84%E5%A5%BD%E6%B6%88%E6%81%AF%E7%B3%BB%E5%88%97%E5%BD%B1%E7%89%87/%E4%B8%BA%E4%BB%80%E4%B9%88%E5%AE%B9%E8%AE%B8%E8%8B%A6%E9%9A%BE%E7%9F%AD%E7%89%87/",
        "video_title": "上帝为什么容许苦难存在？ (동영상)",
        "created_at": "2026-12-11"
    },
    {
        "id": "builtin-study-ko",
        "topic": "성서 연구 신청",
        "lang": "한국어",
        "lang_code": "ko",
        "source_title": "일대일 맞춤형 무료 성경 공부 신청",
        "summary": "• 교재 「행복한 삶을 영원히 누리십시오!」와 성경책까지 전 과정 무료로 제공됩니다.\n• 직접 만나거나 화상 통화·전화 등 원하는 시간과 방법으로 진행할 수 있습니다.\n• 부담 없이 원할 때 언제든 중단할 수 있습니다.",
        "article_url": "https://www.jw.org/open?wtlocale=KO&docid=502012232",
        "article_title": "성경 공부 신청 양식",
        "video_url": "https://www.jw.org/ko/%EC%97%AC%ED%98%B8%EC%99%80%EC%9D%98-%EC%A6%9D%EC%9D%B8/%EB%B0%A9%EB%AC%B8-%EC%8B%A0%EC%B2%AD%ED%95%98%EA%B8%B0/%EB%8F%99%EC%98%81%EC%83%81-%EC%84%B1%EA%B2%BD-%EA%B3%B5%EB%B6%80/",
        "video_title": "성경 공부는 어떻게 진행됩니까? (동영상)",
        "created_at": "2026-12-11"
    }
]

LANG_CONFIG = {
    "ko": {"label": "한국어", "wtlocale": "KO", "wol": "https://wol.jw.org/ko/wol/s/r8/lp-ko", "doc_prefix": "https://wol.jw.org/ko/wol/d/r8/lp-ko/"},
    "en": {"label": "영어", "wtlocale": "E", "wol": "https://wol.jw.org/en/wol/s/r1/lp-e", "doc_prefix": "https://wol.jw.org/en/wol/d/r1/lp-e/"},
    "zh-hans": {"label": "중국어(간체)", "wtlocale": "CHS", "wol": "https://wol.jw.org/cmn-Hans/wol/s/r23/lp-chs", "doc_prefix": "https://wol.jw.org/cmn-Hans/wol/d/r23/lp-chs/"},
    "zh-hant": {"label": "중국어(번체)", "wtlocale": "CH", "wol": "https://wol.jw.org/cmn-Hant/wol/s/r24/lp-ch-rb", "doc_prefix": "https://wol.jw.org/cmn-Hant/wol/d/r24/lp-ch-rb/"},
    "ja": {"label": "일본어", "wtlocale": "J", "wol": "https://wol.jw.org/ja/wol/s/r7/lp-j", "doc_prefix": "https://wol.jw.org/ja/wol/d/r7/lp-j/"},
    "th": {"label": "태국어", "wtlocale": "SI", "wol": "https://wol.jw.org/th/wol/s/r113/lp-si", "doc_prefix": "https://wol.jw.org/th/wol/d/r113/lp-si/"},
    "tl": {"label": "필리핀어", "wtlocale": "TG", "wol": "https://wol.jw.org/tl/wol/s/r27/lp-tg", "doc_prefix": "https://wol.jw.org/tl/wol/d/r27/lp-tg/"},
    "vi": {"label": "베트남어", "wtlocale": "VT", "wol": "https://wol.jw.org/vi/wol/s/r47/lp-vt", "doc_prefix": "https://wol.jw.org/vi/wol/d/r47/lp-vt/"},
    "ru": {"label": "러시아어", "wtlocale": "U", "wol": "https://wol.jw.org/ru/wol/s/r2/lp-u", "doc_prefix": "https://wol.jw.org/ru/wol/d/r2/lp-u/"},
    "id": {"label": "인도네시아어", "wtlocale": "IN", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=IN&docid="},
    "mn": {"label": "몽골어", "wtlocale": "KHA", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=KHA&docid="},
    "my": {"label": "미얀마어", "wtlocale": "BU", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=BU&docid="},
    "km": {"label": "캄보디아어", "wtlocale": "CB", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=CB&docid="},
    "ne": {"label": "네팔어", "wtlocale": "NP", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=NP&docid="},
    "si": {"label": "신할리즈어", "wtlocale": "SN", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=SN&docid="},
    "ta": {"label": "타밀어", "wtlocale": "TL", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=TL&docid="},
    "uz": {"label": "우즈베크어", "wtlocale": "UZ", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=UZ&docid="},
    "kk": {"label": "카자흐어", "wtlocale": "AZ", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=AZ&docid="},
    "ky": {"label": "키르기스어", "wtlocale": "KZ", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=KZ&docid="},
    "hi": {"label": "힌디어", "wtlocale": "HI", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=HI&docid="},
    "bn": {"label": "벵골어", "wtlocale": "BE", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=BE&docid="},
    "ur": {"label": "우르두어", "wtlocale": "UD", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=UD&docid="},
    "pa": {"label": "펀자브어", "wtlocale": "PJ", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=PJ&docid="},
    "ms": {"label": "말레이어", "wtlocale": "ML", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=ML&docid="},
    "ceb": {"label": "세부아노어", "wtlocale": "CV", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=CV&docid="},
    "ar": {"label": "아랍어", "wtlocale": "A", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=A&docid="},
    "fa": {"label": "페르시아어", "wtlocale": "PR", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=PR&docid="},
    "es": {"label": "스페인어", "wtlocale": "S", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=S&docid="},
    "pt": {"label": "포르투갈어", "wtlocale": "T", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=T&docid="},
    "fr": {"label": "프랑스어", "wtlocale": "F", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=F&docid="},
    "de": {"label": "독일어", "wtlocale": "X", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=X&docid="},
    "it": {"label": "이탈리아어", "wtlocale": "I", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=I&docid="},
    "uk": {"label": "우크라이나어", "wtlocale": "K", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=K&docid="},
    "tr": {"label": "튀르키예어", "wtlocale": "TK", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=TK&docid="},
    "pl": {"label": "폴란드어", "wtlocale": "P", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=P&docid="},
    "nl": {"label": "네덜란드어", "wtlocale": "O", "wol": "", "doc_prefix": "https://www.jw.org/open?wtlocale=O&docid="},
}

MULTI_LANG_COUNTRIES = [
    ("우즈베키스탄", [("uz", "우즈베크어", "공식 언어"), ("ru", "러시아어", "통용 언어")]),
    ("카자흐스탄", [("kk", "카자흐어", "공식 언어"), ("ru", "러시아어", "공식 언어")]),
    ("키르기스스탄", [("ky", "키르기스어", "공식 언어"), ("ru", "러시아어", "공식 언어")]),
    ("스리랑카", [("si", "신할리즈어(싱할라어)", "주요 언어"), ("ta", "타밀어", "공식 언어"), ("en", "영어", "통용 언어")]),
    ("인도", [("hi", "힌디어", "공용어"), ("ta", "타밀어", "남부 언어"), ("en", "영어", "공용어")]),
    ("싱가포르", [("en", "영어", "공용어"), ("zh-hans", "중국어(간체)", "주요 언어"), ("ms", "말레이어", "공용어")]),
    ("말레이시아", [("ms", "말레이어", "공용어"), ("zh-hans", "중국어(간체)", "주요 언어"), ("en", "영어", "통용 언어")]),
    ("캐나다", [("en", "영어", "공용어"), ("fr", "프랑스어", "공용어")]),
    ("스위스", [("de", "독일어", "공용어"), ("fr", "프랑스어", "공용어"), ("it", "이탈리아어", "공용어")]),
]

BASIC_TOPIC_MAP = [
    (["군대", "병역", "전쟁", "입대"], "502013257", "pub-lffv_451_VIDEO", "여호와의 증인은 왜 군대에 가지 않나요?"),
    (["중립", "정치", "국기", "선거"], "1102021245", "pub-lffv_451_VIDEO", "중립을 유지한다는 것은 무엇을 의미합니까?"),
    (["수혈", "피"], "1102021239", "pub-lffv_391_VIDEO", "피에 대한 하느님의 견해"),
    (["축일", "명절", "생일", "크리스마스", "제사"], "1102021244", "pub-jwb_201711_9_VIDEO", "하느님께서는 모든 축일을 좋게 여기십니까?"),
    (["고통", "고난", "악", "재난"], "1102021226", "docid-502018850_1_VIDEO", "고통과 악이 왜 이렇게 많습니까?"),
    (["부활", "다시 살"], "1102021230", "pub-lffv_301_VIDEO", "죽은 사람은 다시 살 수 있습니까?"),
    (["죽음", "죽은", "영혼", "사후", "천당", "지옥"], "1102021229", "pub-lffv_291_VIDEO", "죽으면 어떻게 됩니까?"),
    (["왕국", "천국", "낙원"], "1102021231", "pub-lffv_311_VIDEO", "하느님의 왕국이란 무엇입니까?"),
    (["희망", "미래"], "1102021202", "pub-lffv_021_VIDEO", "성경은 희망을 줍니다"),
    (["성경", "성서"], "1102021201", "pub-lffv_011_VIDEO", "성경이 당신에게 어떻게 도움이 됩니까?"),
    (["하느님", "여호와", "창조주"], "1102021204", "pub-lffv_041_VIDEO", "하느님은 누구입니까?"),
    (["예수", "그리스도"], "1102021215", "pub-lffv_151_VIDEO", "예수는 누구입니까?"),
    (["기도"], "1102021209", "pub-lffv_091_VIDEO", "기도로 하느님과 가까워지십시오"),
    (["집회", "회중", "교회"], "1102021210", "pub-lffv_101_VIDEO", "회중 집회는 어떻게 유익합니까?"),
    (["가정", "결혼", "부부", "가족"], "1102021249", "pub-lffv_491_VIDEO", "행복한 가정을 이루려면 어떻게 해야 합니까?"),
]

# Ministry-focused key scriptures (book_num, chapter, verse, label_ko)
MINISTRY_VERSES_MAP = [
    (["사랑"], [(43, 3, 16, "요한복음 3:16"), (62, 4, 8, "요한 1서 4:8"), (46, 13, 4, "고린도 전서 13:4")]),
    (["하느님", "여호와", "이름"], [(19, 83, 18, "시편 83:18"), (2, 6, 3, "탈출기 6:3"), (45, 10, 13, "로마서 10:13")]),
    (["고통", "고난", "악", "재난"], [(59, 1, 13, "야고보서 1:13"), (66, 21, 4, "요한계시록 21:4"), (19, 37, 11, "시편 37:11")]),
    (["희망", "미래", "낙원", "땅"], [(24, 29, 11, "예레미야 29:11"), (19, 37, 29, "시편 37:29"), (66, 21, 4, "요한계시록 21:4")]),
    (["부활", "다시 살"], [(43, 5, 28, "요한복음 5:28"), (43, 11, 25, "요한복음 11:25"), (44, 24, 15, "사도행전 24:15")]),
    (["죽음", "죽은", "영혼", "사후", "천당", "지옥"], [(21, 9, 5, "전도서 9:5"), (19, 146, 4, "시편 146:4"), (43, 5, 28, "요한복음 5:28")]),
    (["왕국", "천국", "정부"], [(27, 2, 44, "다니엘 2:44"), (40, 6, 10, "마태복음 6:10"), (40, 24, 14, "마태복음 24:14")]),
    (["성경", "성서", "말씀"], [(55, 3, 16, "디모데 후서 3:16"), (19, 119, 105, "시편 119:105"), (23, 48, 17, "이사야 48:17")]),
    (["기도"], [(19, 65, 2, "시편 65:2"), (50, 4, 6, "빌립보서 4:6"), (62, 5, 14, "요한 1서 5:14")]),
    (["용기", "두려움", "걱정", "위로", "힘"], [(23, 41, 10, "이사야 41:10"), (50, 4, 13, "빌립보서 4:13"), (47, 1, 3, "고린도 후서 1:3")]),
    (["평화", "전쟁", "군대", "중립"], [(23, 2, 4, "이사야 2:4"), (19, 46, 9, "시편 46:9"), (43, 17, 16, "요한복음 17:16")]),
    (["가정", "결혼", "부부", "가족", "자녀"], [(49, 5, 33, "에베소서 5:33"), (51, 3, 13, "골로새서 3:13"), (20, 22, 6, "잠언 22:6")]),
    (["믿음", "구원"], [(58, 11, 1, "히브리서 11:1"), (45, 10, 9, "로마서 10:9"), (44, 4, 12, "사도행전 4:12")]),
    (["마지막", "말세", "징조"], [(55, 3, 1, "디모데 후서 3:1"), (40, 24, 7, "마태복음 24:7"), (40, 24, 14, "마태복음 24:14")]),
    (["피", "수혈"], [(1, 9, 4, "창세기 9:4"), (3, 17, 14, "레위기 17:14"), (44, 15, 29, "사도행전 15:29")]),
    (["축일", "명절", "생일", "우상"], [(47, 6, 17, "고린도 후서 6:17"), (49, 5, 10, "에베소서 5:10"), (62, 5, 21, "요한 1서 5:21")]),
    (["죄", "용서", "회개"], [(45, 5, 12, "로마서 5:12"), (44, 3, 19, "사도행전 3:19"), (19, 103, 12, "시편 103:12")]),
    (["예수", "그리스도"], [(43, 17, 3, "요한복음 17:3"), (40, 16, 16, "마태복음 16:16"), (43, 14, 6, "요한복음 14:6")]),
    (["전파", "봉사", "제자"], [(40, 24, 14, "마태복음 24:14"), (40, 28, 19, "마태복음 28:19"), (45, 10, 14, "로마서 10:14")]),
    (["행복", "기쁨"], [(40, 5, 3, "마태복음 5:3"), (19, 1, 1, "시편 1:1"), (44, 20, 35, "사도행전 20:35")]),
    (["창조", "창조주"], [(1, 1, 1, "창세기 1:1"), (66, 4, 11, "요한계시록 4:11"), (58, 3, 4, "히브리서 3:4")]),
]


def get_conn():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id TEXT PRIMARY KEY,
            topic TEXT NOT NULL,
            lang TEXT NOT NULL,
            lang_code TEXT NOT NULL,
            source_title TEXT DEFAULT '',
            summary TEXT DEFAULT '',
            article_url TEXT NOT NULL,
            article_title TEXT DEFAULT '',
            video_url TEXT DEFAULT '',
            video_title TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS meta (
            k TEXT PRIMARY KEY,
            v TEXT
        )
        """
    )
    conn.commit()
    return conn


def seed_defaults(conn):
    seeded = conn.execute("SELECT v FROM meta WHERE k = 'seeded'").fetchone()
    if not seeded:
        cur = conn.execute("SELECT COUNT(*) AS cnt FROM items")
        if cur.fetchone()["cnt"] == 0:
            for item in DEFAULT_ITEMS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO items
                    (id, topic, lang, lang_code, source_title, summary, article_url, article_title, video_url, video_title, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["id"],
                        item["topic"],
                        item["lang"],
                        item["lang_code"],
                        item["source_title"],
                        item["summary"],
                        item["article_url"],
                        item["article_title"],
                        item["video_url"],
                        item["video_title"],
                        item["created_at"],
                    ),
                )
        conn.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('seeded', '1')")
        conn.commit()
    jworg_migrated = conn.execute("SELECT v FROM meta WHERE k = 'jworg_urls_v2'").fetchone()
    if not jworg_migrated:
        rows = conn.execute("SELECT id, lang_code, article_url FROM items WHERE article_url LIKE '%wol.jw.org%'").fetchall()
        for row in rows:
            m = re.search(r"/(\d+)(?:[/?#]|$)", row["article_url"])
            if m:
                did = m.group(1)
                wt = LANG_CONFIG.get(row["lang_code"], {}).get("wtlocale", "KO")
                new_u = JWORG_URL_MAP.get((wt, did))
                if new_u:
                    conn.execute("UPDATE items SET article_url = ? WHERE id = ?", (new_u, row["id"]))
        conn.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('jworg_urls_v2', '1')")
        conn.commit()
    vid_migrated = conn.execute("SELECT v FROM meta WHERE k = 'video_urls_v1'").fetchone()
    if not vid_migrated:
        # Clear bogus homepage redirects like https://www.jw.org/en/ from video_url
        rows = conn.execute("SELECT id, video_url FROM items WHERE video_url != ''").fetchall()
        for row in rows:
            if _is_jworg_homepage(row["video_url"]):
                conn.execute("UPDATE items SET video_url = '', video_title = '' WHERE id = ?", (row["id"],))
        conn.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('video_urls_v1', '1')")
        conn.commit()
    vid_migrated2 = conn.execute("SELECT v FROM meta WHERE k = 'video_urls_v2'").fetchone()
    if not vid_migrated2:
        # Clear video_url when it mistakenly points to the same page as article_url
        rows = conn.execute("SELECT id, article_url, video_url FROM items WHERE video_url != ''").fetchall()
        for row in rows:
            if (row["video_url"] or "").rstrip("/") == (row["article_url"] or "").rstrip("/"):
                conn.execute("UPDATE items SET video_url = '', video_title = '' WHERE id = ?", (row["id"],))
        conn.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('video_urls_v2', '1')")
        conn.commit()


def list_all_items():
    conn = get_conn()
    try:
        seed_defaults(conn)
        rows = conn.execute(
            "SELECT id, topic, lang, lang_code, source_title, summary, article_url, article_title, video_url, video_title, created_at FROM items ORDER BY rowid DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.get("/api/load")
def load():
    return jsonify(items=list_all_items())


@app.post("/api/add")
def add_item():
    body = request.get_json(silent=True) or {}
    topic = (body.get("topic") or "").strip()
    lang_code = (body.get("lang_code") or "ko").strip()
    article_url = (body.get("article_url") or "").strip()
    video_url = (body.get("video_url") or "").strip()
    summary = (body.get("summary") or "").strip()
    article_title = (body.get("article_title") or "").strip()
    video_title = (body.get("video_title") or "").strip()

    if not topic:
        return jsonify(ok=False, error="주제를 입력해 주세요."), 400

    lang_info = LANG_CONFIG.get(lang_code, {"label": lang_code, "wtlocale": "KO"})
    lang_label = lang_info["label"]

    if not article_url:
        # Build official JW.org search or WOL link when URL is not manually specified
        q = urllib.parse.quote(topic)
        article_url = f"{lang_info.get('wol', 'https://wol.jw.org/ko/wol/s/r8/lp-ko')}?q={q}"
        if not article_title:
            article_title = f"{topic} ({lang_label} 검색)"

    # If article_url is provided without summary, try quick title fetch
    if article_url.startswith("https://") and not summary:
        try:
            resp = requests.get(
                article_url,
                timeout=4,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if resp.ok:
                m = re.search(r"<title[^>]*>(.*?)</title>", resp.text, re.IGNORECASE | re.DOTALL)
                if m:
                    clean_title = re.sub(r"\s+", " ", m.group(1)).strip()
                    if clean_title and not article_title:
                        article_title = clean_title.split("—")[0].strip()
        except Exception:
            pass

    if not summary:
        summary = f"'{topic}' 주제의 {lang_label} 공식 자료 링크입니다. 아래 QR 코드를 스캔하거나 링크를 열어 바로 공유해 보세요."

    item_id = f"custom-{abs(hash(topic + lang_code + article_url)) % 100000000}"
    conn = get_conn()
    try:
        seed_defaults(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO items
            (id, topic, lang, lang_code, source_title, summary, article_url, article_title, video_url, video_title, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'))
            """,
            (
                item_id,
                topic,
                lang_label,
                lang_code,
                article_title or topic,
                summary,
                article_url,
                article_title or topic,
                video_url,
                video_title or ("관련 동영상" if video_url else ""),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify(ok=True, items=list_all_items())


def _split_korean_sentences(text):
    # Protect scripture/parenthetical references so we don't split inside them
    # Split on sentence endings (. ? !) followed by space or end
    raw = re.split(r"(?<=[.?!])\s+", text.strip())
    sents = []
    for s in raw:
        s = s.strip()
        if not s:
            continue
        # Merge stray short parentheticals like "( 계시록 13:1 )" back to previous sentence
        if sents and (s.startswith("(") or len(s) < 12):
            sents[-1] = f"{sents[-1]} {s}"
        else:
            sents.append(s)
    return sents


def _pick_direct_answer_summary(paras, query_text):
    if not paras:
        return ""
    q_tokens = []
    for tk in re.findall(r"[가-힣a-zA-Z0-9]{2,}", query_text or ""):
        st = re.sub(r"(은|는|이|가|을|를|의|에|에서|으로|로|부터|까지|란|이란|왜|어떻게|무엇|누구|의미|뜻)$", "", tk)
        if len(st) >= 2:
            q_tokens.append(st)
        elif len(tk) >= 2:
            q_tokens.append(tk)

    # Expand intent keywords for better matching
    intent_hints = list(q_tokens)
    if any(k in (query_text or "") for k in ("언제", "년도", "연도", "대회")):
        intent_hints.extend(["1931년", "19", "대회", "채택"])
    if any(k in (query_text or "") for k in ("의미", "뜻", "무엇")):
        intent_hints.extend(["의미합니다", "상징합니다", "나타냅니다", "가리킵니다", "뜻합니다", "입니다"])

    candidates = []
    for p_idx, p_txt in enumerate(paras[:10]):
        for s_idx, sent in enumerate(_split_korean_sentences(p_txt)):
            if len(sent) < 18:
                continue
            # Skip pure examples, rhetorical intros, or lead-ins ("다음과 같습니다")
            if sent.startswith("예를 들어") or sent.endswith("좋아합니까?"):
                continue
            score = 0
            if any(m in sent for m in ("다음과 같은 이유", "다음과 같습니다", "다음과 같은 명령")):
                score -= 6
            # Direct answer / conclusion markers
            if any(m in sent for m in ("따라서", "그러므로", "즉,", "결국", "의미합니다", "상징합니다", "나타냅니다", "가리킵니다", "때문입니다", "기 때문입니다", "실패", "불완전")):
                score += 5
            if any(m in sent for m in ("입니다.", "습니다.", "됩니다.")):
                score += 1
            # First paragraph ("성경의 대답" / lead) gets a strong boost
            if p_idx == 0:
                score += 5
            elif p_idx <= 2:
                score += 1
            # Query keyword matches
            hits = sum(1 for qt in intent_hints if qt in sent)
            score += hits * 3
            # Prefer concise, complete sentences (35~140 chars)
            if 30 <= len(sent) <= 150:
                score += 2
            elif len(sent) > 200:
                score -= 2
            candidates.append((score, p_idx, s_idx, sent))

    if not candidates:
        return "\n".join(
            f"{idx}. {pt[:130]}{'...' if len(pt) > 130 else ''}"
            for idx, pt in enumerate(paras[:3], 1)
        )

    # 1st line: highest-scoring direct answer
    candidates.sort(key=lambda x: (-x[0], x[1], x[2]))
    best = candidates[0]
    chosen = [best]

    # 2nd & 3rd lines: complementary sentences in document order (avoid duplicate paragraph if possible)
    rest = [c for c in candidates if c[3] != best[3] and (c[1] != best[1] or c[2] != best[2])]
    rest.sort(key=lambda x: (-x[0], x[1], x[2]))
    for c in rest:
        if len(chosen) >= 3:
            break
        # Avoid picking two sentences from the exact same paragraph unless very few paragraphs exist
        if any(x[1] == c[1] for x in chosen) and len(paras) >= 3:
            continue
        chosen.append(c)

    # Keep the direct answer FIRST, then supporting points in reading order
    first_ans = chosen[0][3]
    supporting = sorted(chosen[1:], key=lambda x: (x[1], x[2]))
    lines = [first_ans] + [x[3] for x in supporting]

    formatted = []
    for idx, ln in enumerate(lines, 1):
        if len(ln) > 155:
            ln = ln[:152].rstrip() + "..."
        prefix = "핵심 답: " if idx == 1 else f"{idx}. "
        formatted.append(f"{'1. ' if idx == 1 else prefix}{ln}" if idx == 1 else f"{prefix}{ln}")
    # Use clean 1. 2. 3. numbering with direct answer first
    return "\n".join(f"{idx}. { (ln[:152].rstrip() + '...') if len(ln) > 155 else ln }" for idx, ln in enumerate(lines, 1))


def _parse_html_summary_and_video(html_text, fallback_topic, query_text=""):
    title = fallback_topic
    summary = ""
    video_lank = ""

    tm = re.search(r"<title>(.*?)</title>", html_text, re.DOTALL)
    if tm:
        t_clean = re.sub(r"\s+", " ", tm.group(1)).strip()
        t_clean = t_clean.split("|")[0].split("—")[0].split("&mdash;")[0].strip()
        if t_clean and "JW.ORG" not in t_clean.upper():
            title = t_clean

    art_m = re.search(r"<article[^>]*>(.*?)</article>", html_text, re.DOTALL)
    scope = art_m.group(1) if art_m else html_text

    # Extract clean body paragraphs first
    pid_paras = []
    other_paras = []
    for pm in re.finditer(r"<p([^>]*)>(.*?)</p>", scope, re.DOTALL):
        attrs, body = pm.group(1), pm.group(2)
        if "newsPublishDate" in attrs or "figcaption" in attrs or "contextTitle" in attrs or "desc" in attrs:
            continue
        pt = re.sub(r"<[^>]+>", " ", body)
        pt = re.sub(r"\s+", " ", pt).strip()
        if (
            len(pt) < 20
            or "워치타워" in pt
            or "개인정보" in pt
            or "쿠키" in pt
            or "자바스크립트" in pt
            or "죄송합니다" in pt
            or "불러오지 못했습니다" in pt
        ):
            continue
        pid_m = re.search(r'data-pid="(\d+)"', attrs)
        if pid_m:
            pid_paras.append((int(pid_m.group(1)), pt))
        else:
            other_paras.append(pt)
    if pid_paras:
        pid_paras.sort(key=lambda x: x[0])
        body_paras = [pt for _, pt in pid_paras]
    else:
        body_paras = other_paras

    headings = []
    for hm in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", scope, re.DOTALL):
        h_txt = re.sub(r"<[^>]+>", " ", hm)
        h_txt = re.sub(r"\s+", " ", h_txt).strip()
        if re.match(r"^[1-4]\.\s", h_txt):
            headings.append(h_txt)

    if headings:
        # For structured lessons (1..4 headings), put a direct answer line first if available, or keep headings
        summary = "\n".join(headings[:4])
    elif body_paras:
        summary = _pick_direct_answer_summary(body_paras, query_text or title)

    vm = re.search(r"lank=((?:pub|docid)-[a-zA-Z0-9_]+_VIDEO)", html_text)
    if vm:
        video_lank = vm.group(1)
    return title, summary, video_lank


def _extract_ko_summary_and_video(doc_id, fallback_topic, query_text=""):
    title = fallback_topic
    summary = ""
    video_lank = ""

    urls_to_try = [f"https://wol.jw.org/ko/wol/d/r8/lp-ko/{doc_id}"]
    mapped_ko = JWORG_URL_MAP.get(("KO", str(doc_id)))
    if mapped_ko:
        urls_to_try.append(mapped_ko)
    urls_to_try.append(f"https://www.jw.org/open?docid={doc_id}&prefer=lang&wtlocale=KO")

    for url in urls_to_try:
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=6, allow_redirects=True)
            if r.ok:
                t, s, v = _parse_html_summary_and_video(r.text, title, query_text=query_text)
                if t and title == fallback_topic:
                    title = t
                if v and not video_lank:
                    video_lank = v
                if s:
                    summary = s
                    break
        except Exception:
            pass
    return title, summary, video_lank


def _fetch_video_title(lank, wtlocale):
    try:
        r = requests.get(f"https://b.jw-cdn.org/apis/mediator/v1/media-items/{wtlocale}/{lank}", timeout=3)
        if r.ok:
            m = r.json().get("media", [{}])[0]
            t = (m.get("title") or "").strip()
            if t:
                return f"{t} (동영상)"
    except Exception:
        pass
    return "관련 동영상"


def _lookup_weekly_meeting_doc(query_text):
    """Resolve relative week queries ('이번 주', '다음 주', '지난 주') using KST ISO week on wol.jw.org."""
    q = (query_text or "").strip()
    offset = None
    if any(k in q for k in ("이번 주", "이번주", "금주")):
        offset = 0
    elif any(k in q for k in ("다음 주", "다음주", "내주")):
        offset = 1
    elif any(k in q for k in ("지난 주", "지난주", "전주")):
        offset = -1
    if offset is None:
        return "", ""

    meeting_kws = ("생활", "봉사", "집회", "계획표", "교재", "파수대", "연구", "주중", "주말", "낭독", "보물", "주간")
    # Even if user just types "이번 주" or "다음 주" alone, treat as weekly meeting schedule
    stripped = re.sub(r"(이번\s*주|금주|다음\s*주|내주|지난\s*주|전주|은|는|이|가|의|에|대해|알려줘|\?)", "", q).strip()
    if stripped and not any(mk in q for mk in meeting_kws):
        return "", ""

    kst = timezone(timedelta(hours=9))
    target_dt = datetime.now(kst) + timedelta(weeks=offset)
    iso = target_dt.isocalendar()
    url = f"https://wol.jw.org/ko/wol/meetings/r8/lp-ko/{iso.year}/{iso.week}"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=6, allow_redirects=True)
        if not r.ok:
            return "", ""
        links = re.findall(r'href="/ko/wol/d/r8/lp-ko/(\d+)"[^>]*>(.*?)</a>', r.text, re.DOTALL)
        if not links:
            return "", ""
        want_wt = any(k in q for k in ("파수대", "주말", "일요일", "연구")) and not any(k in q for k in ("생활", "봉사", "계획표", "주중"))
        mwb_doc = ("", "")
        wt_doc = ("", "")
        for did, raw_txt in links:
            clean_t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw_txt)).strip()
            if "파수대" in clean_t and not wt_doc[0]:
                wt_doc = (did, clean_t)
            elif not mwb_doc[0]:
                mwb_doc = (did, clean_t)
        if want_wt and wt_doc[0]:
            return wt_doc
        if mwb_doc[0]:
            return mwb_doc
        return wt_doc
    except Exception:
        return "", ""


def _doc_category_label(did):
    s = str(did or "")
    if s.startswith("1102021"):
        return "기초 성경 교재"
    if s.startswith("5020"):
        return "공식 FAQ · 안내"
    if s.startswith("7020"):
        return "뉴스 · 역사"
    if s.startswith("11020"):
        return "성경 출판물"
    return "공식 자료"


def _jworg_search_candidates(query, wtlocale="KO", limit=3):
    """Search directly on www.jw.org and return up to `limit` ranked article candidates."""
    try:
        tok_r = requests.get(
            "https://b.jw-cdn.org/tokens/jworg.jwt",
            headers={"User-Agent": "Mozilla/5.0", "Origin": "https://www.jw.org"},
            timeout=5,
        )
        if not tok_r.ok:
            return []
        tok = tok_r.text.strip()
        sr = requests.get(
            f"https://b.jw-cdn.org/apis/search/results/{wtlocale}/all",
            params={"q": query},
            headers={"User-Agent": "Mozilla/5.0", "Authorization": f"Bearer {tok}"},
            timeout=6,
        )
        if not sr.ok:
            return []
        data = sr.json()

        def _score(did, title_txt, rank_idx):
            raw_tokens = re.findall(r"[가-힣a-zA-Z0-9]{2,}", query)
            q_tokens = []
            for tk in raw_tokens:
                stripped = re.sub(r"(은|는|이|가|을|를|의|에|에서|으로|로|부터|까지|란|이란|왜|어떻게|무엇|누구)$", "", tk)
                if len(stripped) >= 2:
                    q_tokens.append(stripped)
                elif len(tk) >= 2:
                    q_tokens.append(tk)
            t_norm = title_txt.replace(" ", "")
            hits = sum(1 for qt in q_tokens if qt in t_norm)
            if did.startswith("1102021"):
                tier = 0
            elif did.startswith("5020"):
                tier = 1
            elif did.startswith("110201"):
                tier = 2
            elif did.startswith("11020"):
                tier = 3
            else:
                tier = 4
            return (-hits, 0 if rank_idx < 3 else 1, tier, rank_idx)

        articles = []
        seen_dids = set()
        rank_idx = 0
        for grp in data.get("results", []):
            items_in_grp = grp.get("results") if grp.get("type") == "group" else [grp]
            for it in items_in_grp or []:
                if it.get("type") != "item":
                    continue
                sub = it.get("subtype")
                jw_link = (it.get("links") or {}).get("jw.org") or ""
                if sub == "article" and "docid=" in jw_link:
                    m = re.search(r"docid=(\d+)", jw_link)
                    if m:
                        did = m.group(1)
                        if did in seen_dids:
                            continue
                        seen_dids.add(did)
                        t = html.unescape(re.sub(r"<[^>]+>", "", it.get("title") or "")).replace("\xa0", " ").strip()
                        articles.append((_score(did, t, rank_idx), did, t))
                        rank_idx += 1
        articles.sort(key=lambda x: x[0])
        return [
            {"doc_id": did, "title": t, "category": _doc_category_label(did)}
            for _, did, t in articles[:limit]
        ]
    except Exception:
        return []


def _jworg_search(query, wtlocale="KO"):
    """Search directly on www.jw.org via its official search API."""
    cands = _jworg_search_candidates(query, wtlocale=wtlocale, limit=1)
    if cands:
        return cands[0]["doc_id"], cands[0]["title"], ""
    return "", "", ""


def _is_jworg_homepage(url):
    if not url:
        return True
    p = urllib.parse.urlparse(url.strip())
    if "jw.org" not in p.netloc:
        return False
    segs = [s for s in p.path.split("/") if s]
    return len(segs) <= 1


def _resolve_jworg_url(doc_id, wtlocale):
    mapped = JWORG_URL_MAP.get((wtlocale, str(doc_id)))
    if mapped:
        return mapped
    fallback = f"https://www.jw.org/open?docid={doc_id}&prefer=lang&wtlocale={wtlocale}"
    try:
        r = requests.get(
            f"https://www.jw.org/finder?wtlocale={wtlocale}&docid={doc_id}",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6,
            allow_redirects=True,
        )
        if r.ok and r.url and "jw.org" in r.url:
            return r.url
    except Exception:
        pass
    return fallback


def _parse_scripture(text):
    """Parse a scripture reference like '시편 83:18', '요 3:16', '시편 37:10-11', '시편 83장 18절'."""
    s = re.sub(r"\s+", " ", (text or "").strip())
    if not s:
        return None
    m = re.match(
        r"^(.+?)\s*(\d{1,3})\s*(?:장\s*|:)\s*(\d{1,3})(?:\s*(?:[-~]\s*(\d{1,3})|(?:\s*,\s*(\d{1,3}))+))?\s*절?$",
        s,
    )
    if not m:
        return None
    raw_book = m.group(1).strip().lower().replace(" ", "")
    book = ALIAS_TO_BOOK.get(raw_book)
    if not book:
        return None
    book_num, book_name = book
    chapter = int(m.group(2))
    v_start = int(m.group(3))
    verses = [v_start]
    if m.group(4):
        v_end = int(m.group(4))
        if v_end >= v_start and (v_end - v_start) <= 6:
            verses = list(range(v_start, v_end + 1))
    else:
        tail = s[m.start(3):]
        extra = [int(x) for x in re.findall(r",\s*(\d{1,3})", tail)]
        for x in extra[:5]:
            if x not in verses:
                verses.append(x)

    if len(verses) == 1:
        ref_disp = f"{book_name} {chapter}:{verses[0]}"
    elif verses == list(range(verses[0], verses[-1] + 1)):
        ref_disp = f"{book_name} {chapter}:{verses[0]}-{verses[-1]}"
    else:
        ref_disp = f"{book_name} {chapter}:{', '.join(str(v) for v in verses)}"
    return book_num, book_name, chapter, verses, ref_disp


def _extract_verses_from_html(page_html, book_num, chapter, verses):
    cut = len(page_html)
    for marker in ('class="groupFootnote"', 'class="studyNote', 'class="blockTeach"'):
        pos = page_html.find(marker)
        if pos != -1 and pos < cut:
            cut = pos
    body_html = page_html[:cut]
    parts = []
    for v in verses:
        idx = -1
        for vid in (f"v{book_num}{chapter:03d}{v:03d}", f"v{book_num:02d}{chapter:03d}{v:03d}"):
            idx = body_html.find(f'id="{vid}"')
            if idx == -1:
                idx = body_html.find(f"id='{vid}'")
            if idx != -1:
                break
        if idx == -1:
            continue
        gt = body_html.find(">", idx)
        if gt == -1:
            continue
        chunk = body_html[gt + 1 : gt + 2500]
        nxt = chunk.find('class="verse"')
        if nxt != -1:
            span_start = chunk.rfind("<span", 0, nxt)
            chunk = chunk[: span_start if span_start != -1 else nxt]
        end_p = chunk.find("</p>")
        if end_p != -1:
            chunk = chunk[:end_p]
        chunk = re.sub(r"<sup[^>]*>.*?</sup>", "", chunk, flags=re.DOTALL)
        chunk = re.sub(r"<span[^>]*class=[\"'][^\"']*(?:chapterNum|verseNum)[^\"']*[\"'][^>]*>.*?</span>", "", chunk, flags=re.DOTALL)
        chunk = re.sub(r"<a[^>]*class=[\"'][^\"']*\b(?:b|fn|xref)\b[^\"']*[\"'][^>]*>.*?</a>", "", chunk, flags=re.DOTALL)
        chunk = re.sub(r"<[^>]*$", "", chunk)
        chunk = re.sub(r"<[^>]+>", " ", chunk)
        txt = html.unescape(re.sub(r"\s+", " ", chunk)).strip()
        txt = re.sub(r"\s*\+\s*", " ", txt).strip()
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt:
            if len(verses) > 1:
                parts.append(f"{v} {txt}")
            else:
                parts.append(txt)
    return "\n".join(parts)


def _fetch_scripture(book_num, chapter, verses, wtlocale="KO"):
    bbcccvvv = f"{book_num:02d}{chapter:03d}{verses[0]:03d}"
    for pub in ("nwtsty", "nwt"):
        try:
            r = requests.get(
                f"https://www.jw.org/finder?wtlocale={wtlocale}&bible={bbcccvvv}&pub={pub}",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=7,
                allow_redirects=True,
            )
            if r.ok and r.url and not _is_jworg_homepage(r.url):
                text = _extract_verses_from_html(r.text, book_num, chapter, verses)
                if text or pub == "nwt":
                    return r.url, text
        except Exception:
            pass
    return f"https://www.jw.org/finder?wtlocale={wtlocale}&bible={bbcccvvv}&pub=nwtsty", ""


def _jworg_bible_search(query, wtlocale="KO", limit=3):
    """Search bible verses for a keyword on www.jw.org."""
    results = []
    try:
        tok_r = requests.get(
            "https://b.jw-cdn.org/tokens/jworg.jwt",
            headers={"User-Agent": "Mozilla/5.0", "Origin": "https://www.jw.org"},
            timeout=5,
        )
        if not tok_r.ok:
            return []
        tok = tok_r.text.strip()
        sr = requests.get(
            f"https://b.jw-cdn.org/apis/search/results/{wtlocale}/bible",
            params={"q": query},
            headers={"User-Agent": "Mozilla/5.0", "Authorization": f"Bearer {tok}"},
            timeout=6,
        )
        if not sr.ok:
            return []
        data = sr.json()
        seen_codes = set()
        for grp in data.get("results", []):
            items = grp.get("results") if grp.get("type") == "group" else [grp]
            for it in items or []:
                if it.get("type") != "item" or it.get("subtype") != "verse":
                    continue
                jw_link = (it.get("links") or {}).get("jw.org") or ""
                m = re.search(r"bible=(\d{8})", jw_link)
                if not m:
                    continue
                code = m.group(1)
                if code in seen_codes:
                    continue
                seen_codes.add(code)
                ref_title = html.unescape(re.sub(r"<[^>]+>", "", it.get("title") or "")).replace("\xa0", " ").strip()
                results.append((code, ref_title))
                if len(results) >= limit:
                    return results
    except Exception:
        pass
    return results


@app.post("/api/quick-search")
def quick_search():
    body = request.get_json(silent=True) or {}
    raw_query = (body.get("query") or "").strip()
    selected_doc_id = (body.get("selected_doc_id") or "").strip()
    selected_title = (body.get("selected_title") or "").strip()
    selected_lang_code = (body.get("selected_lang_code") or "").strip()
    if not raw_query:
        return jsonify(ok=False, error="검색할 주제를 입력해 주세요."), 400

    lang_code = selected_lang_code if selected_lang_code in LANG_CONFIG else "ko"
    lang_keywords = [
        ("인도네시아어", "id"), ("인도네시아", "id"),
        ("우즈베크어", "uz"), ("카자흐어", "kk"), ("키르기스어", "ky"),
        ("캄보디아어", "km"), ("크메르어", "km"), ("캄보디아", "km"),
        ("미얀마어", "my"), ("버마어", "my"), ("미얀마", "my"),
        ("몽골어", "mn"), ("몽골", "mn"),
        ("네팔어", "ne"), ("네팔", "ne"),
        ("신할리즈어", "si"), ("싱할라어", "si"),
        ("타밀어", "ta"),
        ("힌디어", "hi"),
        ("벵골어", "bn"), ("방글라데시", "bn"),
        ("우르두어", "ur"), ("파키스탄", "ur"),
        ("펀자브어", "pa"),
        ("말레이어", "ms"),
        ("세부아노어", "ceb"),
        ("아랍어", "ar"), ("이집트", "ar"), ("사우디", "ar"),
        ("페르시아어", "fa"), ("이란", "fa"),
        ("스페인어", "es"), ("멕시코", "es"), ("아르헨티나", "es"), ("콜롬비아", "es"), ("페루", "es"), ("칠레", "es"), ("스페인", "es"),
        ("포르투갈어", "pt"), ("브라질", "pt"), ("포르투갈", "pt"),
        ("프랑스어", "fr"), ("프랑스", "fr"),
        ("독일어", "de"), ("독일", "de"),
        ("이탈리아어", "it"), ("이탈리아", "it"),
        ("우크라이나어", "uk"), ("우크라이나", "uk"),
        ("튀르키예어", "tr"), ("터키어", "tr"), ("튀르키예", "tr"), ("터키", "tr"),
        ("폴란드어", "pl"), ("폴란드", "pl"),
        ("네덜란드어", "nl"), ("네덜란드", "nl"),
        ("태국어", "th"), ("태국", "th"),
        ("필리핀어", "tl"), ("타갈로그어", "tl"), ("팔리핀어", "tl"), ("필리핀", "tl"),
        ("중국어 번체", "zh-hant"), ("번체", "zh-hant"), ("대만", "zh-hant"), ("홍콩", "zh-hant"),
        ("중국어 간체", "zh-hans"), ("중국어", "zh-hans"), ("중국", "zh-hans"),
        ("영어", "en"), ("미국", "en"), ("영국", "en"), ("호주", "en"),
        ("일본어", "ja"), ("일본", "ja"),
        ("베트남어", "vi"), ("베트남", "vi"),
        ("러시아어", "ru"), ("러시아", "ru"),
        ("한국어", "ko"),
    ]
    topic = raw_query
    lang_explicit = bool(selected_lang_code and selected_lang_code in LANG_CONFIG)
    if lang_explicit:
        for cname, _ in MULTI_LANG_COUNTRIES:
            if cname in topic:
                topic = topic.replace(cname, " ")
    else:
        for kw, code in lang_keywords:
            if kw in topic:
                lang_code = code
                lang_explicit = True
                topic = topic.replace(kw, " ")
                break

    if not lang_explicit:
        for cname, lang_opts in MULTI_LANG_COUNTRIES:
            if cname in topic:
                clean_topic = re.sub(r"[,./?!]+", " ", topic.replace(cname, " "))
                clean_topic = re.sub(r"\s+", " ", clean_topic).strip() or raw_query
                return jsonify(
                    ok=True,
                    needs_choice=True,
                    choice_type="language",
                    query=raw_query,
                    candidates=[
                        {
                            "doc_id": "",
                            "lang_code": lc,
                            "title": f"{clean_topic} ({l_name})",
                            "category": f"{cname} · {role}",
                        }
                        for lc, l_name, role in lang_opts
                    ],
                )

    topic = re.sub(r"[,./?!]+", " ", topic)
    topic = re.sub(r"\s+", " ", topic).strip() or raw_query

    lang_info = LANG_CONFIG.get(lang_code, LANG_CONFIG["ko"])
    lang_label = lang_info["label"]
    doc_prefix = lang_info["doc_prefix"]
    wtlocale = lang_info["wtlocale"]

    doc_id = ""
    video_lank = ""
    source_title = topic

    # 0. Check if query is a scripture reference (e.g. "시편 83:18", "요한복음 3:16")
    scripture = _parse_scripture(topic)
    if scripture:
        book_num, book_name, chapter, verses, ref_disp = scripture
        article_url, target_text = _fetch_scripture(book_num, chapter, verses, wtlocale)
        if lang_code == "ko":
            ko_text = target_text
        else:
            _, ko_text = _fetch_scripture(book_num, chapter, verses, "KO")
        if lang_code == "ko":
            summary = ko_text or f"{ref_disp} 성구 페이지입니다."
        else:
            parts = []
            if ko_text:
                parts.append(f"[한국어] {ko_text}")
            if target_text:
                parts.append(f"[{lang_label}] {target_text}")
            summary = "\n\n".join(parts) if parts else f"{ref_disp} ({lang_label}) 성구 페이지입니다."
        item_id = f"custom-{abs(hash(ref_disp + lang_code + article_url)) % 100000000}"
        conn = get_conn()
        try:
            seed_defaults(conn)
            conn.execute(
                """
                INSERT OR REPLACE INTO items
                (id, topic, lang, lang_code, source_title, summary, article_url, article_title, video_url, video_title, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', '', date('now'))
                """,
                (
                    item_id,
                    ref_disp,
                    lang_label,
                    lang_code,
                    f"성구 · {ref_disp} (신세계역)",
                    summary,
                    article_url,
                    ref_disp,
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return jsonify(ok=True, items=list_all_items())

    # 0-b. Check if query asks for verses by keyword (e.g. "사랑 성구", "희망 성구만")
    if re.search(r"(?:성구만|성구)\b", topic) or "성구만" in topic or topic.endswith("성구"):
        kw_query = re.sub(r"(?:성구만|성구)", " ", topic)
        kw_query = re.sub(r"\s+", " ", kw_query).strip()
        if kw_query:
            verses_found = []
            for kws, mapped_verses in MINISTRY_VERSES_MAP:
                if any(kw in kw_query for kw in kws):
                    verses_found = [(f"{b:02d}{c:03d}{v:03d}", lbl) for b, c, v, lbl in mapped_verses]
                    break
            if not verses_found:
                verses_found = _jworg_bible_search(kw_query, "KO", limit=3)
            if verses_found:
                def _fetch_one(item_tuple):
                    idx, (code, ref_title) = item_tuple
                    b_num = int(code[:2])
                    ch = int(code[2:5])
                    vs = int(code[5:8])
                    ko_url, ko_txt = _fetch_scripture(b_num, ch, [vs], "KO")
                    if lang_code == "ko":
                        return idx, ko_url, f"{idx}. {ref_title}\n{ko_txt or '성구 제목을 누르면 본문을 바로 보실 수 있어요.'}"
                    t_url, t_txt = _fetch_scripture(b_num, ch, [vs], wtlocale)
                    block = f"{idx}. {ref_title}\n[한국어] {ko_txt}"
                    if t_txt:
                        block += f"\n[{lang_label}] {t_txt}"
                    return idx, t_url, block

                with ThreadPoolExecutor(max_workers=3) as pool:
                    fetched = list(pool.map(_fetch_one, enumerate(verses_found, 1)))
                fetched.sort(key=lambda x: x[0])
                first_url = fetched[0][1]
                summary_lines = [x[2] for x in fetched]
                item_id = f"custom-{abs(hash(kw_query + '_verses_' + lang_code)) % 100000000}"
                conn = get_conn()
                try:
                    seed_defaults(conn)
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO items
                        (id, topic, lang, lang_code, source_title, summary, article_url, article_title, video_url, video_title, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', '', date('now'))
                        """,
                        (
                            item_id,
                            f"{kw_query} 성구",
                            lang_label,
                            lang_code,
                            f"성구 · '{kw_query}' 관련 성구 3선 (신세계역)",
                            "\n\n".join(summary_lines),
                            first_url,
                            f"{verses_found[0][1]} 외 {len(verses_found) - 1}개",
                        ),
                    )
                    conn.commit()
                finally:
                    conn.close()
                return jsonify(ok=True, items=list_all_items())

    if selected_doc_id:
        doc_id = selected_doc_id
        source_title = selected_title or topic

    # 0. Check clear application/form intents (e.g., 성서 연구 신청)
    if not doc_id:
        q_nospace = topic.replace(" ", "")
        if any(k in q_nospace for k in ("성서연구신청", "성경공부신청", "성서공부신청", "방문신청", "무료성경공부", "무료성서연구", "성경연구신청")):
            study_url = f"https://www.jw.org/open?wtlocale={wtlocale}&docid=502012232"
            study_vid = (
                "https://www.jw.org/ko/%EC%97%AC%ED%98%B8%EC%99%80%EC%9D%98-%EC%A6%9D%EC%9D%B8/%EB%B0%A9%EB%AC%B8-%EC%8B%A0%EC%B2%AD%ED%95%98%EA%B8%B0/%EB%8F%99%EC%98%81%EC%83%81-%EC%84%B1%EA%B2%BD-%EA%B3%B5%EB%B6%80/"
                if lang_code == "ko"
                else ""
            )
            study_summary = (
                "• 교재 「행복한 삶을 영원히 누리십시오!」와 성경책까지 전 과정 무료로 제공됩니다.\n"
                "• 직접 만나거나 화상 통화·전화 등 원하는 시간과 방법으로 진행할 수 있습니다.\n"
                "• 부담 없이 원할 때 언제든 중단할 수 있습니다."
            )
            item_id = f"custom-{abs(hash(topic + lang_code + '502012232')) % 100000000}"
            conn = get_conn()
            try:
                seed_defaults(conn)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO items
                    (id, topic, lang, lang_code, source_title, summary, article_url, article_title, video_url, video_title, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'))
                    """,
                    (
                        item_id,
                        topic,
                        lang_label,
                        lang_code,
                        "일대일 맞춤형 무료 성경 공부 신청",
                        study_summary,
                        study_url,
                        "무료 성경 공부 신청",
                        study_vid,
                        "성경 공부는 어떻게 진행됩니까? (동영상)" if study_vid else "",
                    ),
                )
                conn.commit()
            finally:
                conn.close()
            return jsonify(ok=True, items=list_all_items())

    # 0.5 Check relative-week meeting queries ('이번 주', '다음 주', '지난 주')
    if not doc_id:
        wk_doc, wk_title = _lookup_weekly_meeting_doc(topic)
        if wk_doc:
            doc_id = wk_doc
            source_title = wk_title

    # 1. Match core foundational topics ONLY when the overall query intent is that core topic
    def _match_basic_topic(q_text):
        q_clean = re.sub(r"[?!.~]", "", q_text).strip()
        # Specific questions about JW organization/history/name/beliefs or detailed subtopics should go to full search
        specific_markers = (
            "여호와의 증인", "증인은", "증인의", "이름", "언제부터", "언제", "창시자", "개신교",
            "역사", "중앙", "조직", "기원", "유래", "에 대해", "대해", "알려줘", "알려주세요",
            "전도", "소개", "믿습니까", "기적", "십자가",
            "삼위일체", "안식일", "우상", "지진", "말세", "마지막", "신뢰", "과학", "모순",
            "증거", "이혼", "재혼", "술", "담배", "도박", "문신", "동성애", "낙태",
        )
        # Exception: only when query is literally short & direct (not "~에 대해" / "기원" / "알려줘")
        has_context_phrase = any(cp in q_clean for cp in ("기원", "유래", "에 대해", "대해", "알려줘", "알려주세요", "역사"))
        direct_core_kws = ("군대", "병역", "전쟁", "입대", "중립", "정치", "국기", "선거", "수혈", "피", "축일", "명절", "생일", "크리스마스", "제사")
        if has_context_phrase:
            return None
        if any(mk in q_clean for mk in specific_markers) and not any(dk in q_clean for dk in direct_core_kws):
            return None

        # Strip common question endings/particles to see if the remaining core is short & matches
        core = re.sub(r"(은|는|이|가|을|를|의|이란|란|에\s*대해|누구인가요|누구입니까|누구|무엇인가요|무엇입니까|무엇|왜|이유|어떻게|어떤|알려줘|알려주세요|궁금해요)", " ", q_clean)
        core = re.sub(r"\s+", " ", core).strip()
        words = core.split() if core else []

        for kws, mapped_doc, mapped_vid, mapped_title in BASIC_TOPIC_MAP:
            if any(dk in q_clean for dk in direct_core_kws if dk in kws):
                return mapped_doc, mapped_vid, mapped_title
            # For general nouns (하느님, 여호와, 성경, 예수, 기도, 집회, 가정, 왕국, 희망, 부활, 죽음, 고통),
            # match only if the query is short (<= 2 core words) and directly asks about that topic
            if len(words) <= 2 and any(w == kw or (len(kw) >= 2 and kw in w and len(w) <= len(kw) + 1) for w in words for kw in kws):
                return mapped_doc, mapped_vid, mapped_title
        return None

    if not doc_id:
        matched_basic = _match_basic_topic(topic)
        if matched_basic:
            doc_id, video_lank, source_title = matched_basic

    # 2. Search www.jw.org official search; if multiple candidates match an ambiguous query, offer top 3 choices
    if not doc_id:
        cands = _jworg_search_candidates(topic, "KO", limit=3)
        if not cands:
            search_term = re.sub(r"(안\s*가는|가지\s*않는|이유|왜|어떻게|대해|무엇|인가요|언제부터|언제)", " ", topic)
            search_term = re.sub(r"\s+", " ", search_term).strip() or topic
            if search_term != topic:
                cands = _jworg_search_candidates(search_term, "KO", limit=3)
        if len(cands) >= 2:
            return jsonify(ok=True, needs_choice=True, query=raw_query, candidates=cands)
        if len(cands) == 1:
            doc_id = cands[0]["doc_id"]
            source_title = cands[0]["title"] or source_title

    if doc_id:
        ko_title, summary, found_vid = _extract_ko_summary_and_video(doc_id, source_title, query_text=topic)
        source_title = ko_title or source_title
        if not video_lank and found_vid:
            video_lank = found_vid
        article_url = _resolve_jworg_url(doc_id, wtlocale)
        article_title = source_title
        if lang_code != "ko":
            try:
                tr = requests.get(article_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
                if tr.ok:
                    tm = re.search(r"<title>(.*?)</title>", tr.text, re.DOTALL)
                    if tm:
                        tc = re.sub(r"\s+", " ", tm.group(1)).strip().split("|")[0].split("—")[0].split("&mdash;")[0].strip()
                        if tc:
                            article_title = tc
            except Exception:
                pass
    else:
        article_url = f"https://www.jw.org/ko/%EA%B2%80%EC%83%89/?q={urllib.parse.quote(topic)}"
        article_title = f"{topic} ({lang_label} 검색)"
        summary = ""

    if not summary:
        summary = f"'{topic}' 주제의 {lang_label} 공식 자료입니다. 아래 QR 코드를 스캔해 바로 공유해 보세요."

    video_url = ""
    video_title = ""
    if video_lank:
        cand_title = _fetch_video_title(video_lank, wtlocale)
        finder_v = f"https://www.jw.org/finder?wtlocale={wtlocale}&lank={video_lank}"
        try:
            rv = requests.get(finder_v, headers={"User-Agent": "Mozilla/5.0"}, timeout=6, allow_redirects=True)
            if rv.ok and rv.url and not _is_jworg_homepage(rv.url) and "?item=" not in rv.url:
                if rv.url.rstrip("/") != article_url.rstrip("/"):
                    video_url = rv.url
        except Exception:
            pass
        if not video_url:
            # Try finding a standalone (non-autoplay) video page via jw.org video search
            search_q = re.sub(r"[—\-].*$", "", cand_title or "").strip() or topic
            try:
                tok = requests.get("https://b.jw-cdn.org/tokens/jworg.jwt", headers={"User-Agent": "Mozilla/5.0"}, timeout=5).text.strip()
                if tok:
                    sr = requests.get(
                        f"https://b.jw-cdn.org/apis/search/results/{wtlocale}/videos?q={urllib.parse.quote(search_q)}",
                        headers={"Authorization": f"Bearer {tok}", "User-Agent": "Mozilla/5.0"},
                        timeout=6,
                    )
                    if sr.ok:
                        stop_v = {"무엇입니까", "어떻게", "도움이", "됩니까", "누구입니까", "동영상", "비디오", "영상", "관련", "하느님을", "하느님", "여호와", "성경"}
                        clean_sq = re.sub(r"\(동영상\)", "", search_q).strip()
                        q_words = [w for w in re.findall(r"[가-힣a-zA-Z0-9]{2,}", clean_sq) if w not in stop_v]
                        for v_item in sr.json().get("results", [])[:5]:
                            v_title = html.unescape(re.sub(r"<[^>]+>", "", v_item.get("title") or "")).strip()
                            if not q_words or not any(qw in v_title for qw in q_words):
                                continue
                            jw_link = (v_item.get("links") or {}).get("jw.org") or ""
                            if not jw_link or "item=" in jw_link:
                                continue
                            vr = requests.get(jw_link, headers={"User-Agent": "Mozilla/5.0"}, timeout=6, allow_redirects=True)
                            if (
                                vr.ok
                                and vr.url
                                and "?item=" not in vr.url
                                and "/trailer" not in vr.url.lower()
                                and not _is_jworg_homepage(vr.url)
                                and vr.url.rstrip("/") != article_url.rstrip("/")
                            ):
                                dec_url = urllib.parse.unquote(vr.url)
                                if any(vp in dec_url for vp in ("/동영상", "/video", "/videos", "/비디오", "/영상", "/影片", "/видео", "/วิดีโอ")):
                                    video_url = vr.url
                                    if not cand_title:
                                        cand_title = v_title
                                    break
            except Exception:
                pass
        if video_url:
            video_title = cand_title or "관련 동영상"
    if video_url and video_url.rstrip("/") == article_url.rstrip("/"):
        video_url = ""
        video_title = ""

    item_id = f"custom-{abs(hash(topic + lang_code + article_url)) % 100000000}"
    conn = get_conn()
    try:
        seed_defaults(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO items
            (id, topic, lang, lang_code, source_title, summary, article_url, article_title, video_url, video_title, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'))
            """,
            (
                item_id,
                topic,
                lang_label,
                lang_code,
                source_title,
                summary,
                article_url,
                article_title,
                video_url,
                video_title,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify(ok=True, items=list_all_items())


@app.get("/api/bible-chapter")
def bible_chapter():
    ref = (request.args.get("ref") or "").strip()
    lang_code = (request.args.get("lang_code") or "ko").strip()
    wtlocale = LANG_CONFIG.get(lang_code, LANG_CONFIG["ko"])["wtlocale"]

    parsed = _parse_scripture(ref)
    if not parsed:
        return jsonify(ok=False, error="성구 형식을 찾지 못했어요."), 400
    book_num, book_name, chapter, verses_hl, ref_disp = parsed
    bbcccvvv = f"{book_num:02d}{chapter:03d}001"
    target_url = f"https://www.jw.org/finder?wtlocale={wtlocale}&bible={bbcccvvv}&pub=nwtsty"
    page_html = ""
    for pub in ("nwtsty", "nwt"):
        try:
            r = requests.get(
                f"https://www.jw.org/finder?wtlocale={wtlocale}&bible={book_num:02d}{chapter:03d}{verses_hl[0]:03d}&pub={pub}",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=8,
                allow_redirects=True,
            )
            if r.ok and r.url and not _is_jworg_homepage(r.url):
                target_url = r.url
                page_html = r.text
                if f"v{book_num}{chapter:03d}" in page_html or f"v{book_num:02d}{chapter:03d}" in page_html:
                    break
        except Exception:
            pass

    if not page_html:
        return jsonify(ok=False, error="성경 본문을 불러오지 못했어요."), 502

    cut = len(page_html)
    for marker in ('class="groupFootnote"', 'class="studyNote', 'class="blockTeach"'):
        pos = page_html.find(marker)
        if pos != -1 and pos < cut:
            cut = pos
    body_html = page_html[:cut]

    prefix_re = rf"v0?{book_num}{chapter:03d}"
    matches = list(re.finditer(rf'id=["\']({prefix_re}(\d{{3}}))["\']', body_html))
    chapter_verses = []
    seen_v = set()
    for i, m in enumerate(matches):
        v_num = int(m.group(2))
        if v_num in seen_v:
            continue
        seen_v.add(v_num)
        start = body_html.find(">", m.start()) + 1
        end = matches[i + 1].start() if i + 1 < len(matches) else min(len(body_html), start + 2500)
        chunk = body_html[start:end]
        end_p = chunk.find("</p>")
        if end_p != -1 and i + 1 == len(matches):
            chunk = chunk[:end_p]
        chunk = re.sub(r"<sup[^>]*>.*?</sup>", "", chunk, flags=re.DOTALL)
        chunk = re.sub(r"<span[^>]*class=[\"'][^\"']*(?:chapterNum|verseNum)[^\"']*[\"'][^>]*>.*?</span>", "", chunk, flags=re.DOTALL)
        chunk = re.sub(r"<a[^>]*class=[\"'][^\"']*\b(?:b|fn|xref)\b[^\"']*[\"'][^>]*>.*?</a>", "", chunk, flags=re.DOTALL)
        chunk = re.sub(r"<[^>]*$", "", chunk)
        chunk = re.sub(r"<[^>]+>", " ", chunk)
        txt = html.unescape(re.sub(r"\s+", " ", chunk)).strip()
        txt = re.sub(r"\s*\+\s*", " ", txt).strip()
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt:
            chapter_verses.append({"num": v_num, "text": txt})

    return jsonify(
        ok=True,
        title=f"{book_name} {chapter}장",
        ref=ref_disp,
        highlight=verses_hl,
        lang=LANG_CONFIG.get(lang_code, LANG_CONFIG["ko"])["label"],
        url=target_url,
        verses=chapter_verses,
    )


@app.get("/api/article-content")
def article_content():
    url = (request.args.get("url") or "").strip()
    parsed_u = urllib.parse.urlparse(url)
    if not url or "jw.org" not in (parsed_u.netloc or ""):
        return jsonify(ok=False, error="jw.org 공식 주소만 불러올 수 있어요."), 400
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8, allow_redirects=True)
        if not r.ok:
            return jsonify(ok=False, error="자료를 불러오지 못했어요."), 502
        page_html = r.text
        m = re.search(r"<article[^>]*>(.*?)</article>", page_html, re.DOTALL | re.IGNORECASE)
        body = m.group(1) if m else page_html
        for marker in ('class="groupFootnote"', 'class="articleFootnotes"', 'id="footnote'):
            pos = body.find(marker)
            if pos != -1:
                body = body[:pos]

        title = ""
        blocks = []
        for tag, raw_txt in re.findall(r"<(h[1-3]|p|li)[^>]*>(.*?)</\1>", body, re.DOTALL | re.IGNORECASE):
            tag_l = tag.lower()
            t = re.sub(r"<sup[^>]*>.*?</sup>", "", raw_txt, flags=re.DOTALL)
            t = re.sub(r"<[^>]+>", " ", t)
            t = html.unescape(re.sub(r"\s+", " ", t)).strip()
            if not t:
                continue
            if any(skip in t for skip in ("Copyright ©", "이용 약관", "개인 정보 보호", "죄송합니다", "불러오지 못했습니다")):
                continue
            if tag_l == "h1" and not title:
                title = t
                continue
            blocks.append({"tag": tag_l, "text": t})

        if not title:
            tm = re.search(r"<title>(.*?)</title>", page_html, re.DOTALL)
            if tm:
                title = html.unescape(re.sub(r"\s+", " ", tm.group(1))).strip().split("|")[0].split("—")[0].strip()

        return jsonify(ok=True, title=title or "자료 본문", url=r.url or url, blocks=blocks[:120])
    except Exception:
        return jsonify(ok=False, error="자료를 불러오는 중 문제가 생겼어요."), 502


@app.post("/api/delete")
def delete_item():
    body = request.get_json(silent=True) or {}
    item_id = (body.get("id") or "").strip()
    if not item_id:
        return jsonify(ok=False, error="삭제할 항목이 없습니다."), 400
    conn = get_conn()
    try:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
    finally:
        conn.close()
    return jsonify(ok=True, items=list_all_items())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
