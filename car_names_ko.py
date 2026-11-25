# 파일명: car_names_ko.py
# 프로젝트: 카체크(CarCheck) - 데이터셋(영문) 브랜드·모델명의 한국어 표시용 사전 (7주차)
#
# 데이터 자체는 영문 그대로 두고, 화면에 보여줄 때만 한국어로 바꾼다.
# (데이터를 직접 바꾸면 검색·비교 로직까지 고쳐야 하므로 '표시용 변환'만 분리)
# - X5, Q5, GV70, CR-V처럼 국내에서도 영문/숫자 그대로 부르는 모델은 변환하지 않는다.
# - 국내 판매명이 다른 차는 국내명을 함께 적는다. (예: Elantra -> 아반떼)

BRAND_KO = {
    "Acura": "어큐라", "Alfa Romeo": "알파로메오", "Aston Martin": "애스턴마틴",
    "Audi": "아우디", "BMW": "BMW", "Bentley": "벤틀리", "Bugatti": "부가티",
    "Buick": "뷰익", "Cadillac": "캐딜락", "Chevrolet": "쉐보레", "Chrysler": "크라이슬러",
    "Dodge": "닷지", "FIAT": "피아트", "Ferrari": "페라리", "Ford": "포드", "GMC": "GMC",
    "Genesis": "제네시스", "Honda": "혼다", "Hummer": "허머", "Hyundai": "현대",
    "INFINITI": "인피니티", "Jaguar": "재규어", "Jeep": "지프", "Karma": "카르마",
    "Kia": "기아", "Lamborghini": "람보르기니", "Land Rover": "랜드로버", "Lexus": "렉서스",
    "Lincoln": "링컨", "Lotus": "로터스", "Lucid": "루시드", "MINI": "미니",
    "Maserati": "마세라티", "Maybach": "마이바흐", "Mazda": "마쓰다", "McLaren": "맥라렌",
    "Mercedes-Benz": "메르세데스-벤츠", "Mercury": "머큐리", "Mitsubishi": "미쓰비시",
    "Nissan": "닛산", "Plymouth": "플리머스", "Polestar": "폴스타", "Pontiac": "폰티악",
    "Porsche": "포르쉐", "RAM": "램", "Rivian": "리비안", "Rolls-Royce": "롤스로이스",
    "Saab": "사브", "Saturn": "새턴", "Scion": "사이언", "Subaru": "스바루",
    "Suzuki": "스즈키", "Tesla": "테슬라", "Toyota": "토요타", "Volkswagen": "폭스바겐",
    "Volvo": "볼보", "smart": "스마트",
}

MODEL_KO = {
    # 현대 / 기아 / 제네시스 (국내 판매명 기준)
    "Genesis": "제네시스(구형)", "Santa Fe": "싼타페", "Sonata": "쏘나타", "Tucson": "투싼",
    "Elantra": "아반떼", "Palisade": "팰리세이드", "Accent": "엑센트", "Veloster": "벨로스터",
    "Equus": "에쿠스", "Kona": "코나", "IONIQ": "아이오닉", "Santa Cruz": "싼타크루즈",
    "Telluride": "텔루라이드", "Sorento": "쏘렌토", "Optima": "옵티마(K5)", "Sportage": "스포티지",
    "Forte": "포르테(K3)", "Stinger": "스팅어", "Niro": "니로", "Seltos": "셀토스",
    "Rio": "리오(프라이드)", "K900": "K900(K9)",
    # 어큐라 / 아우디 / BMW / 벤틀리 / 부가티
    "Integra": "인테그라", "e-tron": "e-트론", "allroad": "올로드", "ALPINA": "알피나",
    "Continental": "컨티넨탈", "Bentayga": "벤테이가", "Arnage": "아르나지", "Flying Spur": "플라잉스퍼",
    "Flying": "플라잉스퍼", "Veyron": "베이론",
    # 알파로메오 / 애스턴마틴 / 랜드로버
    "Stelvio": "스텔비오", "Giulia": "줄리아", "Vantage": "밴티지", "DBS": "DBS", "DBX": "DBX",
    "Range Rover": "레인지로버", "Range Rover Sport": "레인지로버 스포츠",
    "Range Rover Evoque": "레인지로버 이보크", "Range Rover Velar": "레인지로버 벨라",
    "Discovery": "디스커버리", "Defender": "디펜더",
    # 뷰익 / 캐딜락
    "Enclave": "엔클레이브", "Envision": "엔비전", "LaCrosse": "라크로스", "Encore": "앙코르",
    "Cascada": "카스카다", "Lucerne": "루체른", "Rainier": "레이니어", "Regal": "리갈",
    "Roadmaster": "로드마스터", "Verano": "베라노", "Escalade": "에스컬레이드", "DeVille": "드빌",
    "LYRIQ": "리릭",
    # 쉐보레 / GMC
    "Corvette": "콜벳", "Silverado": "실버라도", "Camaro": "카마로", "Suburban": "서버번",
    "Tahoe": "타호", "Express": "익스프레스", "Avalanche": "아발란치", "Colorado": "콜로라도",
    "Trailblazer": "트레일블레이저", "Traverse": "트래버스", "Cruze": "크루즈", "Malibu": "말리부",
    "Bolt": "볼트", "Impala": "임팔라", "Monte": "몬테카를로", "Equinox": "이쿼녹스",
    "Blazer": "블레이저", "Caprice": "카프리스", "Sonic": "소닉(아베오)", "Trax": "트랙스",
    "Sierra": "시에라", "Yukon": "유콘", "Acadia": "아카디아", "Terrain": "테레인",
    "Canyon": "캐니언", "Savana": "사바나", "HUMMER": "허머 EV",
    # 크라이슬러 / 닷지 / 지프 / 램
    "Pacifica": "퍼시피카", "Crossfire": "크로스파이어", "Sebring": "세브링",
    "Challenger": "챌린저", "Ram": "램", "Charger": "차저", "Durango": "듀랑고", "Dakota": "다코타",
    "Dart": "다트", "Grand Caravan": "그랜드 캐러밴", "Magnum": "매그넘", "Sprinter": "스프린터",
    "Viper": "바이퍼", "Avenger": "어벤저", "Caliber": "캘리버",
    "Wrangler": "랭글러", "Grand Cherokee": "그랜드 체로키", "Gladiator": "글래디에이터",
    "Compass": "컴패스", "New Compass": "컴패스", "Liberty": "리버티",
    "Grand Wagoneer": "그랜드 왜고니어", "Wagoneer": "왜고니어", "Cherokee": "체로키",
    "Commander": "커맨더", "Patriot": "패트리어트", "Renegade": "레니게이드", "ProMaster": "프로마스터",
    # 페라리 / 람보르기니 / 맥라렌 / 로터스 / 마세라티 / 롤스로이스 / 포르쉐
    "Roma": "로마", "California": "캘리포니아", "F12berlinetta": "F12 베를리네타", "GTC4Lusso": "GTC4 루쏘",
    "Huracan": "우라칸", "Aventador": "아벤타도르", "Gallardo": "가야르도", "Urus": "우루스",
    "Murcielago": "무르시엘라고", "Evora": "에보라", "Elise": "엘리스",
    "Ghibli": "기블리", "Quattroporte": "콰트로포르테", "GranTurismo": "그란투리스모",
    "Levante": "르반떼", "Grecale": "그레칼레", "Coupe": "쿠페",
    "Ghost": "고스트", "Cullinan": "컬리넌", "Phantom": "팬텀", "Wraith": "레이스",
    "Cayenne": "카이엔", "Macan": "마칸", "Panamera": "파나메라", "Boxster": "박스터",
    "Cayman": "카이맨", "Taycan": "타이칸", "Carrera": "카레라",
    # 포드 / 링컨 / 머큐리
    "Mustang": "머스탱", "Expedition": "익스페디션", "Explorer": "익스플로러", "Bronco": "브롱코",
    "Fusion": "퓨전", "Focus": "포커스", "Excursion": "익스커전", "Transit": "트랜짓",
    "Transit-350": "트랜짓-350", "Transit-250": "트랜짓-250", "Edge": "엣지", "Shelby": "쉘비",
    "Escape": "이스케이프", "Ranger": "레인저", "Maverick": "매버릭", "Thunderbird": "썬더버드",
    "Taurus": "토러스", "Utility": "익스플로러 폴리스 인터셉터", "Flex": "플렉스", "C-Max": "C-맥스",
    "EcoSport": "에코스포츠", "Fiesta": "피에스타",
    "Navigator": "네비게이터", "Nautilus": "노틸러스", "Aviator": "에비에이터",
    "Corsair": "코세어", "Mark": "마크", "Marauder": "머로더", "Capri": "카프리",
    # 혼다 / 토요타 / 닛산 / 마쓰다 / 미쓰비시 / 스바루 / 사이언 / 인피니티 / 렉서스
    "Civic": "시빅", "Accord": "어코드", "Pilot": "파일럿", "Odyssey": "오딧세이",
    "Ridgeline": "릿지라인", "Element": "엘리먼트", "Passport": "패스포트", "Clarity": "클래리티",
    "Crosstour": "크로스투어", "Fit": "피트", "Insight": "인사이트", "Prelude": "프렐류드",
    "Highlander": "하이랜더", "4Runner": "포러너", "Tundra": "툰드라", "Camry": "캠리",
    "Sequoia": "세쿼이아", "Tacoma": "타코마", "Land Cruiser": "랜드크루저", "Avalon": "아발론",
    "Corolla": "코롤라", "FJ": "FJ 크루저", "Prius": "프리우스", "Supra": "수프라",
    "Sienna": "시에나", "Matrix": "매트릭스", "Mirai": "미라이", "Yaris": "야리스",
    "Celica": "셀리카", "Venza": "벤자",
    "Armada": "아르마다", "Pathfinder": "패스파인더", "Titan": "타이탄", "Rogue": "로그",
    "Altima": "알티마", "Maxima": "맥시마", "Murano": "무라노", "Frontier": "프론티어",
    "Juke": "쥬크", "Leaf": "리프", "Xterra": "엑스테라", "Versa": "버사", "Kicks": "킥스",
    "Cube": "큐브", "Pickup": "픽업", "Quest": "퀘스트", "Sentra": "센트라",
    "Mazda6": "마쓰다6", "Mazda3": "마쓰다3", "MazdaSpeed": "마쓰다스피드",
    "MazdaSpeed3": "마쓰다스피드3", "Protege": "프로테제",
    "Lancer": "랜서", "Eclipse": "이클립스", "Outlander": "아웃랜더", "Mirage": "미라주",
    "Montero": "몬테로", "Impreza": "임프레자", "Outback": "아웃백", "Ascent": "어센트",
    "Forester": "포레스터", "Crosstrek": "크로스트렉", "Legacy": "레거시", "Baja": "바하",
    # 메르세데스-벤츠
    "E-Class": "E-클래스", "C-Class": "C-클래스", "S-Class": "S-클래스", "SL-Class": "SL-클래스",
    "GL-Class": "GL-클래스", "G-Class": "G-클래스", "CLA-Class": "CLA-클래스",
    "SLK-Class": "SLK-클래스", "CLK-Class": "CLK-클래스", "CLS-Class": "CLS-클래스",
    "A-Class": "A-클래스", "M-Class": "M-클래스", "GLA-Class": "GLA-클래스",
    "GLK-Class": "GLK-클래스", "R-Class": "R-클래스", "Metris": "메트리스", "Maybach": "마이바흐",
    # 기타
    "Revero": "레베로", "Air": "에어", "Cooper": "쿠퍼", "Countryman": "컨트리맨",
    "Hardtop": "하드탑", "Convertible": "컨버터블", "Clubman": "클럽맨", "Type 57": "타입 57",
    "Prowler": "프라울러", "Firebird": "파이어버드", "Solstice": "솔스티스",
    "Sky": "스카이", "Vue": "뷰", "Model Y": "모델 Y", "Model 3": "모델 3", "Model S": "모델 S",
    "Model X": "모델 X", "Golf": "골프", "Jetta": "제타", "Arteon": "아테온", "Atlas": "아틀라스",
    "Beetle": "비틀", "New Beetle": "뉴 비틀", "Passat": "파사트", "Touareg": "투아렉",
    "Eurovan": "유로밴", "Routan": "루탄", "Tiguan": "티구안", "Eos": "이오스", "e-Golf": "e-골프",
    "ForTwo": "포투",
}

# 같은 영문 모델명이 브랜드마다 다른 차를 뜻하는 경우
MODEL_KO_BY_BRAND = {
    ("Chrysler", "Town"): "타운앤컨트리",
    ("Lincoln", "Town"): "타운카",
    ("Lincoln", "Continental"): "컨티넨탈",
    ("Lincoln", "LS"): "LS",
    ("Mercedes-Benz", "Maybach"): "마이바흐(벤츠)",
}


def brand_ko(brand):
    """영문 브랜드 -> 한국어 표시명 (사전에 없으면 영문 그대로)"""
    return BRAND_KO.get(brand, brand)


def model_ko(brand, model):
    """영문 대표 모델명 -> 한국어 표시명 (사전에 없으면 영문 그대로)"""
    return MODEL_KO_BY_BRAND.get((brand, model), MODEL_KO.get(model, model))
