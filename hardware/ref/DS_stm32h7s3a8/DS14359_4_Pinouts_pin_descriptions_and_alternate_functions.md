# 4 Pinouts, pin descriptions and alternate functions

#### Figure 6. TFBGA100 SMPS pinout[^a]![MSv55547V3](DS14359_77.svg)

#### Figure 7. UFBGA144 SMPS pinout![MSv55548V3](DS14359_78.svg)[^a]

#### Figure 8. UFBGA169 SMPS pinout[^a]![MSv55553V3](DS14359_82.svg)

#### Figure 9. UFBGA144 GFx with SMPS pinout![MSv55543V3](DS14359_73.svg)[^a]

#### Figure 10. UFBGA169 GFx with SMPS pinout[^a] ![MSv55554V3](DS14359_83.svg)

#### Figure 11. UFBGA176 SMPS pinout[^a]![](DS14359_79.svg)

#### Figure 12. UFBGA176 SMPS GFx pinout[^a]![](DS14359_74.svg)

#### Figure 13. LQFP176 SMPS pinout[^a]![](DS14359_80.svg)

#### Figure 14. LQFP176 GFx with SMPS pinout[^a]![](DS14359_75.svg)

#### Figure 15. WLCSP101 with SMPS pinout[^a]![MSv55555V3](DS14359_84.svg)

#### Figure 16. TFBGA225 OCTO with SMPS pinout[^a][^b]![](DS14359_72.svg)

#### Figure 17. TFBGA225 HEXA with SMPS pinout[^a][^b]![](DS14359_71.svg)

#### Figure 18. VFQFPN68 GP pinout[^a]![](DS14359_76.svg)

#### Figure 19. LQFP100 GP pinout[^a]![](DS14359_81.svg)

#### Figure 20. LQFP144 GP pinout![](DS14359_70.svg)[^a]

## 4.1 Pin descriptions

 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="2723499">Table 20. <a id="table%114" name="XREF_56052__Table_25__Legend_abbreviations_used_in_the_pinout_table%114">Legend/abbreviations used in the pinout table</a></h4></caption><col width="60.76px"/><col width="92.58px"/><col width="148.79px"/><col width="312.05px"/><thead><tr height="28.00px"><th colspan="2"><p class="TableHeadC"><a id="2723507" name="42_TableHeadC_2723507"></a>Name</p></th><th><p class="TableHeadC">Abbreviation</p></th><th><p class="TableHeadC">Definition</p></th></tr></thead><tr height="37.33px"><td colspan="2"><p class="TableBodyC">Pin name</p></td><td colspan="2"><p class="TableBodyC">Unless otherwise specified in brackets below the pin name, the pin function during and after reset is the same as the actual pin name</p></td></tr><tr height="22.67px"><td colspan="2" rowspan="3"><p class="TableBodyC">Pin type</p></td><td><p class="TableBodyC">S</p></td><td><p class="TableBodyL">Supply pin</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">I</p></td><td><p class="TableBodyL">Input only pin</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">I/O</p></td><td><p class="TableBodyL">Input/output pin</p></td></tr><tr height="22.67px"><td colspan="2" rowspan="13"><p class="TableBodyC">I/O structure</p></td><td><p class="TableBodyC">FT</p></td><td><p class="TableBodyL">5V-tolerant I/O</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">TT</p></td><td><p class="TableBodyL">3.6V-tolerant I/O</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">B</p></td><td><p class="TableBodyL">Dedicated BOOT pin</p></td></tr><tr height="37.33px"><td><p class="TableBodyC">RST</p></td><td><p class="TableBodyL">Bidirectional reset pin with embedded weak pull-up resistor</p></td></tr><tr height="22.67px"><td colspan="2"><p class="TableBodyC" style="font-weight:Bold;"><span class="Bold" style="font-family : Arial ; font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">Option for TT or FT I/Os<a id="1" name="DB%20STM32H7RS%20pindesc_DB%20STM32H7RS%20pindesc_FTB_1"></a><a href="#DB%20STM32H7RS%20pindesc_DB%20STM32H7RS%20pindesc_FTH_1"><sup>1</sup></a></span></p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_a</p></td><td><p class="TableBodyL">I/O, with analog switch function supplied by V<sub>DDA</sub></p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_f</p></td><td><p class="TableBodyL">I/O, Fm+ capable</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_h</p></td><td><p class="TableBodyL">I/O with high-speed low-voltage mode (HSLV)</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_s</p></td><td><p class="TableBodyL">I/O supplied only by V<sub><span class="Subscript" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">DDXSPIx</span></sub></p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_t</p></td><td><p class="TableBodyL">I/O with tamper function functional in VBAT mode</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_c</p></td><td><p class="TableBodyL">I/O power delivery</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_d</p></td><td><p class="TableBodyL">I/O i/o dead battery</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">_u</p></td><td><p class="TableBodyL">I/O with USB function supplied by V<sub><span class="Subscript" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">DD33USB</span></sub></p></td></tr><tr height="37.33px"><td colspan="2"><p class="TableBodyC">Notes</p></td><td colspan="2"><p class="TableBodyL">Unless otherwise specified by a note, all I/Os are set as analog inputs during and after reset.</p></td></tr><tr height="37.33px"><td rowspan="2"><p class="TableBodyC">Pin functions</p></td><td><p class="TableBodyC">Alternate functions</p></td><td colspan="2"><p class="TableBodyL">Functions selected through GPIOx_AFR registers</p></td></tr><tr height="37.33px"><td><p class="TableBodyC">Additional functions</p></td><td colspan="2"><p class="TableBodyL">Functions directly selected/enabled through peripheral registers</p></td></tr></table><div class="Table_FootNotes"><p class="TableFootnote"><a id="1" name="DB%20STM32H7RS%20pindesc_DB%20STM32H7RS%20pindesc_FTH_1"></a><a href="#DB%20STM32H7RS%20pindesc_DB%20STM32H7RS%20pindesc_FTB_1">1.</a>The related I/O structures in the table below are a concatenation of various options. Examples: FT_hat, FT_fs, TT_a.</p></div></div>

[^a]: The above figure shows the package top view.
[^b]: The above figure shows the package top view
