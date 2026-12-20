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
| 2026-12-19 | P1 | SIM-1 r3：最大 Cbus 改為向下取整（CSV 改存 3 位小數，避免 247.96→248）；加算 5 pF 取樣點上限（Fm 4.7k 70 pF 等）；S1-3 建議以 5 pF 上限計算；發現規格 §5.1 現值 Fm 2.2k「161 pF」是進位錯誤（實為 160.94 → 應為 160 pF） | hardware/sim/SIM-1/ |
| 2026-12-19 | P1 | 決議：取樣點電容上限收緊為 ≤ 3 pF（原 ≤ 5 pF）。§5.1 表改用 3 pF 扣除後的向下取整值（247／533／72／157／351 pF）；新增 S1-5：3 pF 預算分配，運放 Cin 選型條件 ≤ 1.5 pF。PoC-4 改 ≤ 3 pF；規格 v1.1 待核准後一併修改 | hardware/sim/SIM-1/README.md r4、03_design_plan.md |
| 2026-12-19 | P1 | S1-1～S1-5 核准並寫入規格 v1.1（變更 #20、Q-11）：取樣點 ≤ 3 pF、運放 Cin ≤ 1.5 pF、§5.1 表 247／533／72／157／351 pF、§7 非干擾驗收改兩條；PoC-6 同步修改；docx 重建 | spec_v1.1.md、03_design_plan.md、docx |
| 2026-12-19 | P1 | SIM-2 完成（ngspice，PCA9306 等效電路依 datasheet SCPS113O；矩陣 312 組 + 最大電容二分搜尋 109 組）。發現：(1) 規格 §5.1「VREF2 = VCCB」是 datasheet 圖 8-2 的錯誤接法，應 EN 與 VREF2 短接經 200 kΩ 接 VCCB；(2) VCCA 需吸收最多 18.3 µA 偏壓電流 → 加 47 kΩ 洩放；(3) 經轉換器高壓側 tr 最多慢 49%，§5.1 表需改為每側 157／188／39／97／188 pF；(4) 1 kΩ 上拉時 B 驅動 A 側 VOL 超過 VIL → 韌體灌電流互鎖；(5) §6 預算需明定每條線。另修正 ngspice 掃描記憶體洩漏（destroy all）。建議 S2-1～S2-6 待核准 | hardware/sim/SIM-2/、hardware/sim/common/ |
| 2026-12-20 | P0 | Q-12 裁定（ADR-008）：不改純邏輯分析，改混合擷取架構。每條線 2 顆比較器（30%／70% VCC，VCCx 電阻分壓）接在 AFE 緩衝之後 → 計時器捕捉，負責 tr／tf、解碼、START 觸發；ADC 只量電平，要求放寬為每通道 ≥ 1 MSPS，交錯模式降為選用；ES0596 勘誤不再影響解碼。最壞資料量約 16 MB/s。新增 SIM-8、PoC-7；規格變更 #21；ADR-007 修訂 | ADR-008、spec_v1.1.md、ADR-002/007、03_design_plan.md、方塊圖 |
| 2026-12-20 | P1 | S2-1～S2-6 核准（Q-13），寫入規格 v1.1 變更 #22：EN／VREF2 短接經 200 kΩ 接 VCCB、VREF2 100 pF、開啟後等 0.1 ms；EN 控制腳需 5 V-tolerant，VCCA／VCCB LDO 致能由 MCU 控制並下拉（VCCB 只在 MCU 運作時存在；不採 NMOS 方案，因 MCU 未上電時會打開轉換器）；VCCA 47 kΩ 洩放；上拉互鎖採保守規則（≤ 3 mA／2 mA）。寫 S2-4 時發現原報告低估影響：兩側 2.2 kΩ 在 6 組電壓下也被禁止，S2-3 表的最差情況落在被禁止組合 → 補跑 47 組允許組合（全部 VOL 合格），§5.1 表改為依上拉組合列出（Fm：4.7/4.7 39、2.2/4.7 49、4.7/2.2 84、2.2/2.2 99、1.0/4.7 57 pF）；S2-6 改為 PC 軟體選允許組合中可接電容最大者 | spec_v1.1.md、hardware/sim/SIM-2/（README r2、sim2_allowed.csv）、03_design_plan.md |
