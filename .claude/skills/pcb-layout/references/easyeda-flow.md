# EasyEDA Pro 流程

本機版本 4.1.140。文件：<https://prodocs.easyeda.com/en/>

**狀態（2026-12-25）：匯入成功並驗證。** 工程在 `Documents/EasyEDA-Pro/projects/I2C-Converter-Board/`（`.eprj3` 資料夾）；repo 內的備份在 `hardware/easyeda/I2C-Converter-Board/`。擺件、走線 v1 與絲印已完成。**備份不會自動同步**：每次改完工程並關閉後，要整個資料夾重新複製並 commit；還原時把資料夾複製回 `projects/`，不要直接在 repo 裡開啟。驗證結果見第 2 節。

## 目錄
1. 匯入與比對
2. 匯入後檢查
3. 設計規則
4. 命令列操作

## 1. 匯入與比對

原理圖改過就要整套重做。**佈局開始後不可再重新匯入**，會失去佈局。

1. **產生匯入包**，結束代碼 0 才可使用：
   ```
   "C:/Program Files/KiCad/10.0/bin/python.exe" .claude/skills/pcb-layout/scripts/easyeda_package.py hardware/kicad/I2C_Converter_Board.kicad_pro -o hardware/easyeda_import
   ```
   用 `…_kicad9.zip`（官方只保證 KiCad 10.0 以下；`…_kicad10.zip` 沒試過）。
2. **放檔案**：把 zip 與 `parts.json` 複製到 `Documents/EasyEDA-Pro/projects` 下的暫存子資料夾，EasyEDA 讀不到其他位置的檔案。
3. **用命令列執行**（`scripts/easyeda_api/`，參數寫在各檔開頭，用 `invoke --session … --code-file … --args '{…}'`）：
   1. `open --mode offline` → `create_project.js` → `session close`
   2. `open --mode offline --path <新工程.eprj3>` → `import_kicad.js`，約 12 秒；再等 5 秒讓檔案寫完，關閉後重開
   3. `sync_parts.js`，`what` 分別用 `sch` 與 `pcb`，重複到 `changed`、`left` 都是 0 且 `wrong` 是空的
   4. 關閉後重開，`export.js` 分別匯出 `sch`、`pcb`、`bom`、`gerber`
4. **比對**：`sch.net` 與 `pcb.net` 都要 0 differences。`rename` 只是改名，可接受。
   ```
   python .claude/skills/pcb-layout/scripts/compare_netlist.py hardware/easyeda_import/reference.net <匯出檔>
   ```
   剛開啟時子圖可能還沒載入，會看到大量零件缺少，隔幾秒再匯出一次。

### 匯入器的已知錯誤（4.1.140，都已由腳本處理）

| 現象 | 後果 | 處理 |
|---|---|---|
| `PWR_FLAG` 被當成同名電源網路 | GND、VSYS、VBUS 等 8 個網路短路 | 匯入包移除該符號 |
| 同一符號的 PCB 零件共用一筆料號與數值 | 125 顆 LCSC 料號錯誤，會買錯料 | `sync_parts.js` |
| 忽略 DNP 與「不列入 BOM」 | 9 顆不上件零件會被貼上 | `sync_parts.js` |
| 沒有鋼網／防焊的焊盤被整片打開 | 散熱焊盤錫量過多、U201 防焊開口過大 | 匯入包給 −5 mm 外擴 |
| 穿孔焊盤不開鋼網 | USB-C 外殼腳沒有錫膏 | 匯入包加獨立開口 |
| 自訂焊盤忽略線寬 | U101、U102 四角焊盤面積少 42% | 匯入包改成實際外框 |

從圖形介面匯入也可以，但仍要執行 `sync_parts.js`。

## 2. 匯入後檢查

2026-12-25 的結果（基準都是 KiCad）：

- 原理圖與 PCB 網路表：356 顆、238 個網路、1,103 支腳，0 差異。
- 原理圖與 PCB 的 BOM：各 343 顆，LCSC、MPN、數值 0 錯；9 顆不上件與 4 個固定孔已排除。
- Gerber：鋼網、防焊在 0.025 mm 內相同；銅箔只差 J901 兩個 0.65 mm 定位孔的同尺寸銅片，會被鑽掉。鑽孔數與孔徑相同。
- 副本上測過「從原理圖更新 PCB」：連線、位置、料號不變，但子圖內的網路會改名（見第 3 節）。
- **還沒做**：人工看過原理圖的文字、符號與極性；自建封裝 1:1 比對實物。

換過封裝或 EasyEDA 版本後，網路表比對不夠，要再比一次鋼網與防焊的 Gerber，上表後三項只有 Gerber 看得出來。

負責人確認「正本轉到 EasyEDA」後，更新 ADR 與 `worklog.md`（取代 2026-12-22「原理圖維持 KiCad」的決定）。

轉移後會失去：文字 git 差異、`gen_*.py` 自動產生、KiCad 內的 ngspice 模擬。工程存成 `.eprj3`（資料夾格式）較適合放進 git，`.eprj2` 是單一資料庫檔。

## 3. 設計規則

用 `scripts/easyeda_api/set_board.js` 一次設定板框、4 層、規則、net class 與差動對（可重複執行）。GUI 位置：Design > Design Rules、Net Class Manager、Differential Pair Manager、Tools > Layer Manager。

| 規則 | 數值（mm） | 套用 |
|---|---|---|
| 預設間距 | 0.127 | 全部 |
| 走線 最小／預設 | 0.127／0.15 | 全部 |
| Via 外徑／孔徑 最小 | 0.45／0.2；預設 0.5／0.2 | 全部 |
| 銅到板邊 | 0.3 | 全部 |
| 走線 最小／預設 | 0.5／0.8，via 0.6／0.3 | PWR：VBUS、DCIN、VSYS |
| 走線 最小／預設 | 0.2／0.4 | RAIL：+3V3、V6、3V8、3V3_AFE、AFE_VEE、VDDA、VCCA、VCCB、VNEG_2V1 |
| 間距 | 0.2 | DCIN 對其他網路 |
| 差動線寬 最小／預設／最大 | 0.235／0.247／0.26 | USB_DP／USB_DM |
| 差動間距 最小／預設／最大 | 0.14／0.152／0.165 | 同上 |
| 間距 | 0.15 | USB。對其他訊號要 0.5 mm，但 EasyEDA 無法排除 GND，所以 0.5 由 KiCad DRC（`usb pair spacing`）檢查；GND 銅用禁區 `USB_PAIR` 保持 0.28 mm 以上 |
| 走線 最小／預設／最大 | 0.127／0.15／0.2 | AFE_NODE：四個高阻抗節點 |
| 間距 | 0.3（對焊盤 0.2） | AFE_NODE 對其他網路。運放相鄰腳的焊盤間距放不下 0.3 |
| 網路長度 最大 | 10 | AFE_NODE（只提示、不擋）。EasyEDA 把焊盤內的線也算進長度；「焊盤以外 ≤ 6 mm」由 `check_placement.py` 估算、走線後人工確認 |

- **先從原理圖更新一次 PCB，再輸入規則**：更新會把子圖內的網路由 KiCad 名稱改成 EasyEDA 名稱，先設規則會對不到。更新後的 AFE_NODE 是 `$3I7\$1N2`、`$3I7\$1N15`、`$3I7\$1N30`、`$3I7\$1N43`（U601.3、U601.5、U602.3、U602.5），重新匯入後要用腳位再確認。
- USB 插座焊盤區放一個 Constraint Region，指定較寬鬆的差動規則，只蓋住焊盤區，不要蓋到主線。
- 內層：L2 設為 GND。「Internal plane」是負片，畫線等於挖銅，挖空 AFE 區時特別容易弄反；每次修改後要手動重建（Shift+B），並在匯出的 Gerber 確認。
- 規則改過後，在工程**副本**故意畫錯（線寬、間距、過孔、板邊）跑 DRC，確認該報的有報、正常的不報。2026-12-25 共測 20 例全部正確。
- 規則的行為（實測）：
  - 規則要同時指定到 net class 與其下每條網路；class 的值蓋過單一網路，所以 DCIN 自成一類。
  - 差動規則不能依網路指定，只能改預設值；差動線寬錯誤會報成「Differential Pair Error」。
  - 過孔的 `outer` 是外徑、`inner` 是孔徑；KiCad 匯入器把兩者寫反，四個值都要重設。
  - 具名間距規則的「SMD 焊盤對 SMD 焊盤」維持 0.15，否則同一顆 IC 的相鄰焊盤會誤報。
  - 疊構的介質厚度讀出為 0，也找不到設定函式；JLC04161H-7628 在下單時選。

## 3a. 擺件

座標原點在板子左下角，單位 mm。成果在 `hardware/pcb/`：`placement_v3.json`（目前位置）、`placement_v3.png`、`geometry.json`（零件外框與焊盤）。v1、v2 是較早的版本；v3 是 v2 在走線時微調 36 顆小零件的結果（最多移動約 2.1 mm）。

1. 改擺件意圖：`scripts/placement/intent.js`（固定件、分區、誰靠近誰）。只移幾顆時，直接改 placement 的 JSON。
2. 兩階段計算：先 `optimize.js … --stage core` 排 AFE 核心，再用 `--core` 排其餘。每階段平行跑約 10 個 `--seed`。**不是每個起點都會通過**，從通過 `check_placement.py` 的結果中取分數最低者；重跑會得到不同的版面，已審查的版面不要重算。
3. `easyeda_api/place_parts.js` 套用並讀回焊盤（加 `drc: true` 同時跑 DRC），先在副本執行，再套用正式工程。
4. `check_placement.py geometry.json placement.json pads.json` 核對座標、網路、重疊、板邊與距離，包含 I2C 主線長度。v1 漏了主線這一項，連接器離轉換器太遠，每線約 50～62 mm、4.9～6.1 pF，超過 2 pF 預算，走線前才發現而改成 v2。走線前 DRC 應只剩「No Connection」。
5. 使用者在 EasyEDA 手動移過零件後，正本就是 EasyEDA。先用 `placement: {}` 讀回，不要用舊 JSON 蓋掉。

## 3b. 走線

先用自製佈線器走線、用 KiCad DRC 檢查，全部通過後才畫進 EasyEDA，再用 EasyEDA DRC 複查。不使用 EasyEDA 的雲端自動佈線（會上傳）。

成果：`hardware/pcb/routes_v1.json`（走線、via、鋪銅、禁區）與 `silkscreen_v1.json`（板面文字與位號）。重新檢查只需要專案內的檔案：先從 `hardware/easyeda_import/I2C_Converter_Board_kicad10.zip` 解出 `.kicad_pcb` 當 `--base`，再執行

```bash
python .claude/skills/pcb-layout/scripts/routing/check_routes.py --base base.kicad_pcb --placement hardware/pcb/placement_v3.json --out out hardware/pcb/routes_v1.json
```

走線檔是 JSON（格式見 `check_routes.py` 檔頭）：走線、via、鋪銅、禁區；單位 mm，原點在左下角，層號 1～4 = L1～L4。

1. **關鍵區塊先走**：AFE、取樣點與匯流排、電源、USB 與晶振、類比參考。每塊寫一份走線檔，單獨檢查後合併。
2. **其餘訊號**：`maze.js` 依 plan 的順序走線。先放電源與 GND 的 via（`drop`），再走被包圍的訊號，最後是一般訊號。`rip` 允許後走的線推開先走的線；`polish` 逐條拆掉重走以縮短；`stitch` 補 GND via。順序會影響結果，平行試幾種順序再選最好的。
3. **檢查**：`check_routes.py` 用 KiCad 重新鋪銅並跑 DRC，加 `--png` 畫出四層。目標是 0 錯誤、0 條未連接。
4. **畫進 EasyEDA**：`apply_routes.py --replace`，先在副本執行，再套用正式工程；之後跑 `check_board.js`（EasyEDA DRC）與網路表比對。
5. **檢查製造檔**：`export.js` 匯出 Gerber，再用 `check_gerber.py gerber.zip board.geo.json` 由四層銅與鑽孔重建連線，核對短路、斷路與 L2 挖空。它不依賴兩套 DRC，看的是實際送廠的檔案。`draw_gerber.py` 另可畫出成品外觀與內層圖。
6. **絲印**：`placement/silkscreen.py` 規劃文字與位號，由 `apply_routes.py --silk` 寫入。規格要求板上有「A = 低壓側」。只給 `--silk`、不給走線檔時，銅箔完全不動。**EasyEDA 的字型大小不等於字高**：字高 = 0.556 × 字型大小 + 0.15 mm，要 1.0 mm 字高須設 1.53。

已知並接受的 DRC 訊息（EasyEDA 共 6 項）：VBUS 在 U102 腳位與偵測分支的窄線 5 項、D901 分支的差動提示 1 項。多出任何一項都要查。

注意事項：

- **電源鋪銅要設「直接連接」**：EasyEDA 預設一律十字連接，間隙 0.254 mm，eFuse 與 buck 的細長焊盤會接不到銅，KiCad 看不出來。`set_board.js` 已設 `SOLID`（電源）與 `SOLID_SMD`（3.3 V 等，穿孔腳仍用十字以利焊接）；GND 維持十字。
- IC 散熱焊盤內的 via 屬於封裝焊盤，會跟著 GND 用十字連接。U202、U203、U301、U302 下方已在 L2 加 0.4 mm GND 走線把它們連實。
- 板角固定孔會把鋪銅切成孤島，角落不放縫合 via，固定孔用走線接 GND。
- 工程剛開啟時要等載入；腳本最多等 90 秒。電腦忙碌時不要縮短。
- 網路用「腳位」對應，不用名稱：兩邊的名稱不同，而且 `Net-(U101-EN/UVLO)` 這類名稱含斜線，截短後會和 U102 的混在一起造成短路。
- 鋪銅優先權方向相反：走線檔是數字大者優先，EasyEDA 是 0 最優先，`apply_routes.js` 會轉換。
- KiCad 存檔會蓋掉專案規則，所以鋪銅另開一個程序執行；`kicad-cli` 最多只列 499 條未連接，數量到頂時要用 `--nets` 分批看。
- DRC 0 錯誤不代表走線合理，仍要看圖檢查 SKILL.md 的人工項目。

## 4. 命令列操作

`"C:/Program Files/easyeda-pro/easyeda-pro.exe"` 內建命令列，可由腳本操作編輯器。先看 `--help` 與 `doc api`，不要憑記憶猜函式。

- 在 Git Bash 執行，輸出先寫入檔案再讀。接 `| head` 會提早關閉管線，在軟體記錄留下 EPIPE 錯誤；PowerShell 直接抓不到輸出。
- `open --mode offline` 開自己的背景視窗，用完 `session close`。`session list` 中 `origin: user` 是使用者的視窗，不要操作或關閉。
- 檔案存取範圍是 `Documents/EasyEDA-Pro/projects`。測試資料放子資料夾；開過的檔案會被主程式鎖住，要等軟體關閉才能刪除。
- `ok: true` 只代表程式有執行，結果要看 `value`。
- **不可呼叫**：任何 `place…Order`、切換到 ONLINE 模式。`overwrite…` 規則函式會整組覆蓋，呼叫前先讀出並備份。
- 匯入的儲存方式只能用 `Existing Project`。`Offline Client Local Path` 會回傳空值、什麼都不寫。
- 改 PCB 零件屬性後一定要讀回：同時改 MPN 與料號時，第一次寫入會清空料號。
- `getBomFile` 的 `includeValue` 篩選結果相反，用預設 BOM 就會排除不上件零件。
- 使用者的視窗可能是線上模式，在那裡開啟或儲存的工程會進雲端。只在自己的離線工作階段處理本工程。
