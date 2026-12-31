import streamlit as st
import requests
import pandas as pd
import json
import re
import time

st.set_page_config(page_title="Steam 遊戲評論與情報分析器", page_icon="🎮", layout="wide")
st.title("🎮 Steam 遊戲評論與官方情報分析工具")
st.markdown("輸入**遊戲中英文名稱**（或 App ID），自動搜尋對應遊戲、即時在線人數、官方公告與玩家真實口碑！")

DEMO_REVIEWS = [
    {"voted_up": True, "author": {"playtime_forever": 3420}, "review": "美術與戰鬥打擊感堪稱頂級，Boss 戰設計非常有挑戰性，每個章節的過場動畫都讓人驚豔！"},
    {"voted_up": True, "author": {"playtime_forever": 5100}, "review": "劇情深度很夠，配樂跟環境氛圍營造極佳，雖然部分地圖沒有小地圖容易迷路，但整體瑕不掩瑜。"},
    {"voted_up": False, "author": {"playtime_forever": 95}, "review": "優化太差了，一進戰鬥就嚴重掉幀閃退，建議等官方發布效能補丁再入手。"},
    {"voted_up": True, "author": {"playtime_forever": 2880}, "review": "難度適中，技能樹可以隨時免費重置這點非常人性化，對動作遊戲新手很友善。"},
    {"voted_up": False, "author": {"playtime_forever": 4800}, "review": "後期關卡明顯趕工，空氣牆太多嚴重影響探索體驗，希望後續更新能改善地圖引導。"}
]

def search_games_by_name(keyword):
    clean_kw = str(keyword).strip()
    if not clean_kw:
        return []
    if clean_kw.isdigit():
        return [{"id": int(clean_kw), "name": f"直接指定 App ID: {clean_kw}"}]
    
    url = "https://" + "store." + "steam" + "powered" + ".com/api/store" + "search/"
    params = {"term": clean_kw, "l": "tchinese", "cc": "TW"}
    try:
        res = requests.get(url, params=params, timeout=5).json()
        items = res.get("items", [])
        return [{"id": item["id"], "name": item["name"]} for item in items[:10]]
    except Exception:
        return []

with st.sidebar:
    st.header("⚙️ 搜尋與資料源設定")
    search_query = st.text_input("🔍 輸入遊戲名稱 (或 App ID)", value="黑神話：悟空", help="支援繁中、簡中、英文遊戲名稱，或直接輸入純數字 ID")
    
    matched_games = search_games_by_name(search_query)
    if matched_games:
        selected_game = st.selectbox(
            "🎯 請確認目標遊戲：",
            options=matched_games,
            format_func=lambda x: f"{x['name']} (ID: {x['id']})"
        )
        app_id = str(selected_game["id"])
    else:
        st.warning("⚠️ 找不到相關遊戲，請嘗試更換關鍵字或直接輸入數字 App ID。")
        app_id = "2358720"

    data_source = st.radio("評論資料來源", ["🌐 線上即時抓取 (Steam API)", "📦 內建範例資料庫 (Demo 模式)"], index=0)
    lang_mode = st.selectbox(
        "評論語言範圍",
        ["chinese_only", "all_languages"],
        format_func=lambda x: "🇹🇼 繁體＋簡體中文評論 (推薦)" if x == "chinese_only" else "🌍 全球所有語言評論",
        disabled=(data_source.startswith("📦"))
    )
    filter_options = list((0, 1))
    review_filter = st.selectbox(
        "評論排序方式",
        filter_options,
        format_func=lambda x: "🔥 綜合最相關 (Helpful)" if x == 0 else "🕒 最新發布評論 (Recent)",
        disabled=(data_source.startswith("📦"))
    )
    num_reviews = st.slider("抓取評論數量", 50, 200, 100, 50, disabled=(data_source.startswith("📦")))
    analyze_btn = st.button("🚀 開始抓取並分析", type="primary", use_container_width=True)

def fetch_game_metadata(app_id):
    clean_id = str(app_id).strip()
    url = "https://" + "store." + "steam" + "powered" + ".com/api/app" + "details"
    try:
        res = requests.get(url, params={"appids": clean_id, "l": "tchinese"}, timeout=5).json()
        app_data = res.get(clean_id, {})
        if app_data.get("success") and "data" in app_data:
            info = app_data["data"]
            return {"name": info.get("name", f"App ID: {clean_id}"), "header_image": info.get("header_image", ""), "short_description": info.get("short_description", "")}
    except Exception:
        pass
    return {"name": f"App ID: {clean_id}", "header_image": "", "short_description": ""}

def fetch_steam_web_api(app_id):
    base_api = "https://" + "api." + "steampowered" + ".com"
    online_players, news_list = "無法取得", []
    try:
        res_p = requests.get(f"{base_api}/ISteamUserStats/GetNumberOfCurrentPlayers/v1/", params={"appid": str(app_id).strip()}, timeout=5).json()
        if res_p.get("response", {}).get("result") == 1:
            online_players = f"{res_p['response']['player_count']:,} 人"
    except Exception:
        pass
    try:
        res_n = requests.get(f"{base_api}/ISteamNews/GetNewsForApp/v2/", params={"appid": str(app_id).strip(), "count": 3, "maxlength": 150, "feeds": "steam_community_announcements", "l": "tchinese"}, timeout=5).json()
        news_list = res_n.get("appnews", {}).get("newsitems", [])
    except Exception:
        pass
    return online_players, news_list

def fetch_steam_reviews(app_id, total_target, sort_filter, lang_mode):
    clean_id = str(app_id).strip()
    url = "https://" + "api." + "steampowered" + ".com/IUserReviewsService/GetAppReviews/v1/"
    all_reviews, cursor = [], "*"
    target_langs = ["tchinese", "schinese"] if lang_mode == "chinese_only" else ["all"]
    
    for page_idx in range(max(1, total_target // 100)):
        payload = {
            "appid": int(clean_id),
            "filter": sort_filter,
            "languages": target_langs,
            "day_range": 0,
            "cursor": cursor,
            "num_per_page": 100,
            "purchase_type": 0
        }
        try:
            response = requests.get(url, params={"input_json": json.dumps(payload)}, timeout=10)
            if response.status_code != 200:
                st.warning(f"⚠️ 無法取得評論（狀態碼：{response.status_code}）")
                break
            res_body = response.json().get("response", {})
            batch = res_body.get("reviews", [])
            if not batch:
                if page_idx == 0:
                    st.info("💡 此遊戲在目前篩選條件下暫無評論（可嘗試將左側「評論語言範圍」切換為「🌍 全球所有語言評論」）。")
                break
            all_reviews.extend(batch)
            cursor = res_body.get("cursor", "")
            if not cursor or len(all_reviews) >= total_target:
                break
            time.sleep(0.5)
        except Exception as e:
            st.error(f"API 抓取異常：{e}")
            break
    return all_reviews[:total_target]

if analyze_btn:
    with st.spinner("正在辨識遊戲資訊並抓取玩家評論..."):
        game_meta = fetch_game_metadata(app_id)
        online_players, news_list = fetch_steam_web_api(app_id)
        reviews = DEMO_REVIEWS if data_source.startswith("📦") else fetch_steam_reviews(app_id, num_reviews, review_filter, lang_mode)

    st.divider()
    c1, c2 = st.columns([1, 2.5])
    with c1:
        if game_meta["header_image"]:
            st.image(game_meta["header_image"], use_container_width=True)
    with c2:
        st.header(f"🕹️ {game_meta['name']}")
        st.caption(f"Steam App ID: `{str(app_id).strip()}`")
        if game_meta["short_description"]:
            st.write(game_meta["short_description"])

    if news_list:
        with st.expander("📢 查看 Steam 官方最新改版與新聞公告", expanded=False):
            for item in news_list:
                st.markdown(f"**• {item.get('title')}** *(來源：{item.get('feedlabel')})*")

    if reviews:
        df = pd.DataFrame([{
            "評價": "👍 推薦" if r.get("voted_up") else "👎 不推薦",
            "is_positive": bool(r.get("voted_up")),
            "has_chinese": bool(re.search(r'[\u4e00-\u9fff]', str(r.get("review", "")))),
            "遊玩時數(小時)": round((r.get("author", {}).get("playtime_forever", 0) if isinstance(r.get("author"), dict) else 0) / 60, 1),
            "評論內容": r.get("review", "")
        } for r in reviews])

        df = df.sort_values(by="has_chinese", ascending=False).reset_index(drop=True)

        total = len(df)
        pos_count = int(df["is_positive"].sum())
        neg_count = total - pos_count
        pos_rate = round((pos_count / total) * 100, 1)

        st.subheader(f"📊 《{game_meta['name']}》數據總覽儀表板 (共分析 {total} 則評論)")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("🟢 目前即時在線人數", online_players)
        col2.metric("⭐ 樣本好評率", f"{pos_rate}%")
        col3.metric("👍 推薦數量", f"{pos_count} 則")
        col4.metric("👎 不推薦數量", f"{neg_count} 則")

        st.divider()
        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("📈 好評 vs 負評比例")
            st.bar_chart(pd.DataFrame({"評價類型": ["👍 推薦", "👎 不推薦"], "數量": [pos_count, neg_count]}).set_index("評價類型"))
        with col_right:
            st.subheader("⏱️ 玩家平均遊玩時數分析")
            avg_pos = round(df[df["is_positive"] == True]["遊玩時數(小時)"].mean(), 1)
            avg_neg = round(df[df["is_positive"] == False]["遊玩時數(小時)"].mean(), 1)
            st.info(f"**給好評的玩家** 平均遊玩時數：**{avg_pos if pd.notna(avg_pos) else 0} 小時**")
            st.error(f"**給負評的玩家** 平均遊玩時數：**{avg_neg if pd.notna(avg_neg) else 0} 小時**")

        st.divider()
        st.subheader("🔍 玩家常見討論關鍵字統計")
        keywords = {"優化/效能": r"優化|优化|掉幀|optimization|performance|fps|lag", "閃退/Bug": r"閃退|闪退|bug|crash|freeze", "劇情/故事": r"劇情|剧情|故事|story|plot|lore", "戰鬥/打擊感": r"打擊感|戰鬥|combat|gameplay|fight", "Boss 戰": r"boss|王", "畫面/美術": r"畫面|美術|graphics|visual|art"}
        kw_counts = {k: int(df["評論內容"].str.contains(v, case=False, regex=True).sum()) for k, v in keywords.items()}
        kw_counts = {k: v for k, v in kw_counts.items() if v > 0}
        if kw_counts:
            st.bar_chart(pd.DataFrame(list(kw_counts.items()), columns=["討論主題", "提及次數"]).sort_values(by="提及次數", ascending=False).set_index("討論主題"))

        st.divider()
        st.subheader(f"💬 玩家真實評論明細 (顯示全部 {total} 則)")
        filter_option = st.radio("篩選顯示：", ["全部顯示", "只看 👍 推薦", "只看 👎 不推薦"], horizontal=True)
        display_df = df[df["is_positive"] == True] if filter_option == "只看 👍 推薦" else (df[df["is_positive"] == False] if filter_option == "只看 👎 不推薦" else df)
        st.dataframe(display_df[["評價", "遊玩時數(小時)", "評論內容"]], use_container_width=True, height=400)
