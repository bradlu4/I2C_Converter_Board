# I2C 轉換板（Level Shifter + 非干擾取樣 + USB3 串流）

開發階段使用的 I2C 除錯工具：夾在兩個不同電壓域的 I2C 裝置之間，負責雙向電平轉換，同時對兩側 SDA/SCL 做高阻抗類比取樣，透過 USB 3 串流到 PC，用來顯示波形及解碼 I2C 協議。

- 規格原件：[docs/spec/I2C_轉換板_產品規格_v1.0_中文.docx](docs/spec/I2C_轉換板_產品規格_v1.0_中文.docx)（v1.0，2026-12-19）
- 最新規格：[docs/spec/I2C_轉換板_產品規格_v1.1_中文.docx](docs/spec/I2C_轉換板_產品規格_v1.1_中文.docx)（v1.1 草案，待簽核；原稿 [spec_v1.1.md](docs/spec/spec_v1.1.md)）
- 目前階段：**P0 需求凍結**（v1.1 待簽核；還沒開始畫電路）

### 修改規格的方式
Markdown 原稿是唯一的編輯來源，Word 檔由它產生（需要 pandoc）：

```powershell
cd docs/spec; python build_spec.py spec_v1.1.md "I2C_轉換板_產品規格_v1.1_中文.docx"
```

方塊圖的原始碼是 `docs/spec/figures/make_block_diagram_v1.1.py`（需要 matplotlib）。

## 目錄結構

| 路徑 | 用途 |
|---|---|
| `docs/spec/` | 規格書：v1.0 原件（不修改）、v1.1 Markdown 原稿與 Word 檔、圖檔、建置腳本 |
| `docs/01_requirements_analysis.md` | 需求拆解、規格書內部的矛盾、待釐清問題 |
| `docs/02_feasibility_analysis.md` | 各模組的技術可行性、計算結果、風險 |
| `docs/03_design_plan.md` | 階段計劃、交付物、Gate 審查、驗證計劃 |
| `docs/decisions/` | 設計決策紀錄（ADR），每個關鍵選型一份 |
| `hardware/` | 原理圖、PCB、BOM（P2 起） |
| `firmware/` | MCU 韌體（P1 PoC 起） |
| `software/` | PC 端擷取／顯示／解碼軟體 |
| `test/` | 測試計劃、測試治具、量測紀錄 |
| `worklog.md` | 工作日誌（依日期記錄進度與決策） |

## 文件慣例

- 文件以繁體中文撰寫，檔名用英文，方便版本控制及跨平台使用。
- 每個關鍵決策都要在 `docs/decisions/` 新增一份 ADR，並在 `worklog.md` 記一行。
- 文件中標示「待查證」的零件參數，正式選用前必須比對原廠 datasheet 的最新版本。
