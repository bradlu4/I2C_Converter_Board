# 03 設計計劃

> 依據：01 需求分析、02 可行性分析
> 原則：先用 PoC 把最大的風險（USB 串流、ADC 品質、前端電容）解掉，再畫正式電路。
> **2026-12-19**：MCU 改用 STM32H7R/S、USB 改為 2.0 HS（ADR-002），以下 PoC 和 ADR 表已同步更新。

> **2026-12-19 更新**：依負責人決定（Q-6），目前範圍是「原理圖 + 電路模擬」，PCB 佈局等原理圖審查通過後才開始；數量、預算、外殼也延到那時再決定。P1 PoC 改成和原理圖並行，見 §0。

## 0. 目前階段：原理圖 + 模擬

### 0.1 工具建議
| 用途 | 建議工具 | 理由 |
|---|---|---|
| 原理圖（之後也用來畫 PCB） | **KiCad 10**（本機已安裝 10.0.5） | 免費、開源；檔案是文字格式，可以用 git 管理差異；內建 ngspice，可以在原理圖上直接模擬；之後可以直接接 PCB |
| 類比／電源模擬 | **LTspice**（免費，ADI） | 運放和電源 IC 的模型最齊全，速度快，適合 AFE 和電源；TI 的 PSpice 模型多數也能匯入 |
| 原理圖內快速驗證 | KiCad 內建 ngspice | 不需要另外重畫電路 |
| 系統層級（取樣、混疊、解碼演算法） | Python（numpy／matplotlib） | 用合成波形模擬 ADC 取樣和 I2C 解碼，提早驗證韌體和 PC 演算法 |

> 本機的 Cadence 24.1 只有 PCB Viewer／SyscapViewer（只能讀），不能拿來畫圖。如果公司有 OrCAD Capture + PSpice 授權，也可以用；但團隊外的人要看或改會比較麻煩。

### 0.2 模擬計劃（原理圖定案前要完成）
| # | 子電路 | 要驗證什麼 | 工具 | 通過條件 |
|---|---|---|---|---|
| SIM-1 | I2C 匯流排 + 取樣負載 | 加上 AFE（R_iso 100 Ω／470 Ω／1 kΩ，Cin 2 pF）前後的 tr 差異；Sm／Fm × 各上拉 × 匯流排電容 | LTspice／ngspice | tr 差異 < 10%（✅ 已完成 2026-12-19，見 `hardware/sim/SIM-1/README.md`：Cbus ≥ 50 pF 時成立，小匯流排做不到 → 建議改驗收條件，待核准） |
| SIM-2 | 電平轉換器 | PCA9306 等效電路（NMOS pass gate，閘極經 200 kΩ 接 VCCB）在 1.2／1.8／3.3／5.0 V 組合、A→B 與 B→A 兩個方向的波形 | LTspice | 兩側 VOL < 0.3·VCC，符合 Fm 時序 |
| SIM-3 | AFE 緩衝 | 運放穩定度（相位邊限）、−3 dB 頻寬、步階響應、SAR kickback（開關 + 取樣電容模型）、ADC 驅動 RC 的 settling | LTspice | 頻寬 ≥ 20 MHz；200 ns 內 settle 到 ½ LSB |
| SIM-4 | AFE 斷電 | 板子沒電、DUT 有電時，匯流排的漏電和被鉗位的情況 | LTspice | 不影響 DUT 通訊 |
| SIM-5 | 電源 OR | VBUS／DCIN 插拔順序、不倒灌、切換暫態 | LTspice | VBUS 倒灌電流 ≈ 0；VSYS 不掉電 |
| SIM-6 | VCC 設定 | DAC 注入回授的 LDO 輸出範圍、解析度、變更時的過衝 | LTspice／Python | 範圍涵蓋 1.2～5.0 V；過衝 < 5% |
| SIM-7 | 取樣與解碼 | 合成的 Sm／Fm 波形 + 雜訊 → 2.5／10 MSPS 取樣（含 A／B 兩側 200 ns 偏移）→ 解碼與 tr 量測 | Python | 解碼零錯誤；tr 誤差符合 §3.5 |

### 0.3 原理圖分頁建議（KiCad 階層式）
1. 介面（連接器 ×2 組、TVS 預留）
2. 電平轉換 + 上拉切換
3. AFE ×4 + 比較器預留
4. MCU（ADC、GPIO、時脈、除錯介面）
5. USB Type-C（USB 2.0 HS、CC／UCPD）
6. 電源（OR、升降壓 6 V、VCCA／VCCB LDO + DAC、3.3 V、核心）

## 1. 階段與 Gate

| 階段 | 名稱 | 預估工期 | 主要工作 | 交付物 | Gate（過關條件） |
|---|---|---|---|---|---|
| P0 | 需求凍結 | 1～2 週 | 裁定 C-1～C-7、G-1～G-10；寫 ADR-001～004 | 規格 v1.1、ADR | 規格 v1.1 簽核 |
| P1 | 關鍵技術 PoC | 3～4 週 | ① NUCLEO-H7S3L8：4ch ADC + USB 2.0 HS 串流 ② 取樣前端小板 ③ PCA9306 實測 | PoC 報告、量測數據 | 見 §2 PoC 驗收標準 |
| P2 | 詳細設計 | 3～4 週 | 原理圖、電源樹、BOM、SI/PI 檢討、佈局規則 | 原理圖 rev A、BOM、設計審查紀錄 | 原理圖審查通過 |
| P3 | PCB + EVT 打樣 | 3～4 週 | 4 層板佈局、USB 差分阻抗、打樣 3～5 片 | Gerber、組裝圖 | 上電與 bring-up 正常 |
| P4 | 韌體 | 和 P1～P5 並行 | 電源時序、ADC DMA、USB 協議、觸發 | firmware/ 原始碼、協議文件 | 連續串流 1 小時不掉資料 |
| P5 | PC 軟體 | 和 P1～P5 並行 | 擷取、波形、解碼、匯出 | software/ 原始碼 | 能解碼 Sm／Fm |
| P6 | DVT 驗證 | 2～3 週 | 依 §4 測試計劃執行 | 測試報告 | 所有需求 R-xx 都通過或已註記豁免 |
| P7 | 釋出 | 1 週 | 使用手冊、已知限制、rev B 修正清單 | v1.0 release | — |

總時程約 **4～5 個月**（假設 1 位硬體工程師 + 1 位韌體／軟體工程師）。

## 2. P1 PoC 驗收標準

| PoC | 測試 | 通過標準 | 沒過時的處理 |
|---|---|---|---|
| PoC-1 USB 串流 | 4ch × 2.5 MSPS 連續傳到 PC，持續 30 分鐘 | ≥ 20 MB/s、序號零遺失 | 12-bit 打包降到 15 MB/s；仍不行再評估 RT1170 |
| PoC-2 ADC 品質 | 訊號產生器輸入正弦波、方波 | ENOB ≥ 9 bit @ 5 MSPS；雙 ADC 同步模式無資料錯位（ES0596）；通道間 skew 已知可校正 | 改用外接 ADC |
| PoC-3 10 MSPS 交錯 | 單通道 2 ADC 交錯 | 交錯雜散（spur）可以接受，校正後可用 | 拿掉這個模式 |
| PoC-4 前端電容 | 取樣前端小板，用 LCR 量測 | 每個取樣點 ≤ 5 pF；頻寬 ≥ 20 MHz | 換運放／改 R_iso |
| PoC-5 轉換器 | PCA9306 在 1.2/1.8/3.3/5.0 V 組合，跑 100k/400k | 符合 Sm／Fm 的 I2C 時序 | 換分立 NMOS |
| PoC-6 非干擾驗證 | 用示波器比較「有接取樣前端」和「沒接」 | tr 差異 < 10% | 調整前端 |

## 3. 預定要寫的 ADR

| ADR | 主題 | 狀態 |
|---|---|---|
| ADR-001 | 電平轉換器選型與 A/B 大小順序規定 | 提議：PCA9306，A = 低壓側 |
| ADR-002 | MCU／資料路徑 | **已接受**：STM32H7R/S + USB 2.0 HS |
| ADR-003 | 取樣前端架構（主動緩衝、R_iso 阻值） | 提議：CMOS 運放 + 約 1 kΩ |
| ADR-004 | USB 連接器與電源輸入 | **已接受**：USB Type-C + DC jack（理想二極體 OR） |
| ADR-005 | VCCA/VCCB 用途（只當參考 vs 也供電 DUT）與 VIO 量測腳 | 待 P0 裁定 |
| ADR-006 | PC 軟體架構（自寫 vs sigrok） | 提議：MVP 自寫 + 匯出 sigrok 格式 |
| ADR-007 | 觸發實作位置 | **已接受**：門檻／START 由韌體做；NACK／位址由 PC 軟體做；預留比較器 |

## 4. DVT 測試計劃大綱（P6）

| 類別 | 測試項目 | 設備 |
|---|---|---|
| 轉換功能 | 各電壓組合 × 3 種速率，讀寫 EEPROM／感測器 | 兩塊不同 IO 電壓的 MCU 板 + 待測板 |
| I2C 時序 | tr、tf、tSU、tHD（對照 I2C 規範） | 示波器 + 高阻抗探棒 |
| 負載影響 | 匯流排電容（接板前後）、tr 變化 | LCR、示波器 |
| 取樣精度 | DC 電壓精度、雜訊基底、通道間 skew | 精密電源、訊號產生器 |
| 串流穩定性 | 連續 1 小時、不同 PC／USB 控制器 | 2～3 台 PC |
| 電源時序 | 改電壓時 EN 順序、過衝、A/B 互鎖 | 示波器 |
| 保護 | 過電流；USB／DC jack 各種插拔組合、VBUS 不倒灌（ESD 不在 v1 範圍） | 電子負載、示波器 |
| 異常情境 | VCC 和 DUT 電壓不一致、熱插拔、USB 斷線 | — |

## 5. 韌體架構草案

```
main
 ├─ power_mgr   : VCCA/VCCB 設定、回讀、互鎖（VCCB ≥ VCCA+0.6 V 或相等）、EN 時序
 ├─ pullup_mgr  : 上拉選擇（關/4.7k/2.2k/1k）
 ├─ adc_stream  : 4ch × 2.5 MSPS（雙 ADC 同步）/ 1ch 交錯約 10 MSPS、DMA ping-pong、封包序號
 ├─ trigger     : 電平門檻、START 偵測（選用）
 └─ usb_if      : EP0 控制命令（設定、狀態）、Bulk IN 資料串流
```
USB 封包格式（草案）：`[magic 2B][seq 4B][timestamp 8B][flags 2B][N × sample]`

## 6. PC 軟體架構草案

```
capture (libusb, 執行緒) → ring buffer → ┬─ 波形顯示（pyqtgraph，抽樣後顯示）
                                          ├─ 數位化（每通道可調門檻 + 遲滯）→ I2C 解碼器
                                          ├─ 量測（VOL/VOH、tr、誰在拉低）
                                          └─ 匯出（CSV、sigrok .sr）
```

## 7. 下一步

1. ~~裁定 C-1～C-7、G-1～G-10，產出規格 v1.1~~（2026-12-19 完成，Q-1～Q-6 已裁定）
2. ~~確認能力邊界~~（已接受；Fm+ 以上不在本版範圍）
3. 決定 Q-7：DC jack 輸入電壓範圍（建議 5～12 V）。
4. 查 STM32H7R/S datasheet／RM0477：交錯取樣率、類比看門狗、LQFP 封裝與腳位、ES0596 勘誤（Q-8）。
5. 進行 SIM-1～SIM-7 模擬，同時開始 KiCad 原理圖（§0）。
6. 核准採購 NUCLEO-H7S3L8 開發板及 PoC 需要的零件樣品（PCA9306、候選運放）。
