# MCU 頁：腳位分配、供電與選料

> 日期：2026-12-22　狀態：r1，**MCU-1～MCU-6 於 2026-12-22 核准**（規格變更 #41、Q-33）
> 圖面：`hardware/kicad/mcu.kicad_sch`（4a，審查用 PDF 第 9 頁）、`mcu_io.kicad_sch`（4b，第 10 頁）　對應：規格 v1.1 §5.1、§5.3
> 資料：ST DS14359 Rev 8（腳位、電氣特性）、AN5935 Rev 3（硬體設計）、AN2606 Rev 71 Table 149（ROM bootloader）、ES0596 Rev 11，都已讀原廠文件；DMA 與觸發來源讀自 ST HAL 原始碼

## 1. 結論

- LQFP144 腳位夠用：所有既有訊號都接上，另外還有 37 支 GPIO 空著。
- **規格指定的 TIM5 不能用**：LQFP144 上 TIM5_CH1～4 只在 PA0～PA3，而 AFE 的 5 個快速 ADC 通道含 PA0、PA1，至少要用到其中一支。改用 **TIM3 + TIM4**（也是 32-bit、300 MHz），不影響時間解析度。
- **控制腳避開 ROM bootloader 會用到的腳位**：否則按 BOOT0 救援時，MCU 可能推動轉換器 EN。
- **USB 不能用 ROM 內建的 DFU 更新**：ROM 只支援 OTG_FS，本板用 OTG_HS。韌體要自帶更新程式。
- H7S3 內部 Flash 只有 64 KB，先預留一顆外部 Flash 的位置，不上件。

## 2. 腳位分配

| 功能 | 腳位（LQFP144 腳號） | 說明 |
|---|---|---|
| AFE 快速 ADC | SDA_A = PA0（26）、SCL_A = PA1（27）、SDA_B = PA6（34）、SCL_B = PC4（36） | INP0、1、3、4，兩顆 ADC 都能取樣；PB1（39，INP5）備用，接測試點 |
| 比較器捕捉 A 側 | SDA 30%／70% = PD12／PD13（71／72），SCL 30%／70% = PD14／PD15（82／83） | TIM4 CH1～4（AF2） |
| 比較器捕捉 B 側 | SDA 30%／70% = PC6／PC7（84／85），SCL 30%／70% = PC8／PC9（86／87） | TIM3 CH1～4（AF2） |
| 慢速回讀 | VIO_A = PC0、VIO_B = PC1、VCCA = PC2、VCCB = PC3（18～21）、VBUS = PA2（28） | INP10～INP14 |
| 上拉開關 | nPU_A_4K7／2K2 = PC10／PC11（101／102），nPU_B_4K7／2K2 = PD2／PD3（106／109） | 低電位導通，已有 10k 上拉 |
| 轉換器 EN | nXLAT_EN = PD4（110） | 低電位啟用，經 NMOS 控制 EN（2026-12-23 更新，Q-35） |
| 門檻來源 | THR_SEL_A／B = PA11／PA12（93／94） | 已有 100k 下拉 |
| DAC 的 I2C | SCL／SDA = PB6／PB7（143／144） | I2C1（AF4） |
| 電源控制 | EN_V6、EN_AFE、EN_VCCA、EN_VCCB = PE3～PE6（9～12） | 都有 100k 下拉 |
| 電源狀態 | PG_V6、PG_AFE、DCIN_ACTIVE = PE0～PE2（140～142）；nFLT_VBUS、nFLT_DCIN、VBUS_ACTIVE = PD5～PD7（129～131） | 6 條不同的 EXTI 中斷線 |
| USB HS／CC | DM／DP = PM5／PM6（118／119）；CC1／CC2 = PM0／PM1（111／112）；DB1／DB2 = PM2／PM3（113／114） | 保護與接頭在第 5 頁 |
| 除錯 | SWDIO／SWCLK／SWO = PA13／PA14／PB3；UART = PD8／PD9（USART3） | — |

- 同一條線的 30% 與 70% 放在同一個計時器，tr／tf 不受計時器同步誤差影響。
- ADC 觸發改用 **TIM2**：它在 ADC 觸發來源內（DS14359 §3.20；HAL 有 `T2_TRGO`），並同時啟動 TIM3、TIM4。
- 8 路捕捉的 DMA 請求都只在 **GPDMA1**（HPDMA1 沒有計時器請求），16 個通道夠用；兩顆 ADC 可以放 HPDMA1。

## 3. ROM bootloader 的影響（AN2606 Table 149）

按 BOOT0 開機時，ROM 會設定 30 支腳。對本板的處理：

| 腳位 | ROM 的用途 | 風險 | 處理 |
|---|---|---|---|
| PD1、PD0、PC12 | UART4、SPI3 | PD1 偵測到 UART4 後變成推挽輸出；若接 XLAT_EN 會讓兩側匯流排接通 | 控制腳全部不用這些腳 |
| PA6（ADC_SDA_B） | SPI1_MISO | 片選 PA4 浮接時可能啟用輸出，和 AFE 輸出對推 | **PA4 加 10k 上拉（R802）** |
| PC9（CMP_SCL_B_70） | I2C3_SDA | open-drain，要被定址才會拉低 | 可接受 |
| PB7（I2C_INT_SDA） | I2C1_SDA | 時脈腳 PB8 沒接，不會動作 | 可接受 |
| PA2、PB1、PB12～15 | USART2、FDCAN2、SPI2 | 只接回讀分壓、測試點與 LED | 可接受 |

電源致能腳都有下拉，在 ROM bootloader 中 V6、AFE、VCCA、VCCB 都保持關閉。

## 4. 供電與時脈

| 項目 | 做法 | 依據 |
|---|---|---|
| 核心 | 內部 LDO；VCAP1～4 相連，3 顆 2.2 µF（ESR < 100 mΩ），第 4 支不加電容 | DS14359 Table 28、AN5935 Table 4 |
| DVDD（USB PHY 數位） | 接 VCAP，加 100 nF | DS14359 §3.49 |
| VDD × 12、VDDXSPI1 × 4 | 每腳 100 nF，再加 4.7 µF（VDD 兩顆） | AN5935 Table 4、Figure 3 |
| VDD33USB、VDD50USB | 相連接 3V3，1 µF + 100 nF；不用內部 USB 穩壓器 | AN5935 §3.4 |
| VBAT | 接 3V3，1 µF + 100 nF；沒有電池與 RTC 晶振 | — |
| VDDA、VREF+ | 腳位旁各加 1 µF + 100 nF | AN5935 Table 4 |
| HSE | 24 MHz 晶振，直接作 USB HS PHY 參考時脈 | HAL 有 24 MHz 選項；ST 開發板也用 24 MHz |

晶振餘裕：ESR 55 Ω、CL 8 pF，寄生 C0 即使到 7 pF，所需 gm 為 1.13 mA/V，低於上限 1.5 mA/V。**C0 是假設值**，沒有讀到這顆晶振的原廠規格。常見的 12 pF 晶振餘裕不足（C0 = 7 pF 時約 1.6 mA/V），所以不選。負載電容 10 pF 以每腳寄生約 6 pF 估算，要在實板上調整。

## 5. 選料

| 位號 | 用途 | 料號 | LCSC | 備註 |
|---|---|---|---|---|
| U801 | MCU | STM32H7S3Z8T6 | 供貨另案追蹤 | 同腳位替代 STM32H7R3Z8T6 |
| Y801 | 24 MHz 晶振，2520 | TXM24M0004252BBCEO00T | C284163（12,413） | 8 pF、55 Ω、±10／±30 ppm |
| SW801、SW802 | RESET、BOOT0 | XKB TS-1187A-B-A-B | C318884（663,820） | KiCad 有對應封裝 |
| J801 | SWD 2×5 1.27 mm | Samtec FTSH-105-01-L-DV-K-TR | C448647（2,042） | 用 KiCad 通用 1.27 mm SMD 封裝，要核對 Samtec 圖面 |
| J802 | 除錯 UART 排針 1×3 | 通用品 | — | 3.3 V 準位，兩線各串 1k |
| D801～D803 | 電源、狀態、錯誤 | 19-217/G7C-AN1P2/6T（綠）、KT-0603R（紅） | C2986030、C2286 | 各約 1.3 mA |
| R811～R814 | VCCA／VCCB 回讀 | RT0603BRD0720KL 20k 0.1% | C723637 | 與 VIO 回讀同料 |
| U802（不上件） | 外部 Flash 32 Mbit | W25Q32JVSSIQ | C179173（6,049） | 連同 R831、R832、C844 都不上件 |

括號內是 2026-12-22 查到的庫存，只供參考。

- **VBUS 回讀是新增的**：DC jack 供電時 VBUS 通道會被關閉，VBUS_ACTIVE 變低，分不出 USB 有沒有插。用 200k／49.9k 直接量 VBUS；VBUS 到 23 V 時腳位為 4.6 V，在 FT 腳的操作範圍內（< 5.5 V）。

## 6. 檢查結果

- KiCad 符號 144 支腳的名稱與 DS14359 LQFP144 欄比對：0 差異（R3Z8 也是）。
- ERC：0 錯誤、7 個警告。6 個是 USB／CC 標籤的另一端在未畫的第 5 頁；1 個是 XLAT_EN 節點的電源旗標接到 MCU 雙向腳，為預期情況。
- 獨立腳位清單：173 條網路、1,038 支腳，0 差異。故意對調 PC6／PC7 和 EN_AFE／EN_VCCA，兩處都抓得到。
- 封裝：337 個零件的焊盤編號與符號腳號一致。其他 7 張子頁內容沒有變動。
- KiCad 內建符號把 4 支 VCAP 都標成電源輸出，照規定相連時 ERC 會報錯。專案符號庫放了一份副本，只把 VCAP2～4 改成 passive。

## 7. 已知限制

- **XLAT_EN 漏電**（2026-12-23 起不適用：PD4 改控制 NMOS 閘極，Q-35）：PD4 電壓高於 3.3 V 時，漏電最大 2.5 µA（DS14359 Table 75，設計保證），經 200k 上拉。只有 VCCA 接近 3.3 V 才會發生；最差是 VCCA 3.3 V、VCCB 3.9 V，EN 可能低約 0.5 V，通道電阻會略升。已列入 PoC-5 加測。
- **RM0477 仍未取得**：TIM2 觸發 TIM3／TIM4 的內部連線編號、類比看門狗數量、雙 ADC 交錯極限還沒確認。計時器同步只影響韌體設定，不影響腳位。
- USB 供電時板子要先在 CC 上呈現 5.1 kΩ 才拿得到 VBUS。做法見 `USB頁_接法與選料.md` §2：用 MCU 內部的 Rd（DBx 接 CCx），不可與外接 5.1 kΩ 同時使用（Q-34）。
- 沒有做 LDO 發熱與晶振起振的實測。

## 8. 核准項目（2026-12-22 全部核准）

| 編號 | 建議 | 影響 |
|---|---|---|
| MCU-1 | 採用第 2 節腳位分配 | §5.3 加入腳位表 |
| MCU-2 | 捕捉計時器 TIM2 + TIM5 改為 **TIM3 + TIM4**，ADC 觸發改用 TIM2 | §5.3 兩處文字；解析度不變 |
| MCU-3 | 控制腳避開 ROM bootloader，PA4 加 10k 上拉 | §5.3 加一條設計規則 |
| MCU-4 | 韌體更新走自製 USB 更新程式；救援用 BOOT0 + UART 或 SWD，不提供 ROM USB DFU | §5.3；韌體工作增加一項 |
| MCU-5 | 預留 W25Q32JV，不上件；韌體加更新程式超過 64 KB 時才上 | BOM 不變，多佔約 8 × 6 mm |
| MCU-6 | 第 5 節選料，以及新增 VBUS 回讀、2 顆按鍵、3 顆 LED | §5.3、BOM |
