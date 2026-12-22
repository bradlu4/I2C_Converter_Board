# ADR-004：USB Type-C 連接電腦 + DC jack 替代電源

- 日期：2026-12-19
- 狀態：已接受（負責人裁定 Q-2）
- 相關需求：R-03、R-16；規格 v1.1 §2、§5.4

## 背景
v1.0 只說要用 USB 3 SuperSpeed 連到 PC，接頭形式沒有定，板子也只靠 USB 供電。

## 選項
| 選項 | 優點 | 缺點 |
|---|---|---|
| USB 3.0 Micro-B／Type-B | 沒有正反插問題，電路最簡單 | 接頭過時，線材不好找 |
| **USB Type-C** | 現行標準、線材好找、預設就有 900 mA～1.5 A 可用 | SuperSpeed 要處理正反插（PHY 支援翻轉，或加 mux） |
| 只靠 USB 供電 | 電路簡單 | 某些 PC／Hub 埠供電不足時沒有備案 |
| **USB + DC jack** | 有替代電源 | 要做電源 OR，並防止倒灌 VBUS |

## 決策
- 用 **USB Type-C**，板子是 UFP（sink）：CC1／CC2 各接 5.1 kΩ Rd，不做 PD。
- ~~SuperSpeed 正反插：先查 CH32X315 的 USB3 PHY 是否支援翻轉；不支援就加 SuperSpeed 2:1 mux。~~ → 2026-12-19 依 ADR-002 改走 USB 2.0 HS，兩組 D+／D− 並接即可，**不需要 mux**。CC 可只用 Rd，或接 STM32H7R/S 內建的 UCPD。
- 加 **DC jack** 當替代電源，**輸入範圍 5～12 V**（2026-12-19 裁定 Q-7）。接頭用 **5.5×2.1 mm 標準圓形 DC jack**（中心正極、PCB 通孔直角型、3 pin、額定 ≥ 2 A／≥ 16 V）。原本指定的「J0303」查不到 PCB 型零件（Kobiconn 163-0303 是接線材用的線上型、2.5 mm），所以改用常見規格（Q-9）。
- VBUS 與 DCIN 用**理想二極體 OR** 合併成 VSYS，DC jack 優先；任何情況下都**不可以倒灌 VBUS**。
- VSYS 範圍變成約 4.4～12 V，所以 6 V 電源軌改用**升降壓**，3.3 V 改用 **buck**。

## 影響
- 新增零件：Type-C 接頭、DC jack、理想二極體 OR 控制器／元件、反接保護（SS mux 已不需要）。
- 電源架構從「VBUS 升壓」改成「VSYS 升降壓」。
- 驗收：DC jack 與 USB 同時接上、各自單獨接上時都要正常，而且量測 VBUS 沒有倒灌。
- 只接 DC jack 時，板子有電但沒有資料連線，轉換器維持預設關閉。

## 修訂（2026-12-22，Q-25）
- 合併電路採用 **TPS259470A × 2**（eFuse：限流、反接、防倒灌、優先權切換），取代「理想二極體 OR 控制器 + 另外的保護元件」。
- DCIN 加雙向 TVS（SMAJ13CA）與 **RC 阻尼**（2.2 µF，並聯 22 µF 串 0.68 Ω）。只加 TVS 時，反接 12 V 熱插拔仍超過 eFuse 的 −15 V 下限。
- 6 V 升降壓只供 VCCx LDO；AFE 改由 3.8 V buck + LDO 供電。
- VSYS 儲能電容與 500 mA 目標待 Q-26。詳見 `docs/research/電源輸入與升降壓_選型.md`。
