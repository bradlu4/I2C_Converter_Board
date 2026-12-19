# 工作日誌

| 日期 | 階段 | 內容 | 相關文件 |
|---|---|---|---|
| 2026-12-19 | P0 | 建立專案目錄；匯入規格書 v1.0；完成需求分析、可行性分析、設計計劃初稿 | docs/01~03 |
| 2026-12-19 | P0 | 依可行性分析的建議起草規格 v1.1（13 項變更、新增能力邊界／互鎖／精度章節、重繪方塊圖）；6 項【待確認】留待簽核 | docs/spec/spec_v1.1.md、.docx |
| 2026-12-19 | P0 | 負責人裁定 Q-1～Q-6：排針 + JST-SH 並存；USB Type-C + DC jack；START 觸發（韌體）＋ NACK／位址（PC 軟體）；v1 不做 ESD；Fm+ 以上不在範圍；目前只畫原理圖。新增 Q-7（DC jack 電壓）、Q-8（CH32X315 查證）。工具：KiCad 10 + LTspice + Python | spec_v1.1.md、ADR-004、ADR-007、03_design_plan §0 |
| 2026-12-19 | P0 | Q-7 裁定：DC jack 輸入 5～12 V，指定料號 J0303。公開資料查不到 PCB 型 J0303；Kobiconn 163-0303 為線上型（2.5 mm），不適用 → 新增 Q-9 待確認 | spec_v1.1.md §2/§5.4/§8、ADR-004 |
| 2026-12-19 | P0 | Q-9 裁定：DC jack 不用 J0303，改用常見 5.5×2.1 mm（中心正極、PCB 通孔直角、3 pin） | spec_v1.1.md、ADR-004 |
| 2026-12-19 | P0 | 負責人開放 MCU 改用主流大廠。重新評估：拿掉 Fm+ 後 USB 2.0 HS 已足夠（20 MB/s）；提議 STM32H7R/S（內建 USB HS PHY + UCPD、620 KB RAM），4ch × 2.5 MSPS。等待核准（牽涉拿掉 USB3） | ADR-002 |
| 2026-12-19 | P0 | ADR-002 核准：MCU 改 STM32H7R/S、USB 改 2.0 HS（Type-C 不需 SS mux）、4ch × 2.5 MSPS／1ch × 約 10 MSPS；規格、方塊圖、ADR-004／007、設計計劃同步更新；Q-8 改為 H7R/S 查證項目；PoC 改用 NUCLEO-H7S3L8 | spec_v1.1.md、ADR-002/004/007、02、03 |
| 2026-12-19 | P1 | SIM-1 完成（ngspice，483 組）：tr 增加 ≈ C_tap/Cbus，和 VCC 無關；R_iso 對 tr 無幫助（暫定 1 kΩ，由 SIM-3/4 決定）；取樣點 3 pF 時 Cbus ≥ 50 pF 才 < 10%；沒有任何合規組合被推出 I2C tr 上限。提議 S1-1～S1-4（取樣點目標 ≤ 3 pF、驗收改兩條、最大 Cbus 表扣取樣電容），待核准 | hardware/sim/SIM-1/ |
| 2026-12-19 | P1 | SIM-1 r2（依審查回饋）：撤回「沒有合規組合被推出 tr 上限」與「所需最小 Cbus」兩項結論（網格誤判）。新增二分搜尋：取樣點 3 pF 使各上拉最大 Cbus 減少約 3.1 pF（如 Fm 4.7k 75.3→72.2 pF）；tr 增加 < 10% 的門檻約 10 × 取樣點電容（3 pF 約 31～32 pF、5 pF 約 51～54 pF）。S1-3 改指 §5.1，且須和 S1-2 一起核准 | hardware/sim/SIM-1/ |
