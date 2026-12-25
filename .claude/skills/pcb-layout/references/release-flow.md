# 出圖、下單與首次上電

## 從 EasyEDA 出圖

1. 重建全部覆銅，DRC 歸零，匯出網路表並再次用 `compare_netlist.py` 與基準比對。有核准的電路變更時，差異必須剛好等於那些變更。
2. 用 `easyeda_api/export.js` 匯出 `sch`、`pcb`、`bom`、`pnp`、`gerber`，再產生打樣包並核對角度：

   ```bash
   python .claude/skills/pcb-layout/scripts/easyeda_fab.py <匯出資料夾> hardware/easyeda_import/parts.json hardware/pcb/geometry.json hardware/pcb/placement_v3.json -o hardware/fab/<版次>
   python .claude/skills/pcb-layout/scripts/check_rotation.py hardware/fab/<版次>/cpl_jlcpcb.csv hardware/fab/<版次>/bom_jlcpcb.csv hardware/pcb/geometry.json hardware/pcb/placement_v3.json
   ```

   JLCPCB 的 0° 是它自己元件庫封裝的方向，所以每種料號要有修正角度（`assets/jlcpcb_parts.json`）。**極性件要比對腳位功能，不能只比焊盤編號**：LED 在元件庫的第 1 腳是陽極，KiCad 是陰極，第一版因此把 3 顆 LED 算反，焊盤疊合檢查也看不出來。元件庫沒有的封裝只能靠上傳後的預覽確認。
3. 用 `check_gerber.py` 重建連線，再用獨立的檢視器（`draw_gerber.py` 或 KiCad 的 GerbView）檢查板框、鑽孔、防焊開窗、內層挖空區、絲印。用畫板軟體自己看，看不出匯出錯誤。
4. BOM 逐列核對 LCSC 料號，對照 board 檔第 9 節。**不接受軟體自動配對的替代料**，尤其是 REF3430、LTC6269 與 0.1% 電阻。
5. 記錄 git commit、EasyEDA 版本、製造檔與訂單日期。

## 使用者下單時核對

「Order PCB」會把 Gerber 上傳到伺服器，由使用者自己按；也可以手動上傳上述檔案。
- 4 層、1.6 mm、外層 1 oz、內層 0.5 oz、ENIG、綠色防焊
- 阻抗控制選 **JLC04161H-7628**，開啟生產檔案確認
- 貼片預覽逐顆核對 Pin 1 與極性
- 重查庫存；換料要對照規格，並經負責人核准
- 首版建議製板 5 片、貼片 2 片

## 首次上電

依設計計劃 P3 與 PoC：
1. 目視、X-ray（無引腳 IC），量各電源軌對地阻抗。
2. 限流電源由低到高上電，依序確認 VSYS、3V3；V6、3V8、AFE、VCCA、VCCB 應保持關閉。
3. **未燒錄**的板子用 C 對 C、A 對 C 線各試正反兩面，VBUS 都要出現（Q-34）。
4. SWD 連線後再逐一開啟電源軌，AFE_VEE 要在 −0.20～−0.30 V。
5. PoC-9 反接熱插拔峰值、PoC-4 節點電容與補償調整。
