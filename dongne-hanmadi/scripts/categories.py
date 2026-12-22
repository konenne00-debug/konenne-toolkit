"""동네 한 마디 — 업종(카테고리) 정의.

32개 생활 업종. 각 항목은 GenRank.com API v2 의 leaf category key 와
사이트에서 쓰는 이름·질문 명사·한 줄 설명을 담는다.
"""

LANGUAGE = "ko"

ATTRIBUTION = "출처: GenRank.com"

# key, 화면 이름, 질문에 쓰는 명사, 한 줄 설명
CATEGORIES = [
    {
        "key": "services-beauty-hair",
        "name": "미용실",
        "query": "미용실",
        "desc": "동네마다 '가장 많이 불린 미용실'이 다릅니다. 서울 23개 구에서 23곳이 모두 달랐습니다.",
    },
    {
        "key": "services-beauty-nails",
        "name": "네일샵",
        "query": "네일샵",
        "desc": "젤네일·네일아트 문의를 많이 받는 동네 네일샵.",
    },
    {
        "key": "services-beauty-skincare",
        "name": "피부관리샵",
        "query": "피부관리실",
        "desc": "여드름·리프팅·웨딩 케어 관리샵.",
    },
    {
        "key": "services-beauty-waxing",
        "name": "왁싱",
        "query": "왁싱샵",
        "desc": "브라질리언·남성·슈가링 왁싱 전문점.",
    },
    {
        "key": "services-beauty-barber",
        "name": "바버샵",
        "query": "바버샵",
        "desc": "페이드컷·다운펌·수염 정리를 하는 남성 전용 바버샵.",
    },
    {
        "key": "services-beauty-spa",
        "name": "스파·마사지",
        "query": "마사지샵",
        "desc": "타이·아로마·발 마사지와 스파.",
    },
    {
        "key": "services-fitness-gyms",
        "name": "헬스장",
        "query": "헬스장",
        "desc": "24시간·여성 전용·PT 가능한 동네 헬스장.",
    },
    {
        "key": "services-fitness-yoga",
        "name": "요가·필라테스",
        "query": "필라테스 스튜디오",
        "desc": "체형 교정·기구 필라테스·요가원.",
    },
    {
        "key": "places-cafes",
        "name": "카페·베이커리",
        "query": "카페",
        "desc": "동네 카페와 베이커리.",
    },
    {
        "key": "places-study-cafes",
        "name": "스터디카페",
        "query": "스터디카페",
        "desc": "수험생·노트북 작업을 위한 스터디카페와 독서실.",
    },
    {
        "key": "services-health-dental",
        "name": "치과",
        "query": "치과",
        "desc": "임플란트·교정·사랑니 발치를 하는 동네 치과.",
    },
    {
        "key": "services-health-oriental",
        "name": "한의원",
        "query": "한의원",
        "desc": "비염·다이어트·교통사고 후유증 한의원.",
    },
    {
        "key": "services-health-dermatology",
        "name": "피부과",
        "query": "피부과",
        "desc": "여드름·기미·리프팅 피부과.",
    },
    {
        "key": "services-health-orthopedics",
        "name": "정형외과",
        "query": "정형외과",
        "desc": "어깨·무릎·허리디스크 정형외과.",
    },
    {
        "key": "services-health-pediatrics",
        "name": "소아과",
        "query": "소아과",
        "desc": "야간 진료·영유아 검진·성장 클리닉 소아과.",
    },
    {
        "key": "services-health-ophthalmology",
        "name": "안과",
        "query": "안과",
        "desc": "안구건조증·라식·백내장 안과.",
    },
    {
        "key": "services-pets-vets",
        "name": "동물병원",
        "query": "동물병원",
        "desc": "24시 응급·고양이 전문·중성화 동물병원.",
    },
    {
        "key": "services-pets-grooming",
        "name": "반려동물 미용",
        "query": "애견 미용실",
        "desc": "가위컷·목욕·출장 미용을 하는 애견 미용실.",
    },
    {
        "key": "services-events-florists",
        "name": "꽃집",
        "query": "꽃집",
        "desc": "꽃다발·꽃바구니·화환 배달 꽃집.",
    },
    {
        "key": "services-events-photography",
        "name": "사진 스튜디오",
        "query": "사진관",
        "desc": "증명사진·가족사진·웨딩 촬영 스튜디오.",
    },
    {
        "key": "services-events-wedding",
        "name": "웨딩홀·플래너",
        "query": "웨딩홀",
        "desc": "웨딩홀·스드메·웨딩플래너.",
    },
    {
        "key": "services-home-cleaning",
        "name": "청소업체",
        "query": "청소업체",
        "desc": "입주 청소·에어컨 분해 청소·정기 청소 업체.",
    },
    {
        "key": "services-auto-repair",
        "name": "자동차 정비소",
        "query": "자동차 정비소",
        "desc": "사설 정비소·엔진오일·브레이크 정비.",
    },
    {
        "key": "services-auto-wash",
        "name": "세차·디테일링",
        "query": "세차장",
        "desc": "손세차·스팀세차·유리막 코팅·PPF.",
    },
    {
        "key": "services-education-english",
        "name": "영어학원",
        "query": "영어학원",
        "desc": "성인 회화·토익·중등 내신 영어학원.",
    },
    {
        "key": "services-education-math",
        "name": "수학학원",
        "query": "수학학원",
        "desc": "초·중·고 수학학원과 공부방.",
    },
    {
        "key": "services-education-driving",
        "name": "운전면허학원",
        "query": "운전면허학원",
        "desc": "운전면허 학원과 장롱면허 도로연수.",
    },
    {
        "key": "services-home-remodeling",
        "name": "인테리어",
        "query": "인테리어 업체",
        "desc": "아파트 인테리어·부분 리모델링·도배.",
    },
    {
        "key": "services-realestate-agents",
        "name": "부동산 중개",
        "query": "부동산 중개업소",
        "desc": "동네 부동산 중개업소와 중개 서비스.",
    },
    {
        "key": "services-professional-accounting",
        "name": "세무회계",
        "query": "세무사",
        "desc": "종합소득세·양도세·기장 세무사.",
    },
    {
        "key": "services-health-checkup",
        "name": "건강검진센터",
        "query": "건강검진센터",
        "desc": "종합검진·내시경·암 검진 센터.",
    },
    {
        "key": "services-care-postpartum",
        "name": "산후조리원",
        "query": "산후조리원",
        "desc": "산후조리원과 산후도우미.",
    },
]

KEYS = [c["key"] for c in CATEGORIES]
BY_KEY = {c["key"]: c for c in CATEGORIES}
