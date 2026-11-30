import hashlib, math, random
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Food Rescue", page_icon="🍲", layout="wide")

# ---------- animated background ----------
st.markdown(
    """
    <style>
    @keyframes flow {
        0%   { background-position: 0% 50%; }
        50%  { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    .stApp {
        background: linear-gradient(120deg, #e8f5e9, #fff8e1, #ffe9d6, #e3f4ea, #fff3cd);
        background-size: 400% 400%;
        animation: flow 18s ease infinite;
    }
    [data-testid="stSidebar"] { background: rgba(255,255,255,0.55); backdrop-filter: blur(6px); }
    [data-testid="stHeader"] { background: transparent; }
    @media (prefers-reduced-motion: reduce) { .stApp { animation: none; } }
    </style>
    """,
    unsafe_allow_html=True,
)
ss = st.session_state


def t(en, hi):
    return hi if ss.get("lang") == "hi" else en


# ---------- demo data (fictional city; replace with your own) ----------
AREAS = {  # name: (hindi, lat, lon)
    "Old Market": ("पुराना बाज़ार", 28.6562, 77.2310),
    "Railway Station": ("रेलवे स्टेशन", 28.6420, 77.2190),
    "Civil Lines": ("सिविल लाइन्स", 28.6800, 77.2250),
    "North Colony": ("उत्तर कॉलोनी", 28.7000, 77.2000),
    "Riverside": ("रिवरसाइड", 28.6300, 77.2500),
}
DEPOT = (28.6600, 77.2300)
FOODS = {  # safe hours, hindi
    "Cooked meals": (4, "पका हुआ खाना"),
    "Bakery items": (12, "बेकरी का सामान"),
    "Fruits & veg": (24, "फल और सब्ज़ियाँ"),
    "Packaged food": (72, "पैक्ड खाना"),
}
STATUS = {"Available": "उपलब्ध", "Assigned": "असाइन", "Delivered": "पहुँचा दिया"}

ss.setdefault("lang", "en")
ss.setdefault("route", None)
ss.setdefault("recipients", [
    {"name": "Asha Night Shelter", "area": "Railway Station", "people": 60},
    {"name": "Riverside Community Kitchen", "area": "Riverside", "people": 40},
    {"name": "Anand Basti", "area": "North Colony", "people": 80},
])
ss.setdefault("donations", [
    {"id": 1, "donor": "Hotel Saffron", "food": "Cooked meals", "qty": 40, "area": "Civil Lines", "hours": 1.0, "status": "Available", "to": ""},
    {"id": 2, "donor": "Sharma Wedding Hall", "food": "Cooked meals", "qty": 120, "area": "Old Market", "hours": 2.0, "status": "Available", "to": ""},
    {"id": 3, "donor": "City Bakery", "food": "Bakery items", "qty": 30, "area": "Railway Station", "hours": 5.0, "status": "Delivered", "to": "Asha Night Shelter"},
])


def label(area):
    return AREAS[area][0] if ss.lang == "hi" else area


def coord(area):
    return AREAS[area][1], AREAS[area][2]


def km(a, b):
    p = math.pi / 180
    h = 0.5 - math.cos((b[0] - a[0]) * p) / 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * (1 - math.cos((b[1] - a[1]) * p)) / 2
    return 12742 * math.asin(math.sqrt(h))


# ---------- AI feature 1: food safety check ----------
def safety(food, hours, photo):
    base = FOODS[food][0]
    left = base - hours
    fresh = 100
    if photo:  # demo stand-in for a vision model: deterministic score from the image
        fresh = 70 + int(hashlib.md5(photo.getvalue()).hexdigest(), 16) % 31
    score = max(0, min(100, left / base * 100)) * fresh / 100
    verdict = "unsafe" if left <= 0 else "urgent" if score < 40 else "safe"
    return left, score, verdict


# ---------- AI feature 2: nearest recipient + shortest route ----------
def plan():
    pend = [d for d in ss.donations if d["status"] == "Available"]
    pos, stops, total = DEPOT, [], 0.0
    while pend:
        d = min(pend, key=lambda x: km(pos, coord(x["area"])))
        pend.remove(d)
        pool = [r for r in ss.recipients if r["people"] >= d["qty"]] or ss.recipients
        r = min(pool, key=lambda x: km(coord(d["area"]), coord(x["area"])))
        dist = km(pos, coord(d["area"])) + km(coord(d["area"]), coord(r["area"]))
        total += dist
        pos = coord(r["area"])
        d["status"], d["to"] = "Assigned", r["name"]
        stops.append({"donor": d["donor"], "d_area": d["area"], "to": r["name"], "r_area": r["area"], "km": round(dist, 1)})
    return stops, round(total, 1)


# ---------- AI feature 3: next-day demand forecast ----------
def forecast():
    rnd = random.Random(7)
    days = pd.date_range(end=pd.Timestamp.today().normalize(), periods=14)
    meals = [70 + (25 if d.weekday() >= 5 else 0) + rnd.randint(-8, 8) for d in days]
    df = pd.DataFrame({"meals": meals}, index=days)
    tomorrow = days[-1] + pd.Timedelta(days=1)
    same_day = df[df.index.weekday == tomorrow.weekday()].meals.mean()
    pred = round(0.6 * same_day + 0.4 * df.meals[-7:].mean())
    return df, tomorrow, pred


# ---------- views ----------
def donor_view():
    st.subheader(t("Donate surplus food", "बचा हुआ खाना दान करें"))
    c1, c2 = st.columns(2)
    with c1:
        donor = st.text_input(t("Your name / organisation", "आपका नाम / संस्था"), "Hotel Saffron")
        food = st.selectbox(t("Food type", "खाने का प्रकार"), list(FOODS), format_func=lambda k: FOODS[k][1] if ss.lang == "hi" else k)
        qty = st.number_input(t("Portions", "कितने लोगों का खाना"), 1, 500, 30)
        hours = st.slider(t("Hours since cooked", "बने हुए कितने घंटे हुए"), 0.0, 12.0, 1.0, 0.5)
        area = st.selectbox(t("Pickup area", "उठाने की जगह"), list(AREAS), format_func=label)
    with c2:
        photo = st.file_uploader(t("Food photo (AI safety check)", "खाने की फोटो (AI सुरक्षा जाँच)"), type=["jpg", "jpeg", "png"])
        if photo:
            st.image(photo, width=220)
        left, score, verdict = safety(food, hours, photo)
        st.progress(int(score), text=t(f"Freshness score: {int(score)}/100", f"ताज़गी स्कोर: {int(score)}/100"))
        if verdict == "unsafe":
            st.error(t("Not safe to donate. Please discard.", "दान के लिए सुरक्षित नहीं है। कृपया फेंक दें।"))
        elif verdict == "urgent":
            st.warning(t(f"Deliver urgently, about {left:.1f} h left.", f"जल्दी पहुँचाएँ, लगभग {left:.1f} घंटे बचे हैं।"))
        else:
            st.success(t(f"Safe for about {left:.1f} more hours.", f"लगभग {left:.1f} घंटे और सुरक्षित है।"))
    if st.button(t("Submit donation", "दान जमा करें"), type="primary", disabled=verdict == "unsafe"):
        ss.donations.append({"id": len(ss.donations) + 1, "donor": donor or "Anonymous", "food": food, "qty": int(qty), "area": area, "hours": hours, "status": "Available", "to": ""})
        st.toast(t("Donation submitted", "दान जमा हो गया"))


def muni_view():
    tab1, tab2 = st.tabs([t("Dispatch", "डिस्पैच"), t("Demand forecast (AI)", "माँग का अनुमान (AI)")])
    with tab1:
        rows = [{t("ID", "क्रमांक"): d["id"], t("Donor", "दानकर्ता"): d["donor"], t("Portions", "मात्रा"): d["qty"],
                 t("Pickup", "उठाने की जगह"): label(d["area"]),
                 t("Status", "स्थिति"): STATUS[d["status"]] if ss.lang == "hi" else d["status"],
                 t("Deliver to", "किसे दिया"): d["to"]} for d in ss.donations]
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        if st.button(t("Assign nearest & plan shortest route (AI)", "सबसे पास में असाइन करें और छोटा रूट बनाएँ (AI)"), type="primary"):
            ss.route = plan()
            st.rerun()
        if ss.route:
            stops, total = ss.route
            st.metric(t("Total route distance", "कुल रूट दूरी"), f"{total} km")
            for i, s in enumerate(stops, 1):
                st.write(f"{i}. {s['donor']} ({label(s['d_area'])}) → {s['to']} ({label(s['r_area'])}) · {s['km']} km")
            pts = [{"lat": DEPOT[0], "lon": DEPOT[1]}]
            for s in stops:
                pts += [{"lat": coord(s["d_area"])[0], "lon": coord(s["d_area"])[1]}, {"lat": coord(s["r_area"])[0], "lon": coord(s["r_area"])[1]}]
            st.map(pd.DataFrame(pts))
        assigned = [d for d in ss.donations if d["status"] == "Assigned"]
        if assigned:
            sel = st.selectbox(t("Mark as delivered", "पहुँचा दिया चिह्नित करें"), [d["id"] for d in assigned])
            if st.button(t("Confirm delivery", "डिलीवरी पक्की करें")):
                next(d for d in ss.donations if d["id"] == sel)["status"] = "Delivered"
                st.rerun()
    with tab2:
        df, tomorrow, pred = forecast()
        st.metric(t(f"Expected need on {tomorrow:%a %d %b}", f"{tomorrow:%d %b} को अनुमानित ज़रूरत"), t(f"{pred} meals", f"{pred} लोगों का खाना"))
        chart = df.copy()
        chart.loc[tomorrow] = pred
        st.line_chart(chart)
        tot = sum(r["people"] for r in ss.recipients)
        split = pd.DataFrame({"meals": [round(pred * r["people"] / tot) for r in ss.recipients]}, index=[r["name"] for r in ss.recipients])
        st.caption(t("Suggested split by recipient", "प्राप्तकर्ता के अनुसार सुझाया बँटवारा"))
        st.bar_chart(split)
        st.caption(t("Demo model: blends same-weekday average with the last 7 days.", "डेमो मॉडल: पिछले हफ़्तों के उसी वार का औसत और पिछले 7 दिनों का औसत मिलाता है।"))


def need_view():
    st.subheader(t("Find food near you", "अपने पास खाना खोजें"))
    with st.expander(t("New here? Register", "नए हैं? रजिस्टर करें")):
        n = st.text_input(t("Name / shelter", "नाम / शेल्टर"))
        p = st.number_input(t("People to feed", "कितने लोग"), 1, 500, 5)
        a = st.selectbox(t("Your area", "आपका इलाका"), list(AREAS), format_func=label, key="reg_area")
        if st.button(t("Register", "रजिस्टर करें")) and n:
            ss.recipients.append({"name": n, "area": a, "people": int(p)})
            st.rerun()
    me = st.selectbox(t("I am", "मैं हूँ"), [r["name"] for r in ss.recipients])
    mine = next(r for r in ss.recipients if r["name"] == me)
    avail = sorted([d for d in ss.donations if d["status"] == "Available"], key=lambda d: km(coord(d["area"]), coord(mine["area"])))
    if not avail:
        st.info(t("No food available right now. Check back soon.", "अभी कोई खाना उपलब्ध नहीं है। थोड़ी देर बाद देखें।"))
    for d in avail:
        with st.container(border=True):
            dist = km(coord(d["area"]), coord(mine["area"]))
            food = FOODS[d["food"]][1] if ss.lang == "hi" else d["food"]
            st.write(f"**{d['donor']}** · {food} · {d['qty']} {t('portions', 'लोगों का')} · {label(d['area'])} · {dist:.1f} km")
            if st.button(t("Claim this food", "यह खाना लें"), key=f"claim{d['id']}"):
                d["status"], d["to"] = "Assigned", me
                st.rerun()


# ---------- layout ----------
ss.lang = "hi" if st.sidebar.radio("Language / भाषा", ["English", "हिन्दी"]) == "हिन्दी" else "en"
ROLES = {"donor": t("Donor", "दानकर्ता"), "muni": t("Municipal Corporation", "नगर निगम"), "need": t("Person in need", "ज़रूरतमंद")}
role = st.sidebar.radio(t("I am a", "मैं हूँ"), list(ROLES), format_func=ROLES.get)

st.title("🍲 " + t("Food Rescue", "फूड रेस्क्यू"))
st.caption(t("Surplus food from donors, moved by the municipal corporation, to people who need it.", "दानकर्ताओं का बचा खाना, नगर निगम के ज़रिए, ज़रूरतमंदों तक।"))
m1, m2, m3 = st.columns(3)
m1.metric(t("Donations", "कुल दान"), len(ss.donations))
m2.metric(t("Portions waiting", "इंतज़ार में खाना"), sum(d["qty"] for d in ss.donations if d["status"] == "Available"))
m3.metric(t("Portions delivered", "पहुँचा खाना"), sum(d["qty"] for d in ss.donations if d["status"] == "Delivered"))

{"donor": donor_view, "muni": muni_view, "need": need_view}[role]()
