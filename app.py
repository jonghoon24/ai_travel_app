import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

_ = load_dotenv()

DEFAULT_MODEL = "gpt-5.4-mini"

client = OpenAI()

st.set_page_config(
    page_title="AI 여행 도우미",
    page_icon="✈️",
)

MONTHS = [
    "1월", "2월", "3월", "4월", "5월", "6월",
    "7월", "8월", "9월", "10월", "11월", "12월",
]

STYLES = ["맛집", "자연", "문화/역사", "쇼핑", "액티비티", "힐링", "사진 스팟"]


class Weather(BaseModel):
    climate_summary: str
    expected_conditions: str
    avg_temp_high_c: int
    avg_temp_low_c: int


class Budget(BaseModel):
    accommodation_per_night: str
    meal_per_day: str
    transportation_per_day: str
    attractions_per_day: str
    total_range: str
    notes: str


class Place(BaseModel):
    name: str
    summary: str
    tips: list[str]


class DayPlan(BaseModel):
    day: int
    theme: str
    morning: str
    afternoon: str
    evening: str


class TravelGuide(BaseModel):
    destination_summary: str
    best_season: str
    weather: Weather
    budget: Budget
    restaurants: list[Place]
    attractions: list[Place]
    hidden_gems: list[Place]
    sample_itinerary: list[DayPlan]


def generate_travel_guide(destination, styles, duration, travel_month, request):
    styles_text = ", ".join(styles) or "특별한 선호 없음"
    request_text = request.strip() or "없음"

    prompt = f"""
    당신은 여행 정보 큐레이션 AI입니다.
    사용자가 자유롭게 참고할 수 있도록, 딱딱한 일정표가 아니라 '추천 큐레이션' 형식으로 정보를 정리해 주세요.

    [사용자 정보]
    - 여행지: {destination}
    - 여행 스타일: {styles_text}
    - 여행 기간: {duration}박 {duration + 1}일
    - 출발 예정 시기: {travel_month}
    - 추가 요청: {request_text}

    [웹 검색 활용 방법]
    - 공식 관광청 하나에만 의존하지 말고, 현지 리뷰·여행 커뮤니티·최근 기사 등 서로 다른 출처를 교차 참고하세요.
    - 여러 출처에서 공통적으로 언급되는 장소를 우선 추천하세요.
    - 실제로 존재하고 최근 정보가 확인되는 장소만 포함하세요.

    [작성 지침]
    - 모든 범위는 하이픈(-)으로 작성. 예: "8-15만원", "4월 말-5월 초", "20-25°C". ~ 사용 금지.
    - 모든 텍스트는 한국어로 작성.
    - restaurants / attractions / hidden_gems: 각각 5개씩 추천.
      - hidden_gems는 '조금 덜 유명한 관광지'가 아니라, 현지인이나 재방문 여행자 사이에서
        언급되는 곳을 찾을 것.
    - Place:
      - summary: 설명과 추천 이유를 자연스럽게 1~2문장으로 합친 요약. 식당의 경우 어떤 요리 종류를 제공하는지 간단하게 설명.
      - tips: 방문 시간대, 웨이팅, 교통 등 실용적인 팁 2~3개.
    - Weather:
      - climate_summary: 전반적인 기후 특성을 1~2문장으로.
      - expected_conditions: '{travel_month}' 예상 날씨를 1~2문장으로.
      - avg_temp_high_c / avg_temp_low_c: '{travel_month}'의 **평년 최고/최저 기온 정수(°C)**.
    - Budget: 1인 기준, 원화(KRW). **단일 숫자 금지, 반드시 범위로**. 예: "8-15만원", "1-3만원".
      - accommodation_per_night는 1박 기준, meal_per_day / transportation_per_day / attractions_per_day는 하루 기준 비용.
      - total_range는 기간 전체 총액 범위. 반드시 금액 범위만 작성하고, 여행 기간이나 설명 문구는 포함하지 말 것.
      - notes에 "시즌/환율/개인 소비에 따라 달라질 수 있으니 참고용"임을 반드시 명시.
    - sample_itinerary: {duration + 1}일 분량의 **참고용 샘플 일정**.
      - 표 형식으로 표시되므로 **모든 텍스트를 매우 간결**하게 작성할 것.
      - 실제 고정 일정이 아니라, "이 여행지에서 하루를 이렇게 보낼 수도 있다"는 감을 주는 예시.
      - 각 날마다:
        - day: 1부터 시작하는 일차
        - theme: 그 날의 테마. **10자 이내의 짧은 문구**. 예: "구시가지 탐방", "자연·힐링"
        - morning / afternoon / evening: **30자 이내의 짧은 구문 1~2개**로 활동 요약.
          예시:
            morning: "브릭레인 베이글에서 솔트비프 아침"
            afternoon: "테이트 모던 관람 · 밀레니엄 브리지 산책"
            evening: "보로 마켓에서 저녁 · 펍에서 에일 한 잔"
      - 동선이 자연스럽게 같은 지역끼리 묶을 것.
      - 위에서 추천한 restaurants / attractions / hidden_gems의 장소를 자연스럽게 녹여낼 것.
    """

    response = client.responses.parse(
        model=DEFAULT_MODEL,
        input=prompt,
        tools=[{"type": "web_search"}],
        text_format=TravelGuide,
        reasoning={"effort": "low"},
    )

    print(response.usage.input_tokens)
    print(response.usage.output_tokens)

    return response.output_parsed


def render_place_card(place):
    label = f"📍 {place.name}  ·  {place.summary}"
    with st.expander(label):
        for tip in place.tips:
            st.write(f"💡 {tip}")


def render_summary_metrics(guide, travel_month, duration):
    weather = guide.weather
    trip_days = duration + 1

    col1, col2, col3 = st.columns(3)
    col1.metric("📅 기간", f"{duration}박 {trip_days}일")
    col2.metric(
        f"🌡️ {travel_month} 기온",
        f"{weather.avg_temp_low_c}-{weather.avg_temp_high_c}°C",
    )
    col3.metric("💰 예상 예산 (1인)", guide.budget.total_range)


def render_weather_card(weather, travel_month):
    with st.container(border=True):
        st.subheader("🌤️ 날씨")
        st.caption(weather.climate_summary)

        st.write(f"{travel_month} 예상")
        st.caption(weather.expected_conditions)


def render_budget_card(budget):
    with st.container(border=True):
        st.subheader("💰 예산 상세 (1인 기준)")

        st.write(f"🏨 숙박 (1박): {budget.accommodation_per_night}")
        st.write(f"🍽️ 식사 (하루): {budget.meal_per_day}")
        st.write(f"🚃 교통 (하루): {budget.transportation_per_day}")
        st.write(f"🎟️ 관광 / 입장료 (하루): {budget.attractions_per_day}")

        st.warning(budget.notes)


def render_curation(guide):
    st.subheader("🧭 큐레이션")
    st.caption("각 장소를 클릭하면 방문 팁이 펼쳐져요.")

    tab_food, tab_spot, tab_hidden = st.tabs(["🍜 맛집", "📍 관광지", "💎 숨은 명소"])
    with tab_food:
        for p in guide.restaurants:
            render_place_card(p)
    with tab_spot:
        for p in guide.attractions:
            render_place_card(p)
    with tab_hidden:
        for p in guide.hidden_gems:
            render_place_card(p)


def render_itinerary(guide):
    st.subheader("🗓️ 참고용 샘플 일정")
    st.caption(
        "실제 일정이 아니라 '이렇게 보낼 수도 있어요'라는 감을 드리기 위한 예시예요. "
        "원하는 대로 자유롭게 바꿔 보세요."
    )

    rows = [
        {
            "일자": f"Day {d.day}",
            "🎯 테마": d.theme,
            "🌅 오전": d.morning,
            "☀️ 오후": d.afternoon,
            "🌙 저녁": d.evening,
        }
        for d in guide.sample_itinerary
    ]
    st.table(rows)


def render_guide(guide, destination, travel_month, duration):
    st.divider()
    st.subheader(f"🌍 {destination} 여행 가이드")
    st.write(guide.destination_summary)
    st.caption(f"📅 추천 시즌: {guide.best_season}")

    render_summary_metrics(guide, travel_month, duration)

    col1, col2 = st.columns(2)
    with col1:
        render_weather_card(guide.weather, travel_month)
    with col2:
        render_budget_card(guide.budget)

    render_curation(guide)
    render_itinerary(guide)

    st.caption("⚠️ AI가 생성한 정보는 참고용이에요. 영업시간·가격은 방문 전에 꼭 확인해 주세요.")


st.title("AI 여행 도우미 ✈️")
st.caption(
    "여행지를 알려주시면 맛집 · 관광지 · 날씨 · 예산까지 AI가 한 번에 정리해 드려요."
)

with st.form("travel_form"):
    col1, col2 = st.columns(2)
    with col1:
        destination = st.text_input(
            "여행지",
            placeholder="예: 교토, 방콕, 제주",
        )
        duration = st.number_input(
            "여행 기간 (박)",
            min_value=1,
            max_value=20,
            value=3,
        )
    with col2:
        travel_month = st.selectbox(
            "출발 시기",
            options=MONTHS,
        )
        styles = st.multiselect(
            "여행 스타일",
            options=STYLES,
        )

    request = st.text_area(
        "추가 요청 (선택)",
        placeholder="예: 비건 식당 위주로 / 아이랑 같이 / 대중교통 중심",
        height=80,
    )

    submitted = st.form_submit_button("AI 여행 가이드 만들기 ✨")

if submitted:   
    guide = generate_travel_guide(
        destination=destination,
        styles=styles,
        duration=duration,
        travel_month=travel_month,
        request=request,
    )

    render_guide(guide, destination, travel_month, duration)
else:
    st.info("위의 폼을 채우고 **AI 여행 가이드 만들기**를 눌러 보세요.")
