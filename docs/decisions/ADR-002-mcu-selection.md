# ADR-002：MCU 與資料路徑選型

- 日期：2026-12-19
- 狀態：**已接受**（2026-12-19 負責人核准；v1.0 的「USB 3」需求改為 USB 2.0 High-Speed）
- 相關需求：R-03、R-12、R-13；規格 v1.1 §3.3、§5.3
- 背景決定：負責人表示 CH32X315 不一定要優先，ST／NXP／TI 等主流大廠有更合適的就優先採用；Fm+ 已排除在範圍外（Q-5）。

> 表中規格來自原廠網頁、datasheet 和應用筆記的搜尋結果；標示「待查證」的項目，正式選用前要核對 datasheet／reference manual 的最新版本。

## 1. 先重新計算需求（拿掉 Fm+ 之後）

| 項目 | 數值 | 說明 |
|---|---|---|
| Fm 最短時序 | tHIGH、tHD;STA、tSU;STA ≥ 0.6 µs | 解碼時，每個 SCL 高電位區間至少要取到 1 點 |
| 每通道最低取樣率 | **≥ 2.5 MSPS**（間隔 400 ns < 0.6 µs） | 保證每個 SCL 高電位區間至少取到 1 點；5 MSPS 更穩 |
| 資料量（4 通道 × 2.5 MSPS × 16 bit） | **20 MB/s**（12-bit 打包後 15 MB/s） | — |
| USB 2.0 HS bulk 實際頻寬 | 約 35～40 MB/s | 20 MB/s 有將近一倍的餘裕 |

**結論：拿掉 Fm+ 之後，USB 2.0 High-Speed 就夠用，不一定要 USB 3。**ST、NXP、TI 的一般 MCU 都沒有內建 USB3 SuperSpeed，所以只有放寬這一點，主流 MCU 才能單晶片完成。

## 2. 候選比較

| 方案 | ADC | USB | 其他 | 每通道取樣率（4 通道） | 評估 |
|---|---|---|---|---|---|
| **A. ST STM32H7R3／H7S3（H7R/S 系列）** | 2 × 12-bit，5 MSPS；雙 ADC 交錯可提高單通道取樣率（H7 系列通用數字約 10 MSPS，H7R/S 待查證） | **USB 2.0 HS，內建 PHY** | Cortex-M7 600 MHz；**620 KB RAM**；**內建 Type-C／PD 控制器（UCPD）**；官方開發板 NUCLEO-H7S3L8（Type-C + USB HS） | **2.5 MSPS**（2 組 ADC 同步，各輪流取 2 通道） | **建議** |
| B. NXP i.MX RT1170 | 2 × 12-bit，約 4.2 MSPS | 2 × USB 2.0 HS，內建 PHY | 1 GHz M7 + M4；2 MB RAM；**只有 BGA 封裝** | 約 2.1 MSPS | 效能夠，但 BGA 讓 PCB 難度和成本上升 |
| C. NXP MCX N947 | 2 組 ADC；16-bit 2 MSPS、12-bit 3.15 MSPS；「4 路平行轉換」細節待查證 | USB HS，內建 PHY | Cortex-M33 150 MHz | 約 1.6～3.15 MSPS（要看平行轉換的實際做法） | 備案，要先確認 ADC 架構 |
| D. ST STM32H723 | 2 × 16-bit 3.6 MSPS + 1 × 12-bit 5 MSPS | USB HS 要**外接 ULPI PHY** | 550 MHz M7 | 約 1.8～3.6 MSPS | 多一顆 PHY，不如 A |
| E. WCH CH32X315（原方案） | 4 × 12-bit，5 MSPS | **USB 3.0** | 64 KB SRAM；新產品 | 5 MSPS | 規格最貼近 v1.0，但不是主流大廠，生態系和供貨風險較高 |
| F. 主流 MCU + USB3 橋接（如 FTDI FT601，實測約 360 MB/s） | 依 MCU | USB 3.0 | 多一顆橋接晶片 + 32-bit 平行匯流排 | 依 MCU | 只有在一定要 USB3 時才需要；複雜度高 |

TI：這次沒找到兼具多通道高速 ADC 和 USB HS 的一般 MCU 適合本案（Sitara AM243x 的規格沒有查到可靠資料），所以不列入。

## 3. 建議：方案 A（STM32H7R/S）

### 3.1 取樣安排
- ADC1、ADC2 用**雙 ADC 同步模式**，同一個時間點分別取**同一側**的 SDA 和 SCL：
  - 第 1 拍：ADC1 → SDA_A、ADC2 → SCL_A
  - 第 2 拍：ADC1 → SDA_B、ADC2 → SCL_B
- 好處：同一側的 SDA／SCL 完全同步（START／STOP 判斷最需要這一點）；A、B 兩側之間差 200 ns，這是固定值，軟體可以修正。
- 每通道 2.5 MSPS，資料量 20 MB/s，USB 2.0 HS 傳得了。
- 邊緣觀察模式：雙 ADC 交錯取單一通道，目標 10 MSPS（待查證）。Sm 上升沿約 10 點，Fm 上升沿約 3 點。

### 3.2 和 CH32X315 比起來的取捨
| 項目 | CH32X315 | STM32H7R/S | 影響 |
|---|---|---|---|
| 每通道取樣率 | 5 MSPS | 2.5 MSPS | Fm 解碼仍然可以（每個 SCL 高電位至少 1 點），但餘裕較小 |
| 單通道邊緣模式 | 20 MSPS | 約 10 MSPS（待查證） | Fm 上升沿從約 6 點降到約 3 點 |
| USB | USB 3.0 | USB 2.0 HS | **Type-C 不需要 SuperSpeed mux，也不需要 USB3 差分對佈線**，Q-8 的翻轉問題直接消失 |
| 緩衝 RAM | 64 KB（約 1.5 ms） | 620 KB（約 30 ms） | 連續串流更不容易掉資料 |
| Type-C CC | 外部電阻 | 內建 UCPD（也可以只用電阻） | — |
| 生態系 | 新、文件少 | CubeMX、HAL、範例、社群都很完整 | 韌體開發風險降低 |

### 3.3 補強選項（看需求決定）

> **2026-12-20**：此選項已由 ADR-008 正式採用（比較器 30%／70% → 計時器捕捉；ADC 放寬為每通道 ≥ 1 MSPS）。

- **數位擷取通道**：把 ADR-007 預留的比較器上件，比較器輸出接 GPIO，用 DMA 以 ≥ 20 MHz 取樣。這樣 I2C 解碼和時序量測改用數位資料，類比 ADC 專門負責電平和雜訊。可以補回取樣率降低的部分。

## 4. 風險與待查證
| 項目 | 說明 | 怎麼確認 |
|---|---|---|
| 雙 ADC 同步模式的勘誤 | ES0596 列出「dual regular simultaneous 模式下，從屬 ADC 資料可能錯位」 | 讀最新 errata；PoC 實測；必要時改用兩組 ADC 各自觸發 |
| H7R/S 的交錯取樣率 | 10 MSPS 是 H7 系列通用數字 | 查 DS14359／DS14360 和 RM0477 |
| 封裝 | 要確認有沒有 LQFP 版本（避免 BGA） | ✅ 2026-12-20 查證（DS14359 Rev 8）：H7S3 的 LQFP100（V8T6）、LQFP144（Z8T6）、LQFP176（I8T6）都有 USB HS PHY 與 UCPD；H7S7 的 LQFP176 沒有 OTG_HS。ADC 快速通道 LQFP100 只有 4 個、LQFP144 5 個、LQFP176 6 個（r2 更正，原寫「只有 LQFP176」有誤）；ADC 取樣率與精度只對 BGA 保證，LQFP176 要 PoC-2 實測（見 `docs/research/Q-8_STM32H7RS_查證.md`） |
| ADC 類比看門狗 | STM32 ADC 通常都有（START 觸發要用，見 ADR-007） | 查 RM0477 |
| USB HS PHY 初始化 | 社群回報要另外開 USBHSREG 穩壓器 | 照 CubeH7RS 的 USB_Device 範例 |

## 5. 規格的對應修改（2026-12-19 已套用到 spec_v1.1）
- §1／§2／§3.3：「USB 3」改為「USB 2.0 High-Speed」；Type-C 拿掉 SuperSpeed mux。
- §3.3：同步模式改成 4 通道 × 2.5 MSPS；交錯模式改成 1 通道 × 約 10 MSPS。
- §3.5 能力邊界：Fm 上升沿改成約 3 點。
- §5.3：MCU 改為 STM32H7R/S 系列；CH32X315 改列備案。
- §6：拿掉 USB3 差分對佈局規則，改成 USB 2.0 HS 90 Ω 差分對。
- Q-8 結案（換成 H7R/S 的查證項目）。
- P1 PoC 改用 NUCLEO-H7S3L8。
