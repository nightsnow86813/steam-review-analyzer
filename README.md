# 🎮 Steam 遊戲評論與官方情報分析工具 (Steam Review & Info Analyzer)

這是一個結合 **Python 資料處理**、**Steam 官方 Web API 串接** 與 **UI/UX 視覺化設計** 的互動式網頁應用程式。使用者只需輸入**遊戲中英文名稱**（或 App ID），即可一站式掌握遊戲資訊、即時在線人數、官方最新改版公告、玩家好評率及常見痛點關鍵字。

## ✨ 核心功能與設計亮點

- **符合直覺的遊戲名稱搜尋 (UI/UX 體驗優化)**：
  - 串接 `storesearch` 與 `appdetails` 介面，支援輸入繁體中文、簡體中文或英文遊戲名稱即時檢索目標遊戲，並自動渲染遊戲封面橫幅與繁中簡介，大幅降低使用者查詢 App ID 的記憶負擔。
- **多維度官方 API 串接與遷移實戰**：
  - **最新評論端點遷移**：因應 Steamworks 官方技術規範變更，將已棄用的舊版商店端點遷移至新版 `IUserReviewsService/GetAppReviews/v1/`，並支援 `languages` 參數精準抓取中文評論與 `cursor` 分頁撈取。
  - **即時情報整合**：同步串接 `ISteamUserStats` 顯示目前即時在線人數，並透過 `ISteamNews` 過濾外部雜訊、僅呈現官方最新改版與活動公告。
- **玩家行為與口碑數據儀表板**：
  - **KPI 關鍵數據總覽**：一目了然呈現樣本總數、好評率與好負評分佈。
  - **遊玩時數交叉比對**：自動計算好評與負評玩家的平均遊玩時數，協助快速判斷負評主因（例如：時數極短多為閃退優化問題；時數極長則多為後期內容或改版爭議）。
  - **中英雙語關鍵字痛點掃描**：透過正規表示式（Regex）聚合統計「優化、閃退、打擊感、劇情」等高頻討論主題。
  - **互動式評論篩選器**：支援依推薦/不推薦狀態快速篩選檢視原始評論明細。
- **雙模式容錯機制 (Fallback Design)**：
  - 內建請求間隔延遲（Rate-limit protection）與「線上即時抓取 / 內建範例資料庫 (Demo 模式)」一鍵切換，確保在任何網路或 API 限制環境下皆能穩定展示分析流程。

## 🛠️ 使用技術

- **程式語言**：Python 3.12+
- **前端互動介面**：Streamlit
- **資料清洗與分析**：Pandas, Regular Expressions (`re`)
- **網路請求與資料格式**：Requests, JSON

## 🚀 本機執行方式

1. 複製專案至本機：
   ```bash
   git clone https://github.com
   cd steam-review-analyzer
   ```
2. 安裝必要套件：
   ```bash
   pip install -r requirements.txt
   ```
3. 啟動應用程式：
   ```bash
   streamlit run app.py
   ```
