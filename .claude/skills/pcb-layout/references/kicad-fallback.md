# 退回 KiCad 畫板

EasyEDA 匯入無法達到 0 差異時使用。需要負責人同意。

佈局前：
1. 把 `USB_DP`／`USB_DM` 改為 `USB_D+`／`USB_D-`（`gen_usb.py`、`gen_mcu.py`、`check_netlist.py`）。實測 KiCad 10.0.5 不把 DP／DM 當差動對。
2. 使用者在 KiCad 建立 4 層 PCB，用「從原理圖更新 PCB」匯入零件，疊構手動輸入 JLC04161H-7628。
3. 關閉 KiCad，經使用者同意後套用規則（不加 `--write` 只列變更）：
   ```
   python .claude/skills/pcb-layout/scripts/apply_settings.py hardware/kicad/I2C_Converter_Board.kicad_pro --write
   ```
4. J901 焊盤區的差動間距錯誤是預期結果，在 DRC 視窗逐項排除。不要加規則例外，實測會連主線的違規一起漏掉。

`kicad-cli` 直接對專案執行會留下 `.kicad_prl`，先複製到暫存資料夾。DRC 訊息跟著介面語言改變，程式要比對 JSON 的 `type`。

## KiCad → JLCPCB

1. 更新 PCB（由原理圖），鋪銅重建，存檔。
2. 產生製造檔，輸出資料夾用版次命名：
   ```
   python .claude/skills/pcb-layout/scripts/fab_package.py hardware/kicad/I2C_Converter_Board.kicad_pro -o hardware/fab/revA
   ```
   - 結束代碼 1：DRC 有錯，沒有輸出製造檔。只有負責人逐項接受後，才加 `--allow-drc-errors`。
   - 結束代碼 2：輸入有誤或匯出失敗。
3. 讀 `report.txt`：缺料號、有料號沒座標、背面零件、要核對方向的零件。
4. 用 KiCad 的 GerbView 開啟 `gerbers.zip`，檢查板框、鑽孔、防焊開窗、內層挖空區與絲印。
5. 使用者自行上傳到 JLCPCB，並核對：
   - 4 層、1.6 mm、外層 1 oz、內層 0.5 oz、ENIG、綠色防焊
   - 阻抗控制選 **JLC04161H-7628**
   - 開啟生產檔案確認
   - 貼片預覽中逐顆核對 Pin 1 與極性。JLCPCB 的角度基準可能與 KiCad 不同，要在預覽中修正，不要改封裝
   - 重查庫存；換料要對照規格，並經負責人核准
6. 首版建議製板 5 片、貼片 2 片。記錄 git commit、製造檔與訂單日期。

腳本不做角度修正。需要自動修正時，可評估第三方外掛 Fabrication Toolkit，但仍要核對預覽。
