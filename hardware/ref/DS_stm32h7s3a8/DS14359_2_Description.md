# 2 Description

STM32H7Sxx8 devices are based on the high-performance Arm® Cortex®-M7 32-bit RISC core operating at up to 600 MHz. The Cortex -M7 core features a floating point unit (FPU) which supports Arm double-precision (IEEE 754 compliant) and single-precision data-processing instructions and data types. The Cortex -M7 core includes 32 Kbytes of instruction cache and 32 Kbytes of data cache. STM32H7Sxx8 devices support a full set of DSP instructions and a memory protection unit (MPU) to enhance application security.

STM32H7Sxx8 devices incorporate high-speed embedded memories, 64 Kbytes of user flash memory and 128 Kbytes of system flash memory,and up to 620 Kbytes of RAM (including 128 Kbytes that can be shared between ITCM and AXI, including 64 Kbytes exclusively ITCM, including 128 Kbyte DTCM, including 64 Kbytes exclusively DTCM, including 32 Kbytes AHB and 4 Kbytes of backup RAM), as well as an extensive range of enhanced I/Os and peripherals connected to APB buses, AHB buses, 2x32-bit multi-AHB bus matrix and a multi layer AXI interconnect supporting internal and external memory access. To improve application robustness, all memories feature error code correction (one error correction, two error detections).

The devices embed peripherals allowing mathematical/arithmetic function acceleration (CORDIC coprocessor for trigonometric functions). All the devices offer two ADCs, a low-power RTC, 4 general-purpose 32-bit timers, 7 general-purpose 16-bit timers including one PWM timer for motor control, five low-power timers, and a cryptographic acceleration cell (CRYP), Public key acceleration (PKA), a secure AES coprocessor (SAES) and a memory cipher engine (MCE) The devices support one digital filter for external sigma-delta modulators or digital microphone with voice activity detection. They also feature standard and advanced communication interfaces.

- Standard peripherals:
<br>- Three I2Cs (One shared with I3C)
<br>- Three USARTs, four UARTs and one LPUART
<br>- Six SPIs, four I2Ss in Half-duplex mode. To achieve audio class accuracy, the I2S peripherals can be clocked by a dedicated internal audio PLL or by an external clock to allow synchronization (note that the five USARTs also provide SPI slave capability).
<br>- Two SAI serial audio interfaces
<br>- One SPDIFRX interface with four inputs
<br>- One SWPMI (single wire protocol master interface)
<br>- Management data input/output (MDIO) slaves
<br>- Two SDMMC interfaces
<br>- A USB OTG high-speed interface with full-speed capability
<br>- A USB OTG full-speed interface
<br>- A USB Type-C/USB Power Delivery interface
<br>- Two FDCANs interface
<br>- An Ethernet interface
<br>- Chrom-ART Accelerator
<br>- HDMI-CEC
- Advanced peripherals including:
<br>- A flexible memory control (FMC) interface
<br>- Two XSPI memory interfaces to support:
   a) one or two octo-SPI memories
   b) one octo-SPI and one 16-bit SPI memory
<br>- on-the-fly encryption/decryption (MCE) for XSPI (SPI, Quad, Octo, Hexa) or FMC external memory. Two type of encryption are supported for best protection or best performance.
<br>- A camera interface for CMOS sensors
<br>- NeoChrom graphic processor
<br>- An LCD-TFT display controller

Refer to [Table 3: STM32H7Sxx8 features and peripheral counts](DS14359_Part_1.md#XREF_76210__Table_3__STM32H7S3_features_and_peripheral_counts_(Secure_G1) for the list of peripherals available on each part number.

The device security and graphics features bu product line are shown in [Table 2](#XREF_39541__Table_2__Security_and_graphics_IP_availability_per_product2).


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1816705">Table 2. <a id="product2" name="XREF_39541__Table_2__Security_and_graphics_IP_availability_per_product2">Security and graphics IP availability per product line</a></h4></caption><col width="73.36px"/><col width="225.36px"/><col width="78.86px"/><col width="78.86px"/><col width="78.86px"/><col width="78.86px"/><thead><tr height="42.67px"><th><p class="TableHeadC"><a id="1816715" name="28_TableHeadC_1816715"></a>IP type</p></th><th><p class="TableHeadC">IP name</p></th><th><p class="TableHeadC">STM32H7R3<br/>GP</p></th><th><p class="TableHeadC">STM32H7R7<br/>GFx</p></th><th><p class="TableHeadC">STM32H7S3<br/>GP</p></th><th><p class="TableHeadC">STM32H7S7<br/>GFx</p></th></tr></thead><tr height="22.67px"><td rowspan="6"><p class="TableBodyL">Graphics</p></td><td><p class="TableBodyL">Neo-Chrom (GPU2D)</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Chrom-Art (DMA2D)</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Chrom-GRC (GFXMMU)</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Hardware codec (JPEG)</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">LCD-TFT</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Parallel display (FMC8/16)</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td rowspan="9"><p class="TableBodyL">Security</p></td><td><p class="TableBodyL">Life cycle support (HDP0/1/2)</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Root of trust (ST-iROT)</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td><td><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Debug authentication</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Secure firmware install (SFI)</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Root secure service (RSS)</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">HASH accelerator and PKA verification</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Crypto processor (Crypt, PKA, SAES)</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td><td><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">On-the-fly encryption/decryption (MCE)</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">N</p></td><td><p class="TableBodyC">Y</p></td><td><p class="TableBodyC">Y</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">True random number generator (TRNG)</p></td><td colspan="4"><p class="TableBodyC">Y</p></td></tr></table></div>


T

To reduce the power consumption some STM32H7Sxx8 devices include an optional step-down converter that can be used either for internal or external supply, or both.

STM32H7Sxx8 devices operate in the –40 to +85°C[^a] ambient temperature range from a 1.71 to 3.6 V power supply. The supply voltage can drop down to 1.71 V by using an external power supervisor the supply voltage must stay above 1.71 V with the embedded power voltage detector enabled.

Dedicated supply inputs for XSPI and USB are available to allow independent multiple voltage constraint and greater power supply choice.

A comprehensive set of power-saving modes allows the design of low-power applications.

STM32H7Sxx8 devices are offered in several packages ranging from 68 to 225 pins/balls. The set of included peripherals changes with the chosen device.

These features make STM32H7Sxx8 microcontrollers suitable for a wide range of applications:

- Motor drive and application control
- Medical equipment
- Industrial applications: PLC, inverters, circuit breakers
- Printers, and scanners
- Alarm systems, video intercom, and HVAC
- Home audio appliances
- Mobile applications, Internet of Things
- Wearable devices: smart watches.

[Figure 1](#XREF_54648__Figure_1__STM32H7R7_block_diagram2) shows the device block diagram.

<a id="XREF_54648__Figure_1__STM32H7R7_block_diagram2"></a>

#### Figure 1. STM32H7Sxx8 block diagram ![](DS14359_69.svg)

[^a]: Under characterization
