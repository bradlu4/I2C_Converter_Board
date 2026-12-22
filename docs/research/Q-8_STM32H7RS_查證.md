# Q-8 STM32H7R/S 查證

> 日期：2026-12-20　狀態：r2（更正第 5 項封裝結論；已寫入規格變更 #26，並以 r2 修正）
> 來源：ST 資料手冊 **DS14359 Rev 8**（STM32H7S3x8／H7S7x8，2026-12-07）；勘誤表 **ES0596 Rev 11**。r1 用 PDF 文字擷取查表；r2 改用 ST 提供的 Markdown 版資料手冊（負責人提供的 `DS_stm32h7s3a8.zip`，表格為結構化 HTML）核對，PDF 仍是正式版本。
> 未涵蓋：RM0477 參考手冊（官方 PDF 太大，未能取得）；H7R3／H7R7 的資料手冊（推定周邊相同，未驗證）

## 1. 結論
| # | 項目（規格位置） | 查證結果 | 對規格的影響 |
|---|---|---|---|
| 1 | 計時器時脈（§3.4、§3.7、S8-3） | TIMxCLK 最高 **300 MHz**（RCC_CFGR 的 TIMPRE = 1，且 APB 分頻為 1、2 或 4），解析度 1 個 tTIMxCLK = **3.33 ns**（Table 124 及註 3） | §3.7「≤ 5 ns【待查證】」可以改為 **≤ 3.4 ns**（SIM-8 S8-3），§3.7 分級值的前提「計時器 ≥ 300 MHz」成立 |
| 2 | 32-bit 計時器與捕捉通道（§5.3） | TIM2、TIM3、TIM4、TIM5 為 32-bit，各 4 個獨立捕捉通道，共 16 個；可用 Timer Link 主從同步；都能產生 DMA 請求（§3.36.2、Table 13） | 8 路比較器用 TIM2 + TIM5（或任兩個）足夠，建議不變 |
| 3 | ADC 觸發來源（§5.3） | ADC 可由 TIM1、TIM2、TIM3、TIM4、TIM6、TIM9、TIM12、TIM15 觸發（§3.20）；**TIM5 不在清單內** | ADC 觸發改用 TIM3、TIM4 或 TIM6，並與捕捉計時器主從同步，讓 ADC 樣本和比較器時間戳在同一時間基準上 |
| 4 | DMA 通道數（§5.3） | GPDMA1 與 HPDMA1 各 16 個同時通道，共 32 個（§3.10） | 8 路捕捉 + 2 個 ADC 足夠；USB OTG_HS 有自己的 DMA。各計時器通道對應的 DMA 請求編號要看 RM0477（未查） |
| 5 | **LQFP 封裝**（§5.3） | **r2 更正**：H7S3 的三種 LQFP 都有 USB HS PHY（OTG_HS_DM／DP = PM5／PM6）與 UCPD（UCPD_CC1／CC2 = PM0／PM1）：**STM32H7S3V8T6（LQFP100，腳 80／81、73／74）、STM32H7S3Z8T6（LQFP144，腳 118／119、111／112）、STM32H7S3I8T6（LQFP176，腳 143／144、136／137）**。**STM32H7S7I8T6（LQFP176）不能用**：H7S7 的 LQFP176 是 GFx 腳位，沒有 OTG_HS（Table 3 該型號為 -/1/-；Table 21 LQFP176 GFx 欄為 -）。r1 說「只有 LQFP176」是 PDF 擷取時腳位欄錯位造成的錯誤 | LQFP 可選 LQFP100／144／176（限 H7S3）；依 ADC 快速通道數選（第 11 項） |
| 11 | ADC 快速通道腳位（§5.2、§5.3） | 快速通道為 ADC12_INP0～INP5（兩顆 ADC 共用）：PA0 = INP0、PA1 = INP1、PA6 = INP3、PB1 = INP5、PC4 = INP4、PF11 = ADC1_INP2、PF13 = ADC2_INP2。**LQFP100：4 個**（PA0、PA1、PA6、PB1，沒有 PC4、PF11）；**LQFP144：5 個**（加 PC4）；**LQFP176：6 個**（加 PF11，僅 ADC1）。腳位都是 FT_h | 4 路 AFE 剛好用完 LQFP100 的快速通道、沒有備用；LQFP144 多 1 個。VCCx／VIO 回讀用慢速通道即可 |
| 6 | ADC 規格的封裝條件（§3.7、PoC-2） | 快速通道取樣率（Table 107 註 3）「only valid on BGA packages」；精度表（Table 109 註 1）「values for LQFP packages might differ」 | 選 LQFP176 時，ENOB ≥ 9 bit、5 MSPS 要靠 PoC-2 實測確認，資料手冊不保證 |
| 7 | ADC 類比看門狗（§3.4 觸發） | 有；可監控一個、部分或全部通道，超出門檻產生中斷（§3.20）。每顆 ADC 的看門狗數量與設定方式在 RM0477 | 觸發功能可以用，數量待 RM 確認 |
| 8 | 雙 ADC 交錯最高取樣率（§3.3） | 資料手冊只寫支援交錯取樣；最高速率未公布（RM0477） | 維持「約 10 MSPS，待 PoC-3」 |
| 9 | EN 控制腳 FT 耐壓（§5.1） | ADC 與一般 I/O 多為 FT_h（5 V-tolerant）；MCU 未上電時絕對最大額定約 MIN(VDD, VDDA, …) + 4.0 V ≈ 4.0 V（Table 23、Table 26） | 維持規格現有做法：VCCB 只在 MCU 運作時存在。EN 腳實際選哪支、是否為 FT，在原理圖階段確認 |
| 10 | 雙 ADC 同步模式勘誤（§5.3） | ES0596 §2.7.6：雙 regular 同步模式 + 單一 DMA 且 OVRMOD = 0 時，從屬 ADC 資料會錯位；解法為 OVRMOD = 1 或用兩個 DMA。§2.7 的 6 條 ADC 勘誤都有解法，沒有一條影響精度 | 規格 §5.3 已提，補上解法即可 |

> 更正（2026-12-22，規格 #41／Q-33）：第 2 項「TIM2 + TIM5 建議不變」不適用於 LQFP144。TIM5 的捕捉腳只有 PA0～PA3，與 AFE 快速 ADC 腳衝突，改用 TIM3 + TIM4，ADC 觸發改用 TIM2。

## 2. 尚未查證
- RM0477：計時器捕捉通道的 DMA 請求對應、ADC 類比看門狗數量、雙 ADC 交錯的最小延遲與最高速率。
- H7R3／H7R7（R 系列）資料手冊：推定與 S 系列相同（差別在安全功能），未打開驗證。

## 3. 查證方法
- DS14359：Table 3（型號與周邊數量）、§3.10（DMA）、Table 13（計時器比較）、§3.20（ADC）、§3.36（計時器）、Table 21（腳位，欄位順序：TFBGA100、UFBGA144 GP／GFx、UFBGA169 GFx／GP、UFBGA176 GP、LQFP176 GP／GFx、UFBGA176 GFx、WLCSP101、TFBGA225 OCTO／HEXA、VFQFPN68、LQFP100、LQFP144）、Table 107／109（ADC）、Table 124（計時器）。
- r2：Table 3 與 Table 21 以 Markdown 版（結構化表格、含 colspan）核對；r1 的 PDF 擷取在 Table 21 把 LQFP100／144 的腳位號碼錯放到別列。第 1～4、6～10 項也用 Markdown 版重新核對，結果不變。
- 擷取文字檔：`C:\Users\user\AppData\Local\Temp\claude\s\573641573671\scratchpad\ds\ds.txt`（暫存，非專案檔案）。
