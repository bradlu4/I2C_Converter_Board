---
name: pcb-layout
description: I2C 轉換板的 PCB 佈局、設計規則與打樣流程（KiCad 原理圖匯入 EasyEDA Pro 畫板，送 JLCPCB／LCSC 製作）。只要談到這塊板子的 PCB 就使用：EasyEDA 匯入與命令列操作、網路表比對、疊構、板框、擺件、走線、線寬、阻抗、過孔、鋪銅、接地、DRC、設計規則、Gerber、BOM、CPL、貼片（PCBA）、打樣、下單前檢查、layout 審查，或詢問「接下來怎麼把電路畫成板子」。不用於原理圖選料、電路模擬、韌體或天線設計。
---

# PCB 佈局與打樣（I2C 轉換板）

目標：第一版板子能直接打樣、上電、量測，而且每個佈局決定都查得到依據。

## 先讀什麼

| 任務 | 讀取 |
|---|---|
| 任何佈局、線寬、接地、擺件問題 | [references/board-i2c-converter.md](references/board-i2c-converter.md)：本板限制、網路分類、待決事項 |
| 疊構、阻抗、製程極限、貼片服務 | [references/jlcpcb.md](references/jlcpcb.md)：官方數值與查證日期 |
| EasyEDA 匯入、設計規則設定、命令列操作 | [references/easyeda-flow.md](references/easyeda-flow.md) |
| 出圖、下單前檢查、首次上電 | [references/release-flow.md](references/release-flow.md) |
| 退回 KiCad 畫板（EasyEDA 匯入失敗時） | [references/kicad-fallback.md](references/kicad-fallback.md) |

規格（`docs/spec/spec_v1.1.md`）與 `docs/decisions/` 是最終依據。參考檔只是摘要，兩者不同時以規格為準，並回報差異。

## 原則

- **數值要有來源。** 分清楚「規格／datasheet／板廠官方值」和「估算」。估算要寫明，因為這塊板子的電容與電平餘裕很小，把估算當成保證值會誤導決策。
- **決定權在負責人。** 本專案的規格變更、選料與數值都要核准後才寫入。先提出建議與理由，不要直接改原理圖或規格。核准後同步更新規格、ADR 與 `worklog.md`。
- **同一時間只有一份設計是正本。** 匯入通過比對之前，正本是 KiCad（圖面由 `hardware/kicad/tools/gen_*.py` 產生，要改就改產生程式與 `check_netlist.py`）。負責人確認匯入通過後，正本改為 EasyEDA，KiCad 凍結為 rev A 參考。兩邊同時改會失去唯一可比對的基準。
- **不對外送資料。** 處理本工程只用離線（或半離線）模式；不切換到線上模式、不上傳、不下單、不付款。EasyEDA 的「Order PCB」會直接上傳 Gerber，命令列也有下單函式（`place…Order`），都不可由 Claude 執行。

## 流程

1. **匯入 EasyEDA**：依 easyeda-flow 第 1 節匯入、同步零件資料、比對（2026-12-25 已完成並驗證）。**網路表 0 差異且 BOM 料號正確才往下做**，匯入器會弄錯連線、料號與鋼網。
2. **開工條件**：逐項確認 board 檔的「佈局前待決事項」，依表中「最晚」欄決定能否進入下一步。
3. **設定規則**：用 `set_board.js` 設板框、4 層、net class、差動對與設計規則，數值見 easyeda-flow 第 3 節（2026-12-25 已完成並測試）。
4. **擺件**：機構件 → 轉換器與 4 路取樣點 → AFE → MCU → 電源 → 其餘。作法見 easyeda-flow 第 3a 節。**擺件審查通過才走線**，因為 AFE 節點電容主要由擺件決定，走線救不回來。
5. **走線**：AFE 節點 → USB 差動 → buck 迴路與回授 → 門檻與參考電壓 → 比較器輸出 → 其餘 → 鋪銅。作法與檢查見 easyeda-flow 第 3b 節。走線 v1 已完成並經負責人核准（2026-12-25）。
6. **審查**：DRC 歸零，再人工檢查下節的項目。DRC 只看得到幾何，看不到迴路與回流路徑。
7. **出圖**：依 release-flow 產生製造檔，由使用者下單。rev A 打樣包在 `hardware/fab/revA/`，下單步驟與待確認事項見其中的 `ORDER.md`。

## DRC 抓不到、必須人工確認的項目

- 取樣點分支 < 5 mm：從 I2C 主線的分岔點量到 R1／C1 焊盤，理想是 0（焊盤直接壓在主線上）；取樣點本身要靠近轉換器腳位。軟體只看得到整條網路的長度。
- AFE 節點與切換節點沒有 via；AFE 節點在焊盤以外的走線 ≤ 約 6 mm（EasyEDA 沒有禁用 via 的網路規則，長度也只提示、不擋）。
- AFE 節點與 I2C 焊盤下方的 L2 已挖空、L3 同區淨空，而且沒有其他高速線跨過挖空區。
- 電源線寬：主電流路徑要加寬，分壓與偵測分支可以維持細線。
- USB 差動對與每個 buck 下方的 GND 完整，沒有被走線切斷。
- 每顆 buck 的輸入電容—IC—GND 迴路最小；回授電阻靠近 FB 腳，從輸出電容端取樣。
- 去耦電容的 GND via 緊鄰焊盤，不與其他電容共用。
- 微調電容可用起子調整、轉子端接地；連接器、按鍵、LED 不被擋住。
- 絲印：「A = 低壓側」、排針腳名（J501 與 J503 順序左右相反）、DC jack 極性與電壓範圍、Pin 1、板號與版次。
- 覆銅在匯入或重建後可能改變，每次重建都要重看。
- 自建封裝（RPW0010A、RNM0015A、XFL4020、JZ 微調電容）1:1 列印比對實物。

## 工具

都不連網。會修改檔案的只有 `apply_settings.py --write`（KiCad 專案）與 `easyeda_api/` 的匯入、同步、規則、擺件與走線腳本（EasyEDA 本機工程）。

| 腳本 | 用途 |
|---|---|
| `scripts/easyeda_package.py` | 產生 EasyEDA 匯入包（KiCad 9 與 10 格式）、比對基準與逐顆零件資料。要用 KiCad 的 Python 執行 |
| `scripts/compare_netlist.py` | 逐腳比對 KiCad 與 EasyEDA 的網路表 |
| `scripts/easyeda_api/*.js` | 在 EasyEDA 離線工作階段建立工程、匯入、同步零件資料、設定板框與規則（`set_board.js`）、擺件（`place_parts.js`）、畫走線（`apply_routes.js`，由 `routing/apply_routes.py` 呼叫）、DRC（`check_board.js`）、匯出檢查檔 |
| `scripts/placement/` | 自動擺件：意圖 `intent.js`、計算 `optimize.js`、檢查 `check_placement.py`、繪圖 `draw_placement.py`、絲印 `silkscreen.py`、匯出零件幾何 `export_geometry.py` |
| `scripts/routing/` | 走線：佈線器 `maze.js`、KiCad DRC 與繪圖 `check_routes.py`、產生測試板 `kicad_board.py`、合併並畫進 EasyEDA `apply_routes.py` |
| `scripts/check_gerber.py`、`scripts/draw_gerber.py` | 由 Gerber 與鑽孔檔重建連線，核對短路、斷路與挖空（需要 `check_routes.py` 產生的 `board.geo.json`）；畫出成品外觀 |
| `scripts/easyeda_fab.py`、`scripts/check_rotation.py` | 由匯出檔產生 JLCPCB 打樣包（角度與補充料號在 `assets/jlcpcb_parts.json`）；用元件庫封裝疊合，核對 CPL 角度與極性 |
| `scripts/pcb_calc.py` | 線寬、via 電流、阻抗、走線與焊盤寄生電容。**阻抗線寬以 jlcpcb.md 的官方值為準**，本腳本對薄介質差動對會高估約 11% |
| `scripts/apply_settings.py`、`scripts/fab_package.py` | 只用於退回 KiCad 時，見 kicad-fallback |

## 回覆格式

先給結論，再列「數值｜依據｜確定程度」。審查結果依嚴重度排序，每項寫明位號或網路、問題、影響與修正。最後列出需要負責人決定的事項。
