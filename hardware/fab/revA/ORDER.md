# 打樣包 rev A（2026-12-25）

由 EasyEDA Pro 4.1.140 正式工程匯出，**尚未上傳或下單**。檢查結果在第 7 節。

## 檔案

| 檔案 | 用途 | 上傳 |
|---|---|---|
| `gerbers.zip` | 4 層銅、防焊、鋼網、絲印、板框、鑽孔 | PCB 頁 |
| `bom_jlcpcb.csv` | JLCPCB 貼片零件（88 種、297 顆） | PCBA 頁 |
| `cpl_jlcpcb.csv` | 貼片座標與角度 | PCBA 頁 |
| `optional_ic_bom.csv`、`optional_ic_cpl.csv` | 選用：7 顆自備 IC 也交給 JLCPCB 貼時，要加進上面兩個檔案的列 | 併入後上傳 |
| `hand_solder.csv` | JLCPCB 不貼的 17 顆 | 不上傳 |
| `assembly_top.pdf` | 裝配圖；第 2 頁是手焊件，第 3 頁是要核對方向的零件 | 不上傳 |
| `report.txt` | 打包紀錄 | 不上傳 |

## 1. 付款前要決定或確認

| 項目 | 建議 | 狀態 |
|---|---|---|
| 走線 v1、100 × 80 mm 板框 | — | 負責人已核准（2026-12-25） |
| 設計檔存進 git | 先 commit 並另存一份 EasyEDA 工程，再把 commit 填入第 6 節。目前佈局與打樣檔都還沒 commit，下單後會無法還原 | **未完成** |
| MAX962 未停產（規格 Q-28、Q-32） | 取得 ADI 或代理商**書面確認**，並一次買足樣品與首批用量。板上只有 SO-8 焊盤，沒有替代料 | **未完成** |
| ERA-3ARB302V 供貨（規格 Q-32） | LCSC C2088761 有 3,842 顆（2026-12-25），需 8 顆 | 請負責人確認結案 |
| L-5 貼片範圍 | 全部 Top 面，JLCPCB 貼 297 顆。U801、U601～U606 建議也交給 JLCPCB（見第 4 節） | 待決定 |
| L-6 PoC-4／8／9 未完成 | 接受「先做板、之後只改零件值」 | 待決定 |
| L-7 C108（220 µF）未定料 | 焊盤是 8 × 10 mm 鋁電解，付款前只需確認這個尺寸可用；換尺寸要重排電源輸入區 | 待決定 |
| L-8 鋼網厚度 | TI 圖面：U101／U102 用 0.100 mm，U201 用 0.125 mm。先問 JLCPCB 客服能提供哪些厚度，再由負責人選定並填入第 3 節備註 | 待詢問 |

## 2. PCB 選項

| 選項 | 選擇 |
|---|---|
| 尺寸／層數 | 100 × 80 mm／4 層 |
| 數量 | 建議 5 片 |
| 板厚 | 1.6 mm |
| 外層／內層銅厚 | 1 oz／0.5 oz |
| 表面處理 | ENIG |
| 防焊／絲印 | 綠／白 |
| 阻抗控制 | 是，疊構 **JLC04161H-7628** |
| Via | 防焊覆蓋（tented）；最小孔 0.2 mm、外徑 0.5 mm |
| 板上訂單編號 | 選移除；若不能移除，選印在底面（底面沒有絲印） |
| Confirm Production file | **是** |

訂單備註（可直接貼上）：

```text
1. Impedance: USB differential pair on L1 (0.247 mm width, 0.152 mm gap, reference L2) = 90 ohm, stackup JLC04161H-7628.
2. The openings in the L2 and L3 copper under J501-J504 and around U601/U602 are intentional. Do not fill them.
3. J901: 0.194 mm between the locating hole and the nearest pad follows the connector manufacturer's footprint and is accepted.
4. Thermal vias inside the exposed pads of U202, U203, U301 and U302 are open on the bottom side on purpose.
5. Copper gaps below 0.09 mm exist only between vias or pads of the same net. They may be merged.
```

## 3. 貼片選項

- 服務選 **Standard**：無引腳電源 IC 多，Standard 有錫膏檢查（SPI），迴焊溫度也較低。
- 貼片面 Top，建議貼 2 片。
- 工藝邊與 fiducial 由 JLCPCB 加。I2C 與 USB／DC 接頭在上下板邊，**工藝邊要加在左右兩側**。
- 有「確認零件擺放（Confirm Parts Placement）」選項時要勾選。
- 手焊件的焊盤也有鋼網開孔，迴焊後會留下焊錫，這是正常現象。

貼片備註（先把 `<...>` 換成決定的鋼網厚度；若採用第 4 節的選用檔，沿用同一份備註即可）：

```text
Stencil thickness: <value agreed with JLCPCB support>.
Please confirm the orientation of all ICs, diodes, LEDs, J801, J901 and C603/C613/C623/C633 with us before soldering.
Trimmer capacitors C603/C613/C623/C633: the rotor (adjusting screw) terminal must be on the GND pad.
Parts that are not in the BOM must stay unfitted. No substitutes without our approval.
Add process rails on the left and right edges only, and remove them before shipping without bending the board.
```

工藝邊若沒有代為移除，請用分板工具，**不要用手折**：C219、C222 陶瓷電容離左側板邊只有 1.6 mm，彎板可能造成裂痕。

## 4. 先備料，再付款

以下是第三方或舊快照，**以下單當天的頁面為準**。數量以貼 2 片計，不含備品。

### 4.1 最可能卡住的零件

| 順序 | 位號 | 料號 | 2 片需要 | 已知供貨 | 核准替代 |
|---|---|---|---|---|---|
| 1 | U801 | STM32H7S3Z8T6 | 2 | DigiKey 美國 0（交期 52 週）、TME 115（2026-12-22） | STM32H7R3Z8T6（DigiKey 加拿大 864） |
| 2 | U601、U602 | LTC6269IMS8E#PBF | 4 | DigiKey 0；Mouser 資料矛盾（1,642 或 0） | LTC6269HMS8E#PBF；**不可用 -10 版** |
| 3 | U603～U606 | MAX962ESA+T | 8 | DigiKey 加拿大 1,562 | MAX962ESA+（約 95～139）；不可用 µMAX |
| 4 | U502、U503 | SN74CB3Q3125PWR（C2653302） | 4 | **LCSC 0** | 不可換封裝；見 4.3 |
| 5 | U402 | LM27761DSGR（C129351） | 2 | JLCPCB 未顯示；lcsc.com 0、szlcsc.com 541，兩者都沒有日期 | 無；見 4.3 |
| 6 | U401 | REF3430IDBVR（C2156866） | 2 | LCSC 29 | 不可換成 REF3430**T**IDBVR，腳位不同 |
| 7 | C603、C613、C623、C633 | JZ030（C5454540） | 8 | LCSC 64 | 無 |
| 8 | D101 | SMAJ13CA（C501890） | 2 | LCSC 56 | 其他廠牌要核准 |
| 9 | U403 | LT3090EDD#TRPBF（C580037） | 2 | LCSC 443 | 無 |
| 10 | R701、R705、R721、R725 | ERA-3ARB133V（13 kΩ） | 8 | LCSC 查無；向 DigiKey 等通路購買 | 要核准 |
| 11 | J101、D412、C108、排針 | 見 `hand_solder.csv` | — | 通路料；C108 待 L-7 | — |

### 4.2 這次新補料號的 20 顆精密電阻

原理圖沒有 LCSC 料號，2026-12-25 以原廠料號查到。**下單時請確認頁面上的原廠料號完全相同**；不符就從 BOM 刪掉該列，並從 CPL 刪掉對應位號，改為手焊。

| LCSC | 原廠料號 | 位號 | 2 片需要 | 庫存 |
|---|---|---|---|---|
| C4139821 | MCU0805MD5104BP500（5.1 MΩ、0.1%、25 ppm） | R601、R602、R611、R612、R621、R622、R631、R632 | 16 | 1,213 |
| C2073438 | ERA-3ARB202V（2 kΩ、0.1%、10 ppm） | R702、R703、R706、R707、R722、R723、R726、R727 | 16 | 2,767 |
| C2088761 | ERA-3ARB302V（3 kΩ、0.1%、10 ppm） | R704、R708、R724、R728 | 8 | 3,842 |

### 4.3 缺料與自備 IC 怎麼處理

| 零件 | 交給 JLCPCB 貼（寄料或代購） | 自己焊 |
|---|---|---|
| U502、U503 | BOM、CPL 不變；料要先進到你的 JLCPCB 零件庫 | 刪 BOM 的 C2653302 列、CPL 的 U502 與 U503 列 |
| U402 | 同上 | 刪 BOM 的 C129351 列、CPL 的 U402 列；無引腳，要用熱風 |
| U801、U601～U606（**建議交給 JLCPCB**） | 把 `optional_ic_bom.csv`、`optional_ic_cpl.csv` 的資料列（不含標題）加到 BOM、CPL，並填入零件庫給的料號 | 不用改檔。U601／U602 底部散熱墊（AFE_VEE）沒有 via，**烙鐵焊不到，要用熱風或加熱台** |

**不接受網站自動配對的替代料。**

手焊 U601／U602 後，要局部清洗附近的助焊劑：5.1 MΩ 節點怕殘留漏電。微調電容與按鍵能否泡洗尚未查證，查到前不要整板清洗。

## 5. 貼片預覽核對

JLCPCB 以自己元件庫的 0° 方向顯示零件，所以要逐顆對照 `assembly_top.pdf`（深紅色焊盤是第 1 腳或陰極）。方向焊錯會讓整片板子失效，這一步不能省。

**先看這些，角度是推定值或特別容易看漏：**

| 位號 | 正確樣子 |
|---|---|
| U101、U102、U204、U301、U302、U403 | 第 1 腳在深紅色焊盤。U301／U302 最不確定 |
| U801、U601～U606（採用選用檔時） | 第 1 腳在深紅色焊盤 |
| J801 | 第 1 腳在**左下角**（絲印「1」旁） |
| J901 | 開口朝**下板邊**，接點排朝板內；A1 在深紅色焊盤 |
| C603、C613、C623、C633 | 轉子（調整螺絲）端在 GND，也就是**淺色**焊盤；深色是 AFE 節點 |
| D801、D802、D803 | **陰極在深紅色焊盤（GND）**。反了預覽看起來仍然正常，要看極性標記 |
| SW801、SW802 | 每支腳都落在焊盤上，長邊與板子的短邊平行 |

U201、U402 請特別確認**每個焊盤都對齊**，不只看方向。再看由同系列料推得的 U202、U303、U502、U503、U701～U703，最後看其餘已比對元件庫的 D401、D411、J502、J504、Q501、U201、U203、U401、U402、U501、Y801。

方向錯誤時在預覽中旋轉，並把正確角度記回 `.claude/skills/pcb-layout/assets/jlcpcb_parts.json`。

## 6. 訂單紀錄（下單後填）

| 項目 | 內容 |
|---|---|
| 下單日期 | |
| 訂單編號 | |
| git commit | |
| gerbers.zip SHA-256 | `53b0d5f175b5f8e1e6a6b18d580ebcf47d2e1649d3bbdcca0ae5554f926e9ead` |
| 換料與方向修正 | |

## 7. 檢查結果（2026-12-25，用本包的匯出檔）

| 檢查 | 結果 |
|---|---|
| EasyEDA DRC（正式工程關閉後重開） | 只有 6 項已知提示：5 段 VBUS 出腳處線寬、1 段 USB 差動對 (53.45, 11.13) |
| KiCad DRC（走線 v1） | 0 錯誤、0 未連接。之後只改過絲印，銅箔、防焊、鋼網、板框與鑽孔逐一比對，沒有變動 |
| 網路表：原理圖與 PCB 各自對 KiCad 基準 | 356 件、238 網路、1,103 支腳，0 差異 |
| 由 Gerber 與鑽孔檔重建連線 | 1,128 個焊盤、995 個鍍通孔（988 個圓孔、7 個槽孔），0 短路、0 斷路、0 挖空錯誤 |
| 絲印 | 板面標示字高約 1.0 mm，I2C 排針腳名與部分位號約 0.84 mm，U602 約 0.7 mm；沒有壓到焊盤；印出的位號離自己的零件，都比離其他同類零件近 |
| BOM、CPL 對核准資料 | 356 件全部歸類：貼片 297、手焊 17、不上件 9、測試點與固定孔 33 |
| CPL 角度 | 197 顆以 EasyEDA 內建元件庫封裝疊合，焊盤與極性都正確；100 顆元件庫沒有，其中 15 顆方向有影響：U201、U401、U402 改用 EasyEDA 公開資料比對過，其餘 12 顆是推定值，見第 5 節 |

**還沒做，付款前建議完成：**

- 1:1 列印比對自建封裝與實物：U101／U102（RPW0010A）、U201（RNM0015A）、L201～L203（XFL4020）、微調電容（JZ）
- J801 用 KiCad 通用封裝。原廠尺寸圖的腳端總寬約 5.8 mm，在焊盤外緣 6.3 mm 之內；但原廠建議焊盤圖無法下載，尚未逐項核對
- 原理圖在 EasyEDA 內的目視檢查
- JLCPCB 網頁的 DFM 與貼片預覽（要上傳後才能做）

**已知並接受的事項：**

- 測試點 TP601（73.70, 34.70）、TP611（71.25, 34.90）、TP702（31.50, 57.05）周圍放不下位號，量測時請對照 `assembly_top.pdf`。小電阻、小電容大多也沒有印位號
- I2C 線電容估算 SDA_A 2.39、SCL_A 2.21、SCL_B 2.18 pF，超過 2 pF 預算；SDA_B 1.90 pF 符合。待 PoC-4 實測
- R101（0.68 Ω，DCIN 阻尼）的脈衝能力與偏壓下的有效電容，原廠資料未確認，待 PoC-9
- J101 絲印外框有一小段在板外，封裝外框線寬 0.10～0.12 mm，板廠可能修掉或變細，只影響外觀
