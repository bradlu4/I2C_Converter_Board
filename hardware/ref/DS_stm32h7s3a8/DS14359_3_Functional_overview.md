# 3 Functional overview

## 3.1 Arm Cortex-M7 with FPU

The Arm Cortex-M7 with double-precision FPU processor is the latest generation of Arm processors for embedded systems. It was developed to provide a low-cost platform that meets the needs of MCU implementation, with a reduced pin count and optimized power consumption, while delivering outstanding computational performance and low interrupt latency.

The Cortex-M7 processor is a highly efficient high-performance featuring:

- Six-stage dual-issue pipeline
- Dynamic branch prediction
- Harvard architecture with L1 caches (32 Kbytes of instruction cache, and 32 Kbytes of data cache)
- 64-bit AXI4 interface
- 64-bit ITCM interface
- 2x32-bit DTCM interfaces

The following memory interfaces are supported:

- Separate Instruction and Data buses (Harvard Architecture) to optimize CPU latency
- Tightly Coupled Memory (TCM) interface designed for fast and deterministic SRAM accesses
- AXI Bus interface to optimize Burst transfers
- Dedicated low-latency AHB-Lite peripheral bus (AHBP) to connect to peripherals.

The processor supports a set of DSP instructions which allow efficient signal processing and complex algorithm execution.

It also supports single and double precision FPU (floating point unit) speeds up software development by using metalanguage development tools, while avoiding saturation.

[Figure 1](DS14359_2_Description.md#XREF_54648__Figure_1__STM32H7R7_block_diagram2) shows the general block diagram of the STM32H7Sxx8 family.

**Note:**

Cortex-M7 with FPU core is binary compatible with the Cortex-M4 core.

## 3.2 Memory protection unit (MPU)

The memory protection unit (MPU) manages the CPU access rights and the attributes of the system resources. It has to be programmed and enabled before use. Its main purposes are to prevent an untrusted user program to accidentally corrupt data used by the OS and/or by a privileged task, but also to protect data processes or read-protect memory regions.

The MPU defines access rules for privileged accesses and user program accesses. It allows defining up to 16 protected regions that can in turn be divided into up to 8 independent subregions, where region address, size, and attributes can be configured. The protection area ranges from 32 bytes to 4 Gbytes of addressable memory.

When an unauthorized access is performed, a memory management exception is generated.

## 3.3 Memories

### 3.3.1 Embedded flash memory

STM32H7Sxx8 devices embed a flash memory, organized as follows:

- 64 Kbytes of user flash memory that can be used for storing programs and data.
<br>- The user flash contains 8 user sectors of 8 Kbytes each
- 1 Kbyte of OTP (one-time programmable) memory containing option bytes for user configuration.
- 128 Kbytes of system flash memory from which the device can boot securely (but not available for user code).

The flash memory is organized as 137-bit flash words memory. Each word consists of:

- One flash word (4 words, 16 bytes or 128 bits)
- 9 ECC bits.

### 3.3.2 Secure access mode

In addition to other typical memory protection mechanism, STM32H7Sxx8 devices embed the Secure access mode, an enhanced security feature. This mode allows developing user-defined secure services by ensuring, on the one hand code and data protection and on the other hand code safe execution.

Two types of secure services are available:

- STMicroelectronics Root Secure Services:

These services are embedded in System memory. They provide a secure solution for firmware and third-party modules installation. These services rely on cryptographic algorithms based on a device unique private key.

- User-defined secure services:

These services are embedded in user flash memory. Examples of user secure services are proprietary user firmware update solution, secure flash integrity check or any other sensitive applications that require a high level of protection.

The secure firmware is embedded in specific user flash memory areas configured through option bytes.

Secure services are executed just after a reset and preempt all other applications to guarantee protected and safe execution. Once executed, the corresponding code and data are no more accessible.

The above secure services are available only for Cortex-M7 core operating in Secure access mode. The other masters cannot access the option bytes involved in Secure access mode settings or the flash secured areas.

### 3.3.3 Embedded SRAM

All devices feature:

- 456 Kbytes of AXI-SRAM mapped onto AXI bus matrix split into:
<br>- AXI-SRAM1: 128 Kbytes shared with ITCM
<br>- AXI-SRAM2: 128 Kbytes
<br>- AXI-SRAM3: 128 Kbytes shared with DTCM
<br>- AXI-SRAM4: 72 Kbytes shared with ECC
- 32 Kbytes of AHB-RAM mapped onto AHB bus matrix split into:
<br>- AHB-SRAM1: 16 Kbytes
<br>- AHB-SRAM2: 16 Kbytes
- 4 Kbytes of backup SRAM

The content of this area is protected against possible unwanted write accesses, and is retained in Standby or VBAT mode.

- RAM mapped to TCM interface (ITCM and DTCM):

Both ITCM and DTCM RAMs are 0 wait state memories that are accessible from the CPU or the HPDMA (even in Sleep mode) through a specific AHB slave of the CPU(AHBS).

<br>- 64 Kbytes of ITCM-RAM (instruction RAM) which could be increased up to 192 Kbytes using the AXI-SRAM1 with a 32 Kbytes granularity.

This RAM is connected to ITCM 64-bit interface designed for execution of critical real-times routines by the CPU.

<br>- 64 Kbytes of DTCM-RAM (2x 32 Kbyte DTCM-RAMs on 2x32-bit DTCM ports) which could be increased up to 192 Kbytes (2x96 Kbytes) using the AXI-SRAM3 with a 2x32 Kbytes granularity.

The DTCM-RAM could be used for critical real-time data, such as interrupt service routines or stack/heap memory. Both DTCM-RAMs can be used in parallel (for load/store operations) thanks to the Cortex-M7 dual issue capability.

## 3.4 Boot modes

At startup, the boot memory space is selected by the BOOT0 pin and and the NVSTATE. For NVSTATE=OPEN the choice is made by the BOOT0 pin. For the NVSTATE=CLOSED the boot, from the RSS is the in the system flash:

- NVSTATE=OPEN and BOOT0 pin=0, boot from user flash at address 0x8000 0000
- NVSTATE=OPEN and BOOT0 pin=1, boot from bootloader.
- NVSTATE=CLOSED, boot from RSS in system flash memory at address 0x1FF0 0080

The boot loader is located in non-user System flash memory. It is used to reprogram the flash memory through a serial interface (USART, I2C, SPI, USB-DFU). Refer to STM32 microcontroller system memory boot mode application note (AN2606) for details.

## 3.5 Power supply management

### 3.5.1 Power supply scheme

- VDD = 1.71 to 3.6 V: external power supply for I/Os, provided externally through VDD pins.
- VDDLDO = 1.71 to 3.6 V: supply voltage for the internal regulator supplying VCORE
- VDDA = 1.62 to 3.6 V: external analog power supplies for ADC, Reset blocks, and VREFBUF.
- VDD33USB andVDD50USB: VDD50USB can be supplied through the USB cable to generate the VDD33USB via the USB internal regulator. This allows supporting a VDD supply different from 3.3 V.

The USB regulator can be bypassed to supply directly VDD33USB if VDD = 3.3 V.

- VBAT = 1.2 to 3.6 V: power supply for the VSW domain when VDD is not present.
- VCAP: VCORE supply, which value depends on voltage scaling (SVOS low, SVOS high, VOS low, VOS high). It is configured through the VOS bits in the PWR\_CSR4 and PWR\_CR1 registers.
- VDDSMPS = 1.71 to 3.6 V: step-down converter power supply
- VLXSMPS = VCORE or 1.8 V: external regulated step-down converter output
- VFBSMPS = VCORE or 1.8 V: external step-down converter feedback voltage sense input

[Figure 2](#XREF_59004__Figure_2__System_supply_configurations3) gives the different power supply configurations.

<a id="XREF_59004__Figure_2__System_supply_configurations3"></a>

#### Figure 2. System supply configurations![](DS14359_85.svg)

**Note:**

The features available on the device depend on the package refer to [Table 3: STM32H7Sxx8 features and peripheral counts](DS14359_Part_1.md#XREF_76210__Table_3__STM32H7S3_features_and_peripheral_counts_(Secure_G1).

### 3.5.2 Power supply supervisor

The devices have an integrated power-on reset (POR)/ power-down reset (PDR) circuitry coupled with a Brownout reset (BOR) circuitry:

- Power-on reset (POR)

The POR supervisor monitors VDD power supply and compares it to a fixed threshold. The devices remain in reset mode when VDD is below this threshold,

- Power-down reset (PDR)

The PDR supervisor monitors VDD power supply. A reset is generated when VDD drops below a fixed threshold.

- Brownout reset (BOR)

The BOR supervisor monitors VDD power supply. Three BOR thresholds (from 2.1 to 2.7 V) can be configured through option bytes. A reset is generated when VDD drops below this threshold.

- Programmable voltage detector (PVD)

The PVD monitors the VDD power supply by comparing it with a threshold selected from a set of predefined values.

It can also monitor the voltage level of the PVD\_IN pin by comparing it with an internal VREFINT voltage reference level.

- Analog voltage detector (AVD)

The AVD monitors the VDDA power supply by comparing it with a threshold selected from a set of predefined values.

- VBAT threshold

The VBAT battery voltage level can be monitored by comparing it with two thresholds levels.

- Temperature threshold

A dedicated temperature sensor monitors the junction temperature and compare it with two threshold levels.

### 3.5.3 Voltage regulator

Voltage regulator output can be adjusted according to application needs through four power supply levels:

- Run mode (VOS high and VOS low)
<br>- Scale HIGH : high performance
<br>- Scale LOW: optimized performance and low-power consumption
- Stop mode (SVOS high and SVOS low)
<br>- Scale HIGH: peripheral with wakeup from stop mode capabilities (UART, SPI, I2C, LPTIM) are operational
<br>- Scale LOW where the peripheral with wakeup from Stop mode is disabled

The peripheral functionality is disabled but wakeup from Stop mode is possible through GPIO or asynchronous interrupt.

### 3.5.4 SMPS step-down converter

The built-in SMPS step-down converter is a highly power-efficient DC/DC non-linear switching regulator that provides lower power consumption than a conventional voltage regulator (LDO).

The step-down converter can be used to:

- Directly supply the VCORE domain
<br>- the SMPS step-down converter operating modes follow the device system operating modes (Run, Stop, Standby).
<br>- the SMPS step-down converter output voltage are set according to the selected VOS and SVOS bits (voltage scaling)
- Provide an external supply
<br>- The SMPS step-down converter is forced to High-performance mode
<br>- The SMPS step-down converter output equals 1.8 V according to the selected step-down level

The 1.8 V SMPS step-down converter output voltage imposes a minimum VDDSMPS supply of 2.3 V to 3.6 V. It defines indirectly the minimum VDD supply and I/O level.

## 3.6 Low-power modes

There are several ways to reduce power consumption on STM32H7Sxx8:

- Decrease dynamic power consumption by slowing down the system clocks even in Run mode and individually clock gating the peripherals that are not used.
- Save power consumption when the CPU is idle, by selecting among the available low-power mode according to the user application needs. This allows achieving the best compromise between short startup time, low-power consumption, as well as available wakeup sources. The low-power modes are:
<br>- Sleep (CPU clock stopped and still in RUN mode)
<br>- Stop (System clock stopped)
<br>- Standby (System powered down)

Sleep and Stop low-power modes are entered by the MCU when executing the WFI (Wait for Interrupt) or WFE (Wait for Event) instructions, or when the SLEEPONEXIT bit of the Cortex-M7 core is set after returning from an interrupt service routine.

The CPU domain can enter low-power mode (Stop) when the processor, its subsystem and the peripherals allocated in the domain enter low-power mode.

If part of the domain is not in low-power mode, the domain remains in the current mode.

Finally the system can enter Stop or Standby when all EXTI wakeup sources are cleared.

 


<div align="center"><table class="TableTitle"><caption class="~Table Title"><h4 class="TableCap" id="1062133">Table 4. <a id="summary3" name="XREF_80362__Table_8__Low-power_mode_summary3">Operating mode summary</a></h4></caption><col width="97.54px"/><col width="88.21px"/><col width="88.21px"/><col width="88.21px"/><col width="88.21px"/><col width="88.21px"/><thead><tr height="42.67px"><th><p class="TableHeadC"><a id="1062145" name="38_TableHeadC_1062145"></a>System</p></th><th><p class="TableHeadC">System oscillator</p></th><th><p class="TableHeadC">System clock</p></th><th><p class="TableHeadC">Peripheral clock</p></th><th><p class="TableHeadC">CPU clock</p></th><th><p class="TableHeadC">Voltage regulator</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">Run</p></td><td rowspan="2"><p class="TableBodyC">ON</p></td><td rowspan="2"><p class="TableBodyC">ON</p></td><td><p class="TableBodyC">ON</p></td><td><p class="TableBodyC">ON</p></td><td rowspan="2"><p class="TableBodyC">ON (VOS)</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Sleep</p></td><td rowspan="2"><p class="TableBodyC">ON/OFF</p></td><td rowspan="3"><p class="TableBodyC">OFF</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Stop</p></td><td><p class="TableBodyC">ON/OFF</p></td><td rowspan="2"><p class="TableBodyC">OFF</p></td><td><p class="TableBodyC">ON (SVOS)</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Standby</p></td><td><p class="TableBodyC">OFF</p></td><td><p class="TableBodyC">OFF</p></td><td><p class="TableBodyC">OFF</p></td></tr></table></div>


Some GPIO pins can be used to monitor CPU and domain power states:

 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1062210">Table 5. <a id="pins3" name="XREF_97405__Table_4__Overview_of_low-power_mode_monitoring_pins3">Overview of low-power mode monitoring pins</a></h4></caption><col width="269.29px"/><col width="269.29px"/><thead><tr height="28.00px"><th><p class="TableHeadC"><a id="1062214" name="38_TableHeadC_1062214"></a>Power state monitoring pins</p></th><th><p class="TableHeadC">Description</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyC">PWR_CSLEEP (CSLEEP)</p></td><td><p class="TableBodyC">CPU clock OFF</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">PWR_CSTOP (CDSLEEP)</p></td><td><p class="TableBodyC">CPU domain in low-power mode </p></td></tr></table></div>


## 3.7 Reset and clock controller (RCC)

The RCC manages the generation of all the clocks, as well as the clock gating and the control of the system and peripheral resets. It provides a high flexibility in the choice of clock sources and allows to apply clock ratios to improve the power consumption. In addition, on some communication peripherals that are capable to work with two different clock domains (either a bus interface clock or a kernel peripheral clock), the system frequency can be changed without modifying the baud rate.

#### Figure 3. Top-level clock tree![](DS14359_61.svg)

#### Figure 4. Core and bus clock generation![](DS14359_62.svg)

 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1927703">Table 6. <a id="summary3" name="XREF_78471__Table_82__Peripheral_clock_distribution_summary3">Peripheral clock distribution summary</a></h4></caption><col width="121.27px"/><col width="83.16px"/><col width="123.01px"/><col width="38.98px"/><col width="114.35px"/><col width="77.96px"/><col width="55.44px"/><thead><tr height="28.00px"><th rowspan="2"><p class="TableHeadC"><a id="1927717" name="38_TableHeadC_1927717"></a>Peripherals</p></th><th rowspan="2"><p class="TableHeadC">Clock types</p></th><th rowspan="2"><p class="TableHeadC">Clock sources</p></th><th colspan="2"><p class="TableHeadC">Kernel clock MUX</p></th><th rowspan="2"><p class="TableHeadC">Max Kernel clock freq. [MHz] <a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"><sup>1</sup></a></p></th><th rowspan="2"><p class="TableHeadC">Type <a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"><sup>2</sup></a><a id="3" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_3"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_3"><sup>3</sup></a></p></th></tr><tr height="29.33px"><th><p class="TableHeadC"> Pos.</p></th><th><p class="TableHeadC"> Control field</p></th></tr></thead><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">ADF</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hclk1</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><a id="4" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_4"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_4"><sup>4</sup></a></p></td><td rowspan="6"><p class="TableBodyC">ADF1SEL</p></td><td rowspan="6"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_p_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL"> I2S_CKIN</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="4"><p class="TableBodyL">ADC12</p></td><td rowspan="3"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="3"><p class="TableBodyC">ADCSEL</p></td><td rowspan="3"><p class="TableBodyC">125</p></td><td rowspan="3"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck </p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">CORDIC</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">CRC</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">CRS</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr data-conditional="crypto_sx" height="22.67px"><td data-conditional="crypto_sx"><p class="TableBodyL">CRYP</p></td><td data-conditional="crypto_sx"><p class="TableBodyL">Bus</p></td><td data-conditional="crypto_sx"><p class="TableBodyL">hclk3</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">-</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">-</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">DBG</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">sys_bus_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">kernel</p></td><td><p class="TableBodyL">sys_cpu_ck/3</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 3</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="37.33px"><td><p class="TableBodyL">DB_OCSPI1. DB_OCSPI2</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">DB_SDMMC1</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">DB_SDMMC2</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">DCMIPP</p></td><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">aclk</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pclk5</p></td><td></td><td></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td></td></tr><tr height="22.67px"><td><p class="TableBodyL">GPDMA1</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">HPDMA1</p></td><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">DMA2D</p></td><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td></tr><tr height="22.67px"><td rowspan="8"><p class="TableBodyL">ETH1</p></td><td rowspan="7"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">ETH_MII_TX_CLK</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">25</p></td><td><p class="TableBodyC">A</p></td></tr><tr height="52.00px"><td><p class="TableBodyL">ETH_MII_TX_CLK/. ETH_RMII_REF_CLK</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="3"><p class="TableBodyC">ETH1REFCKSEL</p></td><td rowspan="3"><p class="TableBodyC">25</p></td><td rowspan="3"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hse_ker_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">eth_clk_fb</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hse_ker_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="2"><p class="TableBodyC">ETH1PHYCKSEL</p></td><td rowspan="2"><p class="TableBodyC">50</p></td><td rowspan="2"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_s_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">clk_ptp_ref_i</p></td><td></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">EXTI</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">FLASH</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="4"><p class="TableBodyL">FDCAN</p></td><td rowspan="3"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hse_ker_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="3"><p class="TableBodyC">FDCANSEL</p></td><td rowspan="3"><p class="TableBodyC">125</p></td><td rowspan="3"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll1_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="6"><p class="TableBodyL">FMC</p></td><td rowspan="4"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="4"><p class="TableBodyC">FMCSEL</p></td><td rowspan="4"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="4"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll1_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_r_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td><td></td></tr><tr height="22.67px"><td><p class="TableBodyL">GPIOA-H. GPIOM-P</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">GPU2D</p></td><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">GFXMMU</p></td><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">GFXTIM</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">HASH</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk3</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="4"><p class="TableBodyL">HDMI-CEC</p></td><td rowspan="3"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="3"><p class="TableBodyC">CECSEL</p></td><td rowspan="3"><p class="TableBodyC">1</p></td><td rowspan="4"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lsi_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck/122</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">I2C2, I2C3</p></td><td rowspan="4"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="4"><p class="TableBodyC">I2C23SEL</p></td><td rowspan="4"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="4"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">I2C1/I3C1</p></td><td rowspan="4"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="4"><p class="TableBodyC">I2C1_I3C1SEL</p></td><td rowspan="4"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="4"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">XSPIM</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">IWDG</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">lsi_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">1</p></td><td><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">JPEG </p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">LPTIM1</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">LPTIM1SEL</p></td><td rowspan="6"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lsi_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">LPTIM2, LPTIM3</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">LPTIM23SEL</p></td><td rowspan="6"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lsi_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">LPTIM4, LPTIM5 </p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">LPTIM45SEL</p></td><td rowspan="6"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lsi_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">LPUART1</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">LPUART1SEL</p></td><td rowspan="6"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_q_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="3"><p class="TableBodyL">LTDC</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">-</p></td><td rowspan="3"><p class="TableBodyC">-</p></td><td><p class="TableBodyC">90</p></td><td><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td></tr><tr data-conditional="stm32h7sx" height="22.67px"><td data-conditional="stm32h7sx" rowspan="2"><p class="TableBodyL">MCE1, MCE2, MCE3</p></td><td data-conditional="stm32h7sx" rowspan="2"><p class="TableBodyL">Bus</p></td><td data-conditional="stm32h7sx"><p class="TableBodyL">aclk</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">-</p></td><td data-conditional="stm32h7sx" rowspan="2"><p class="TableBodyC">-</p></td><td data-conditional="stm32h7sx" rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td data-conditional="stm32h7sx" rowspan="2"><p class="TableBodyC">-</p></td></tr><tr data-conditional="stm32h7sx" height="22.67px"><td data-conditional="stm32h7sx"><p class="TableBodyL">hclk5</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">MDIO</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">PKA</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk3</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">PWR</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="3"><p class="TableBodyL">PSSI</p></td><td rowspan="2"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="2"><p class="TableBodyC">PSSISEL</p></td><td rowspan="2"><p class="TableBodyC">100</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">1</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">XSPI1</p></td><td rowspan="3"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="3"><p class="TableBodyC">XSPI1SEL</p></td><td rowspan="3"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="3"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_s_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_t_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">XSPI2</p></td><td rowspan="3"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="3"><p class="TableBodyC">XSPI2SEL</p></td><td rowspan="3"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="3"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_s_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_t_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">-</p></td><td rowspan="2"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td rowspan="2"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">aclk</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">OTGFS</p></td><td rowspan="4"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hsi48_ker_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="4"><p class="TableBodyC">OTGFSSEL</p></td><td rowspan="4"><p class="TableBodyC">50</p></td><td rowspan="4"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hse_ker_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">clk48mohci</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">OTGHS</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">phy60m_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">60</p></td><td><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">RCC</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">RNG</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hsi48_ker_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">48</p></td><td><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk3</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">RTC/AWU<a id="5" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_5"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_5"><sup>5</sup></a></p></td><td rowspan="4"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">no clock</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="4"><p class="TableBodyC">RTCSEL</p></td><td rowspan="4"><p class="TableBodyC">4</p></td><td rowspan="4"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lsi_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="37.33px"><td><p class="TableBodyL">hse_ker_ck / (RTCDIV+1)</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr data-conditional="stm32h7sx" height="22.67px"><td data-conditional="stm32h7sx" rowspan="2"><p class="TableBodyL">SAES</p></td><td data-conditional="stm32h7sx"><p class="TableBodyL">Kernel</p></td><td data-conditional="stm32h7sx"><p class="TableBodyL">hclk3</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">-</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">-</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">A</p></td></tr><tr data-conditional="stm32h7sx" height="22.67px"><td data-conditional="stm32h7sx"><p class="TableBodyL">Bus</p></td><td data-conditional="stm32h7sx"><p class="TableBodyL">hclk3</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">-</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">-</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td data-conditional="stm32h7sx"><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="6"><p class="TableBodyL">SAI1</p></td><td rowspan="5"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll1_q_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="5"><p class="TableBodyC">SAI1SEL</p></td><td rowspan="5"><p class="TableBodyC">133</p></td><td rowspan="5"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL"> pll3_p_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">I2S_CKIN</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">SAI2</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll1_q_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">SAI2SEL</p></td><td rowspan="6"><p class="TableBodyC">133</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL"> pll3_p_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">I2S_CKIN</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">spdif_symb_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">SBS</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="3"><p class="TableBodyL">SDMMC1</p></td><td rowspan="2"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll2_s_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="2"><p class="TableBodyC">SDMMC12SEL</p></td><td rowspan="2"><p class="TableBodyC">200</p></td><td rowspan="2"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_t_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk5</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="3"><p class="TableBodyL">SDMMC2</p></td><td rowspan="2"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll2_s_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="2"><p class="TableBodyC">SDMMC12SEL</p></td><td rowspan="2"><p class="TableBodyC">200</p></td><td rowspan="2"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_t_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">hclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">SPDIFRX</p></td><td rowspan="4"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll1_q_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="4"><p class="TableBodyC">SPDIFRXSEL</p></td><td rowspan="4"><p class="TableBodyC">200</p></td><td rowspan="4"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_r_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_r_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">SPI/I2S6</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">SPI6SEL</p></td><td rowspan="6"><p class="TableBodyC">200</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_q_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hse_ker_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="6"><p class="TableBodyL">SPI/I2S1</p></td><td rowspan="5"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll1_q_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="5"><p class="TableBodyC">SPI1SEL</p></td><td rowspan="5"><p class="TableBodyC">130</p></td><td rowspan="5"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_p_ck </p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">I2S_CKIN</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">SPI4, SPI5</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">SPI45SEL</p></td><td rowspan="6"><p class="TableBodyC">200</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_q_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hse_ker_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="6"><p class="TableBodyL">SPI/I2S3, SPI/I2S2</p></td><td rowspan="5"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pll1_q_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="5"><p class="TableBodyC">SPI23SEL</p></td><td rowspan="5"><p class="TableBodyC">200</p></td><td rowspan="5"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_p_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_p_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">I2S_CKIN</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">per_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="5"><p class="TableBodyL">TAMPER</p></td><td rowspan="4"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">no clock</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="4"><p class="TableBodyC">RTCSEL</p></td><td rowspan="4"><p class="TableBodyC">4</p></td><td rowspan="4"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lsi_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="37.33px"><td><p class="TableBodyL">hse_ker_ck/<br/>(RTCDIV+1)</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">DTS</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">10</p></td><td><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">TIM2, TIM3, TIM4, TIM5, TIM6, TIM7, TIM12, TIM13, TIM14</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">timg1_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">S</p></td></tr><tr height="44.00px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">TIM1, TIM9, TIM15, TIM16, TIM17</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">timg2_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 2</p></td><td><p class="TableBodyC">S</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">USART1</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">USART1SEL</p></td><td rowspan="6"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_q_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="7"><p class="TableBodyL">USART2, USART3, UART4, UART5, UART7, UART8</p></td><td rowspan="6"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="6"><p class="TableBodyC">UART234578SEL</p></td><td rowspan="6"><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td rowspan="6"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll2_q_ck</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_q_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hsi_ker_ck</p></td><td><p class="TableBodyC">3</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">csi_ker_ck</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">lse_ck</p></td><td><p class="TableBodyC">5</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="2"><p class="TableBodyL">UCPD</p></td><td><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">ucpd_ker_ck</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">25</p></td><td><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td rowspan="3"><p class="TableBodyL">USBPHYC</p></td><td rowspan="3"><p class="TableBodyL">Kernel</p></td><td><p class="TableBodyL">hse_ker_ck</p></td><td><p class="TableBodyC"><span style="font-weight:Bold;">0</span><sup><a href="#XREF_TNXREF3__%5B3%5D_Reset_value3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a></sup></p></td><td rowspan="3"><p class="TableBodyC">USBPHYCSEL</p></td><td rowspan="3"><p class="TableBodyC">32</p></td><td rowspan="3"><p class="TableBodyC">A</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">hse_ker_ck / 2</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">pll3_q_ck</p></td><td><p class="TableBodyC">2</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">VREFBUF</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk4</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">WWDG1</p></td><td><p class="TableBodyL">Bus</p></td><td><p class="TableBodyL">pclk1</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">F<sub>MAX</sub> / 4</p></td><td><p class="TableBodyC">-</p></td></tr></table><div class="Table_FootNotes"><p class="TableFootnote"><a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1">1.</a>F<sub>MAX</sub> value depends on the device reference and can be found on the datasheet of the product.</p><p class="TableFootnote"><a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2">2.</a><a id="3" name="XREF_TNXREF1__%5B1%5D_'A'_Means_that_the_kernel_clock_is_asynchronous_with_respect_to_bus_interface_clock_3">'A' Means that the kernel clock is asynchronous with respect to bus interface clock.</a></p><p class="TableFootnote"><a id="3" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_3"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_3">3.</a><a id="3" name="XREF_TNXREF2__%5B2%5D_S_Means_that_the_kernel_clock_is_synchronous_with_respect_to_bus_interface_clock_3">‘S’ Means that the kernel clock is synchronous with respect to bus interface clock.</a></p><p class="TableFootnote"><a id="4" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_4"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_4">4.</a><a id="value3" name="XREF_TNXREF3__%5B3%5D_Reset_value3">Reset value</a></p><p class="TableFootnote"><a id="5" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_5"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_5">5.</a><a id="domain3" name="XREF_TNXREF4__%5B4%5D_The_RTC_switch_is_in_the_VSW_voltage_domain3">The RTC switch is in the VSW voltage domain</a></p></div></div>


### 3.7.1 Clock management

The devices embed four internal oscillators, two oscillators with external crystal or resonator, two internal oscillators with fast startup time and three PLLs.

The RCC receives the following clock source inputs:

- Internal oscillators:
<br>- 64 MHz HSI clock (1% accuracy)
<br>- 48 MHz RC oscillator
<br>- 4 MHz CSI clock
<br>- 32 kHz LSI clock
- External oscillators:
<br>- 4-50 MHz HSE clock
<br>- 32.768 kHz LSE clock

The RCC provides three PLLs: one for system clock, two for kernel clocks.

The system starts on the HSI clock. The user application can then select the clock configuration.

A high precision can be achieved for the 48 MHz clock by using the embedded clock recovery system (CRS). It uses the USB SOF signal, the LSE or an external signal (SYNC) to fine tune the oscillator frequency on-the- fly.

### 3.7.2 System reset sources

Power-on reset initializes all registers while system reset reinitializes the system except for the debug, part of the RCC, the power controller status registers and part of the SBS, as well as the backup power domain.

A system reset is generated in the following cases:

- Power-on reset (pwr\_por\_rst)
- Brownout reset
- Low level on NRST pin (external reset)
- Window watchdog
- Independent watchdog
- Software reset
- Low-power mode security reset
- Exit from Standby
- An option byte reload request from the flash interface (obl\_rst)

## 3.8 General-purpose input/outputs (GPIOs)

Each of the GPIO pins can be configured by software as output (push-pull or open-drain, with or without pull-up or pull-down), as input (floating, with or without pull-up or pull-down) as analog, or as peripheral alternate functions. Most of the GPIO pins are shared with digital or analog alternate functions. All GPIOs are high-current-capable and have speed selection to better manage internal noise, power consumption and electromagnetic emission.

After reset, all GPIOs are in Analog mode to reduce power consumption (refer to GPIOs register reset values in the device reference manual).

The I/O configuration can be locked if needed by following a specific sequence in order to avoid spurious writing to the I/Os registers.

## 3.9 Bus-interconnect matrix

The devices feature an AXI bus matrix, an AHB bus matrices and bus bridges that allow interconnecting bus masters with bus slaves (see [Figure 5](#XREF_57985__Figure_5__System_architecture3)).

<a id="XREF_57985__Figure_5__System_architecture3"></a>

#### Figure 5. ![](DS14359_63.svg)System architecture[^a]

## 3.10 General purpose / high-performance direct memory access controller (GPDMA/HPDMA)

The general purpose direct memory access (GPDMA) controller and the high-performance direct memory access (HPDMA) controller are both bus master and system peripherals.

The GPDMA and HPDMA are used to perform programmable data transfers between memory-mapped peripherals and/or memories via linked-lists, upon the control of an off-loaded CPU.

Their main features are:

- Dual bidirectional AXI master for HPDMA and AHB master for GPDMA
- Memory-mapped data transfers from a source to a destination:
<br>- peripheral-to-memory
<br>- memory-to-peripheral
<br>- memory-to-memory
<br>- peripheral-to-peripheral
- Transfers arbitration based on a four-grade programmed priority at a channel level:
<br>- One high-priority traffic class, for time-sensitive channels (queue 3)
<br>- Three low-priority traffic classes, with a weighted round-robin allocation for non time-sensitive channels (queues 0, 1, 2)
- Per channel event generation, on any of the following events: transfer complete, half transfer complete, data transfer error, user setting error, link transfer error, completed suspension, or trigger overrun
- Per channel interrupt generation, with separately programmed interrupt enable per event
- 16 concurrent DMA channels:
<br>- Per channel FIFO for queuing source and destination transfers
<br>- Intra-channel DMA transfers chaining via programmable linked-list into memory, supporting two execution modes: run-to-completion and link step mode
<br>- Intra-channel and inter-channel DMA transfers chaining via programmable DMA input triggers connection to DMA task completion events
- Per linked-list item within a channel:
<br>- Separately programmed source and destination transfers
<br>- Programmable data handling between source and destination: byte-based reordering, packing or unpacking, padding or truncation, sign extension and left/right realignment
<br>- Programmable number of data bytes to be transferred from the source, defining the block level
<br>- linear source and destination addressing: either fixed or contiguously incremented addressing, programmed at a block level, between successive single transfers
<br>- 2D source and destination addressing: programmable signed address offsets between successive burst transfers (non-contiguous addressing within a block, combined with programmable signed address offsets between successive blocks, at a second 2D/repeated block level)
<br>- Support for scatter-gather (multi-buffer transfers), data interleaving and deinterleaving via 2D addressing
<br>- Programmable DMA request and trigger selection
<br>- Programmable DMA half-transfer and transfer complete events generation
<br>- Pointer to the next linked-list item and its data structure in memory, with automatic update of the DMA linked-list control registers
- Debug:
<br>- Channel suspend and resume support
<br>- Channel status reporting including FIFO level and event flags
- Privileged/unprivileged support:
<br>- Support for privileged and unprivileged GPDMA transfers, independently at a channel level
<br>- Privileged-aware AHB slave port.

## 3.11 Chrom-ART Accelerator (DMA2D)

The Chrom-Art Accelerator (DMA2D) is a graphical accelerator which offers advanced bit blitting, row data copy and pixel format conversion. It supports the following functions:

- Rectangle filling with a fixed color
- Rectangle copy
- Rectangle copy with pixel format conversion
- Rectangle composition with blending and pixel format conversion

Various image format coding are supported, from indirect 4bpp color mode up to 32bpp direct color. It embeds dedicated memory to store color lookup tables. The DMA2D also supports block based YCbCr to handle JPEG decoder output.

An interrupt can be generated when an operation is complete or at a programmed watermark.

All the operations are fully automatized and are running independently from the CPU or the DMAs.

## 3.12 NeoChrom graphic processor (GPU2D)

The GPU2D is a dedicated graphics processing unit accelerating numerous 2.5D graphics applications such as graphical user interface (GUI), menu display or animations.

It works together with an optimized software stack designed for state of the art graphic rendering.

#### Main features

- Multi-threaded fragment (pixel) processing core with a VLIW (very-long instruction word) instruction set
- Fixed point functional units
- Command list based DMAs to minimize CPU overhead
- Two 64-bit AXI master interfaces for texture, command list and framebuffer access
- Dedicated 64-bit AXI master interface for command list
- 32-bit AHB slave interface for register bank access
- Up to 4 general-purpose flags for system-level synchronization
- Texture decompression unit with TSC™4 and TSC™6/TSC™6a support
- 16 Kbyte texture cache (ICACHE)

#### 2D drawing features

- Pixel/line drawing
- Filled rectangles
- Triangles, quadrilateral drawing
- Anti-aliasing 8xMSAA (multi-sample anti-aliasing)

#### Image transformations

- 3D perspective correct projections
- Texture mapping with bilinear filtering or point sampling

#### Blit support

- Rotation, mirroring, stretching (independently on x and y axis)
- Source and/or destination color keying
- Pixel format conversions

#### Text rendering support

- A1, A2, A4, and A8 bitmap anti-aliased
- Subsampled anti-aliased

#### Main color format

- RGB, grayscale
- 32, 24, 16 and 8 bits with/without alpha

#### Full alpha blending with hardware blender

- Programmable blending modes
- Source/destination color keying

## 3.13 Chrom-GRC (GFXMMU)

The Chrom-GRC is a graphical oriented memory management unit aimed at optimizing memory usage according to the display shape.

GFXMMU main features:

- Fully programmable display shape to physically store only the visible pixel
- Up to 4 virtual buffers
- Each virtual buffer have 3072 or 4096 bytes per line and 1024 lines
- Each virtual buffer can be physically mapped to any system memory
- Packing and unpacking operation to store 32-bit pixel data into 24-bit packed
- Interrupt in case of buffer overflow (1 per buffer)
- Interrupt in case of memory transfer error

## 3.14 Nested vectored interrupt controller (NVIC)

The devices embed a nested vectored interrupt controller which is able to manage 16 priority levels, and handle up to 140 maskable interrupt channels plus the 16 interrupt lines of the Cortex-M7 with FPU core.

- Closely coupled NVIC gives low-latency interrupt processing
- Interrupt entry vector table address passed directly to the core
- Allows early processing of interrupts
- Processing of late arriving, higher-priority interrupts
- Support tail chaining
- Processor context automatically saved
- Interrupt entry restored on interrupt exit with no instruction overhead

This hardware block provides flexible interrupt management features with minimum interrupt latency.

## 3.15 Extended interrupt and event controller (EXTI)

The EXTI controller performs interrupt and event management. In addition, it can wake up the processor from Stop mode.

The EXTI handles up to 61 independent event/interrupt lines split as 27 configurable events and 34 direct events.

Configurable events have dedicated pending flags, active edge selection, and software trigger capable.

Direct events provide interrupts or events from peripherals having a status flag.

## 3.16 Cyclic redundancy check calculation unit (CRC)

The CRC (cyclic redundancy check) calculation unit is used to get a CRC code using a programmable polynomial.

Among other applications, CRC-based techniques are used to verify data transmission or storage integrity. In the scope of the EN/IEC 60335-1 standard, they offer a means of verifying the flash memory integrity. The CRC calculation unit helps compute a signature of the software during runtime, to be compared with a reference signature generated at link-time and stored at a given memory location.

## 3.17 CORDIC co-processor (CORDIC)

The CORDIC co-processor provides hardware acceleration of certain mathematical functions, notably trigonometric, commonly used in motor control, metering, signal processing and many other applications. It speeds up the calculation of these functions compared to a software implementation, allowing a lower operating frequency, or freeing up processor cycles in order to perform other tasks.

The CORDIC main features are:

- 24-bit CORDIC rotation engine
- Circular and hyperbolic modes
- Rotation and vectoring modes
- Functions: sine, cosine, sinh, cosh, atan, atan2, atanh, modulus, square root, natural logarithm
- Programmable precision
- Low-latency AHB slave interface
- Results can be read as soon as ready without polling or interrupt
- DMA read and write channels
- Multiple register read/write by DMA

## 3.18 Flexible memory controller (FMC)

The FMC controller main features are the following:

- Interface with static-memory mapped devices including:
<br>- Static random access memory (SRAM)
<br>-    NOR flash memory/OneNAND flash memory
<br>- PSRAM (4 memory banks)
<br>- NAND flash memory with ECC hardware to check up to 8 Kbytes of data
- Interface with synchronous DRAM (SDRAM/Mobile LPSDR SDRAM) memories
- 8-,16-,32-bit data bus width
- Independent Chip Select control for each memory bank
- Independent configuration for each memory bank
- Write FIFO
- Read FIFO for SDRAM controller
- The maximum FMC\_CLK/FMC\_SDCLK frequency for synchronous accesses is the FMC kernel clock divided by 2.

## 3.19 Quad/Octo/Hexa-SPI memory interface

### 3.19.1 XSPI I/O manager (XSPIM)

The XSPI I/O manager is a low-level interface that enables an efficient XSPI pin assignment with a full I/O matrix (before alternate function map) and multiplex of single/dual/quad/octal/16-bit SPI interfaces over the same bus. up to 2 interfaces are available where one could be up to 16bits depending on the package.

it can support up to two single/dual/quad/octal/16-bit SPI interfaces (depending on the package option). 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1065647">Table 7. <span style="font-kerning:none;">XSPIM implementation</span></h4></caption><col width="324.66px"/><col width="285.55px"/><thead><tr height="28.00px"><th><p class="TableHeadC">XSPIM features</p></th><th><p class="TableHeadC">i/f avaibility</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">Supports up to two single/dual/quad interfaces</p></td><td><p class="TableBodyC">Both</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Fully I/O multiplexing capability</p></td><td><p class="TableBodyC">Both</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Supports time-multiplexed mode</p></td><td><p class="TableBodyC">Both</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Supports high-speed interface</p></td><td><p class="TableBodyC">Both</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Chip select selection if XSPI provides dual chip select</p></td><td><p class="TableBodyC">Package dependent</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Supports 16-bit data interface and dual-octal mode</p></td><td><p class="TableBodyC">Only a single i/f, package dependent</p></td></tr></table></div>


### 3.19.2 Extended-SPI interface (XSPI)

The XSPI supports most external serial memories such as serial PSRAMs, serial NAND and serial NOR flash memories, HyperRAM™ and HyperFlash™ memories, with the following functional modes:

- indirect mode: all the operations are performed using the XSPI registers to preset commands, addresses, data and transfer parameters.
- automatic status-polling mode: the external memory status register is periodically read and an interrupt can be generated in case of flag setting.
- memory-mapped mode: the external memory is memory mapped and it is seen by the system as if it was an internal memory, supporting both read and write operations.

The XSPI supports the following protocols with associated frame formats:

- the regular-command frame format with the command, address, alternate byte, dummy cycles and data phase
- the HyperBus™ frame format

 


<div align="center"><table class="TableTitle"><caption class="Body"><h4 class="TableCap" id="1926733">Table 8. <a id="implementation(Viper)%113" name="XREF_20739__Table_211__XSPI_implementation(Viper)%113">XSPI implementation</a></h4></caption><col width="522.38px"/><col width="91.79px"/><thead><tr height="28.00px"><th><p class="TableHeadC" style="margin-top : 0.00pt;margin-bottom : 0.00pt;"><a id="1926740" name="38_TableHeadC_1926740"></a>Feature</p></th><th><p class="TableHeadC" style="margin-top : 0.00pt;margin-bottom : 0.00pt;">XSPI1/2</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">HyperBus standard compliant</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Xccela standard compliant</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">XSPI (JESD251C) standard compliant </p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">AMBA<sup><span class="Superscript" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">®</span></sup> AXI compliant data interface</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Asynchronous AHB clock versus kernel clock</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Functional modes: indirect, automatic status-polling, and memory-mapped</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Dual chip select support (NCS1 and NCS2)</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Read and write support in memory-mapped mode</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Dual-quad configuration</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Dual-octal configuration</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">SDR (single-data rate) and DTR (double-transfer rate)</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Data strobe (DS, DQS)</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Fully programmable opcode</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Fully programmable frame format</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Integrated FIFO for reception and transmission</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">8, 16, and 32-bit data accesses</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Interrupt on FIFO threshold, timeout, operation complete, and access error</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Compliant with dual-XSPI arbiter (communication regulation)</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Extended CSHT timeout</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Memory-mapped write</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Refresh counter</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">High-speed interface</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">GP/HPDMA interface</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Prefetch disable</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Prefetch hardware software</p></td><td><p class="TableBodyC">-</p></td></tr></table></div>


## 3.20 Analog-to-digital converters (ADCs)

The STM32H7Sxx8 devices embed two analog-to-digital converters, which resolution can be configured to 12, 10, 8, or 6 bits. Each ADC shares up to 19 channels, performing conversions in the single-shot or scan mode. In scan mode, automatic conversion is performed on a selected group of analog inputs.

Additional logic functions embedded in the ADC interface allow:

- Simultaneous sample and hold
- Interleaved sample and hold

The ADC can be served by the DMA controller, thus allowing to automatically transfer ADC converted values to a destination location without any software action.

In addition, an analog watchdog feature can accurately monitor the converted voltage of one, some or all selected channels. An interrupt is generated when the converted voltage is outside the programmed thresholds.

To synchronize A/D conversion and timers, the ADCs could be triggered by any of TIM1, TIM2, TIM3, TIM4, TIM6 TIM9, TIM12, and TIM15.

## 3.21 Analog temperature sensor

The temperature sensor generates a voltage VSENSE that varies linearly with temperature. The temperature sensor is internally connected to the ADC1\_INP16 input channel that is used to convert the sensor output voltage into a digital value.

The sensor provides good linearity, but it must be calibrated to obtain a good accuracy of temperature measurement. As the offset of the temperature sensor varies from chip to chip due to process variation, the uncalibrated internal temperature sensor is suitable for applications that detect temperature changes only.

To improve the accuracy of the temperature sensor measurement, each device is individually factory-calibrated by ST. The temperature sensor factory calibration data is stored by STMicroelectronics in the system memory area, and is accessible in read-only mode.

 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1065806">Table 9. <a id="values%113" name="XREF_91027__Table_16__Temperature_sensor_calibration_values%113">Temperature sensor calibration values</a></h4></caption><col width="83.87px"/><col width="348.60px"/><col width="183.71px"/><thead><tr height="42.67px"><th><p class="TableHeadC"><a id="1065812" name="38_TableHeadC_1065812"></a>Calibration value name</p></th><th><p class="TableHeadC">Description</p></th><th><p class="TableHeadC">Memory address</p></th></tr></thead><tr height="37.33px"><td><p class="TableBodyC">TS_CAL1</p></td><td><p class="TableBodyL">Temperature sensor 12-bit raw data acquired by ADC1<br/>at 30 °C (± 5 °C), V<sub><span class="Subscript" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">DDA</span></sub> = V<sub><span class="Subscript" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">REF+</span></sub> = 3.3 V (± 10 mV)</p></td><td><p class="TableBodyC">0x08FF F814 - 0x08FF F815</p></td></tr><tr height="37.33px"><td><p class="TableBodyC">TS_CAL2</p></td><td><p class="TableBodyL">Temperature sensor 12-bit raw data acquired by ADC1<br/>at 130 °C (± 5 °C), V<sub><span class="Subscript" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">DDA</span></sub> = V<sub><span class="Subscript" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">REF+</span></sub> = 3.3 V (± 10 mV)</p></td><td><p class="TableBodyC">0x08FF F818 - 0x08FF F819</p></td></tr></table></div>


## 3.22 Digital temperature sensor (DTS)

The STM32H7Sxx8 embeds a sensor that converts the temperature into a square wave which frequency is proportional to the temperature. The PCLK or the LSE clock can be used as reference clock for the measurements. A formula given in the product reference manual (RM0477) allows to calculate the temperature according to the measured frequency stored in the DTS\_DR register.

## 3.23 VBAT operation

The VBAT power domain contains the RTC, the backup registers and the backup SRAM.

To optimize battery duration, this power domain is supplied by VDD when available or by the voltage applied on VBAT pin (when VDD supply is not present). VBAT power is switched when the PDR detects that VDD dropped below the PDR level.

The voltage on the VBAT pin could be provided by an external battery, a supercapacitor or directly by VDD, in which case, the VDD mode is not functional.

VBAT operation is activated when VDD is not present.

The VBAT pin supplies the RTC, the backup registers and the backup SRAM.

The devices embed an internal VBAT battery charging circuitry that can be activated when VDD is present.

**Note:**

When the microcontroller is supplied from VBAT, external interrupts and RTC alarm/events do not exit it from VBAT operation.

## 3.24 Voltage reference buffer (VREFBUF)

The built-in voltage reference buffer can be used as voltage reference for ADCs , as well as voltage reference for external components through the VREF+ pin.

Three different voltages are supported (refer to the reference manual for details).

## 3.25 Audio digital filter (ADF)

The audio digital filter (ADF) is a high-performance module dedicated to the connection of external sigma-delta (Σ∆) modulators. The table below lists the set of features implemented into the ADF.

 


<div align="right"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1953959">Table 10. <a id="(Viper)%113" name="XREF_98041__Table_314__ADF_features_(Viper)%113">ADF features </a><a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"><sup>1</sup></a></h4></caption><col width="450.85px"/><col width="87.73px"/><thead><tr height="24.00px"><th style="padding-top:3.00pt;padding-bottom:2.00pt;"><p class="TableHeadC" style="margin-top : 2.00pt;margin-bottom : 2.00pt;">Mode or feature</p></th><th style="padding-top:3.00pt;padding-bottom:2.00pt;"><p class="TableHeadC" style="margin-top : 2.00pt;margin-bottom : 2.00pt;">ADF1</p></th></tr></thead><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">Number of filters (DFLTx) and serial interfaces (SITFx)</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">1</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">ADF_CKI0 connected to pins</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">-</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">Sound activity detection (SAD)</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">X</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">RXFIFO depth (number of 24-bit words)</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">4</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">ADC connected to ADCITF1</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">ADC1</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">ADC connected to ADCITF2</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">ADC2</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">Motor dedicated features (SCD, OLD, OEC, INT, snapshot, break)</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">-</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">Main path with CIC4, CIC5</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">X</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">Main path with CIC1,2, 3 or FastSinc</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">-</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">RSFLT, HPF, SAT, SCALE, DLY, Discard functions</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">X</p></td></tr><tr height="18.67px"><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;">Autonomous in Stop modes</p></td><td style="padding-top:3.00pt;padding-bottom:2.00pt;border-left-width:0.299988pt;border-left-style:solid;border-left-color:#000000;border-bottom-width:0.299988pt;border-bottom-style:solid;border-bottom-color:#000000;border-right-width:0.299988pt;border-right-style:solid;border-right-color:#000000;border-top-width:0.299988pt;border-top-style:solid;border-top-color:#000000;"><p class="TableBodyL" style="margin-top : 1.00pt;margin-bottom : 1.00pt;text-align:center;">-</p></td></tr></table><div class="Table_FootNotes"><p class="TableFootnote"><a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1">1.</a>‘X’ = supported, ‘-’ = not supported.</p></div></div>


## 3.26 Digital camera interface (DCMIPP)

The devices embed a camera interface that can connect with camera modules and CMOS sensors through an 8-bit to 16-bit parallel interface, to receive video data. The camera interface can achieve a data transfer rate up to 240 Mbyte/s using a 120 MHz pixel clock. It features:

- Programmable polarity for the input pixel clock and synchronization signals
- Parallel data communication can be 8-, 10-, 12-, 14- or 16-bit
- Supports 8-bit progressive video monochrome or raw bayer format, YCbCr 4:2:2 progressive video, RGB 565 progressive video or compressed data (like JPEG)
- Supports continuous mode or snapshot (a single frame) mode
- Capability to automatically crop the image

## 3.27 Parallel synchronous slave interface (PSSI)

The PSSI is a generic synchronous 8-/16-bit parallel data input/output slave interface. It allows the transmitter to send a data valid signal to indicate when the data is valid, and the receiver to output a flow control signal to indicate when it is ready to sample the data.

The PSSI main features are:

- Slave mode operation
- 8- or 16-bit parallel data input or output
- 8-word (32-byte) FIFO
- Data enable (DE) alternate function input and Ready (RDY) alternate function output.

When enabled, these signals can either allow the transmitter to indicate when the data is valid or the receiver to indicate when it is ready to sample the data, or both.

The PSSI shares most of the circuitry with the digital camera interface (DCMIPP). It thus cannot be used simultaneously with the DCMIPP.

## 3.28 LCD-TFT display controller

The LCD-TFT display controller provides a 24-bit parallel digital RGB (Red, Green, Blue) and delivers all signals to interface directly to a broad range of LCD and TFT panels up to XGA (1024x768) resolution with the following features:

- 2 display layers with dedicated FIFO (64x32-bit)
- Color Look-Up table (CLUT) up to 256 colors (256x24-bit) per layer
- Up to 8 input color formats selectable per layer
- Flexible blending between two layers using alpha value (per pixel or constant)
- Flexible programmable parameters for each layer
- Color keying (transparency color)
- Up to 4 programmable interrupt events
- AXI master interface with burst of 16 words

## 3.29 JPEG codec (JPEG)

The JPEG codec can encode and decode a JPEG stream as defined in the   
ISO/IEC10918-1 specification. It provides an fast and simple hardware compressor and decompressor of JPEG images with full management of JPEG headers.

The JPEG codec main features are as follows:

- 8-bit/channel pixel depths
- Single clock per pixel encoding and decoding
- Support for JPEG header generation and parsing
- Up to four programmable quantization tables
- Fully programmable Huffman tables (two AC and two DC)
- Fully programmable minimum coded unit (MCU)
- Encode/decode support (non simultaneous)
- Single clock Huffman coding and decoding
- Two-channel interface: Pixel/Compress In, Pixel/Compressed Out
- Stallable design
- Support for single greyscale component
- Ability to enable/disable header processing
- Internal register interface
- Fully synchronous design
- Configuration for high-speed decode mode

## 3.30 Random number generator (RNG)

All the devices embed an RNG that delivers 32-bit random numbers generated by an integrated analog circuit.

## 3.31 Cryptographic acceleration (CRYP)

The devices implement state-of-the-art cryptographic algorithms featuring key sizes and computing protection as recommended by national security agencies. These agencies include: NIST for the U.S.A, BSI for Germany or ANSSI for France. The algorithms are used to support privacy, authentication, integrity, entropy and identity attestation.

The crypto engines embedded in STM32 reduce weaknesses in the implementation of critical cryptographic functions. They prevent, for example, the use of weak cryptographic algorithms and key sizes. They also enable shorter processing times and lower power consumption when performing cryptographic operations, by offloading those computations from Cortex-M7. This is especially true for asymmetric cryptography.

For product certification purposes, ST can provides certified device information on how these security functions are implemented and validated.

For more information on crypto engine processing times, refer to their respective sections in the reference manual.

### 3.31.1 Crypto engines features

The table below lists the accelerated cryptographic operations available in the devices. Two AES accelerators are available. One is side-channel attack protected (SAES), while the second is more performance oriented (CRYP).

**Note:**

Additional operations can be added using firmware.

The PKA can accelerate asymmetric crypto operations (like key pair generation, ECC scalar multiplication, point on curve check). See [Section 3.34: Public key accelerator (PKA)](#XREF_32641__3_34_Public_key_accelerator_(PKA)3) for more details.


<div align="center" data-conditional="crypto_sx"><table class="TableTitle"><caption class="TableTitle"><h4 class="TableCap" id="2095777">Table 11. <a id="operations%113" name="XREF_17214__Table_11__Accelerated_cryptographic_operations%113">Accelerated cryptographic operations</a></h4></caption><col width="143.00px"/><col width="51.06px"/><col width="116.56px"/><col width="78.12px"/><col width="149.01px"/><thead><tr height="42.67px"><th><p class="TableHeadC"><a id="2095787" name="38_TableHeadC_2095787"></a>Operations</p></th><th><p class="TableHeadC">Algo-rithm </p></th><th><p class="TableHeadC">Specification</p></th><th><p class="TableHeadC">Key lengths (in bit)</p></th><th><p class="TableHeadC">Modes</p></th></tr></thead><tr height="37.33px"><td><p class="TableBodyL">Get entropy</p></td><td><p class="TableBodyC">RNG</p></td><td><p class="TableBodyL">NIST SP800-90B<a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"><sup>1</sup></a></p></td><td><p class="TableBodyC">N/A</p></td><td><p class="TableBodyL">Software and hardware<a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"><sup>2</sup></a> <span style="font-size : 9.00pt;">modes running in parallel</span></p></td></tr><tr height="40.00px"><td><p class="TableBodyL">Encryption, decryption</p></td><td rowspan="3"><p class="TableBodyC">AES</p></td><td><p class="TableBodyL">FIPS PUB 197</p><p class="TableBodyL">NIST SP800-38A</p></td><td><p class="TableBodyC">128, 256</p></td><td><p class="TableBodyL">ECB, CBC, CTR<a id="3" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_3"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_3"><sup>3</sup></a></p></td></tr><tr height="40.00px"><td><p class="TableBodyL">Authenticated encryption or decryption</p></td><td><p class="TableBodyL">NIST SP800-38C</p><p class="TableBodyL">NIST SP800-38D</p></td><td><p class="TableBodyC">128, 256</p></td><td><p class="TableBodyL">GCM, CCM</p></td></tr><tr height="37.33px"><td><p class="TableBodyL">Cipher-based message authentication code</p></td><td><p class="TableBodyL">NIST SP800-38D</p></td><td><p class="TableBodyC">128, 256</p></td><td><p class="TableBodyL">GMAC</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Checksum</p></td><td><p class="TableBodyC">SHA-1</p></td><td rowspan="2"><p class="TableBodyL">FIPS PUB 180-4</p></td><td><p class="TableBodyC">N/A</p></td><td><p class="TableBodyL">Digest 160-bit</p></td></tr><tr height="40.00px"><td><p class="TableBodyL">Cryptographic hash</p></td><td><p class="TableBodyC">SHA-2</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyL">SHA-224, SHA-256</p><p class="TableBodyL">SHA2-384, SHA2-512</p></td></tr><tr height="40.00px"><td><p class="TableBodyL">Keyed-hashing for message authentication</p></td><td><p class="TableBodyC">HMAC</p></td><td><p class="TableBodyL">FIPS PUB 198-1</p><p class="TableBodyL">IETF RFC 2104</p></td><td><p class="TableBodyC">Short, long (&gt;64 bytes)</p></td><td><p class="TableBodyL">-</p></td></tr><tr height="40.00px"><td><p class="TableBodyL">Encryption/decryption key-pair generation<a id="4" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_4"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_4"><sup>4</sup></a></p></td><td><p class="TableBodyC">RSA</p></td><td><p class="TableBodyL">IETF RFC 8017</p><p class="TableBodyL">NIST SP800-56B</p></td><td><p class="TableBodyC">Up to 4160</p></td><td><p class="TableBodyL">RSAES-OAEP</p></td></tr><tr height="40.00px"><td rowspan="2"><p class="TableBodyL">Signature<a href="#XREF_25310__4__Private_key_cryptography_protected_against_side-ch3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(4)</a><sup></sup> with hashing</p><p class="TableBodyL">Signature verification</p></td><td><p class="TableBodyC">RSA</p></td><td><p class="TableBodyL">IETF RFC 8017</p><p class="TableBodyL">FIPS PUB 186-4</p></td><td><p class="TableBodyC">Up to 4160</p></td><td><p class="TableBodyL">PKCS1-v1_5, PSS</p></td></tr><tr height="57.33px"><td><p class="TableBodyC">ECDSA</p></td><td><p class="TableBodyL">ANSI X9.62</p><p class="TableBodyL">IETF RFC 7027</p><p class="TableBodyL">FIPS PUB 186-4</p></td><td rowspan="2"><p class="TableBodyC">Up to 640</p></td><td rowspan="2"><p class="TableBodyL">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Key agreement</p></td><td><p class="TableBodyC">ECDH</p></td><td><p class="TableBodyL">ANSI X9.42</p></td></tr></table><div class="Table_FootNotes"><p class="TableFootnote"><a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1">1.</a>Certifiable using STMicroelectronics reviewed documents.</p><p class="TableFootnote"><a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2">2.</a>Random numbers distribution to SAES and PKA using a dedicated hardware bus.</p><p class="TableFootnote"><a id="3" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_3"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_3">3.</a>ECB and CBC chaining modes protected against side-channel and timing attacks in SAES.</p><p class="TableFootnote"><a id="4" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_4"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_4">4.</a><a id="side-ch3" name="XREF_25310__4__Private_key_cryptography_protected_against_side-ch3">Private key cryptography protected against side-channel and timing attacks.</a></p></div></div>


**Note:**

Binary curves, Edwards curves and Curve25519 are not supported by the PKA.

## 3.32 Secure AES (SAES)

The devices provide an on-chip hardware AES encryption and decryption engine, which implements countermeasures and mitigations against power and electromagnetic side-channel attacks.

Clocked by the AHB bus clock, the SAES offers very good performance for a DPA resistant hardware accelerator. The SAES engine supports 128-bit or 256-bit keys in electronic code book (ECB), cipher block chaining (CBC), (CTR), (GCM), (CCM), (GMAC) modes.

The SAES can be used for extra-secure on-chip storage for sensitive information.

For more information, refer to the Secure AES coprocessor (SAES) section in reference manual RM0477.

## 3.33 Hash processor (HASH)

The hash processor is a fully compliant implementation of the secure hash algorithm   
(SHA-1, SHA-2 family) and the HMAC (keyed-hash message authentication code) algorithm. HMAC is suitable for applications requiring message authentication.

The hash processor computes FIPS (Federal Information Processing Standards) approved digests of length of 160, 224, 256 bits, for messages of any length less than 264 bits (for SHA-1, SHA-224 and SHA-256) or less than 2128 bits (for SHA-384, SHA-512).

<a id="XREF_32641__3_34_Public_key_accelerator_(PKA)3"></a>

## 3.34 Public key accelerator (PKA)

The PKA (public key accelerator) is intended for the computation of cryptographic public key primitives, specifically those related to RSA, Diffie-Hellmann or ECC (elliptic curve cryptography) over GF(p) (Galois fields). To achieve high performance at a reasonable cost, these operations are executed in the Montgomery domain.

For a given operation, all needed computations are performed within the accelerator, so no further hardware/software elaboration is needed to process the inputs or the outputs.

When manipulating secrets, the PKA incorporates a protection against side-channel attacks (SCA), including differential power analysis (DPA), certified SESIP and PSA security assurance level 3.

## 3.35 Memory cipher engine (MCE)

Memory cipher engine (MCE) defines, in a given address space, multiple regions with specific security setup (encryption, privilege, write). All system bus traffic going through an encrypted region is managed on-the-fly by the MCE, automatically decrypting reads and encrypting writes if authorized.

Multiple ciphering option (stream, block, fast block) are available to offer the best security / performance trade-off.

### 3.35.1 Memory cipher features

the MCE embed a system bus in-line encryption (for writes) and decryption (for reads), based on embedded firewall programming. up to Four encryption modes per region (maximum 4 regions): no encryption (bypass mode), stream cipher, block cipher and fast block cipher modes.

The Start and end of regions are defined with 4 kBytes granularity

The block mode with AES cipher is compatible with ECB mode specified in NIST FIPS publication 197 Advanced encryption standard (AES) (normal or fast).

The stream mode with AES cipher is compliant with CTR mode specified in NIST SP800-38A Recommendation for Block Cipher Modes of Operation.

It Includes a leakage resilient mode of operation as defense against side channel attacks (SCA).

When encryption is enabled, support for AXI-64bit INCRx (x=1 to 8) and WRAPx (x=4) write transactions

### 3.35.2 Memory cipher implementation


<div align="center" data-conditional="crypto_sx"><table class="TableTitle"><caption class="TableTitle"><h4 class="TableCap" id="2095967">Table 12. <span data-conditional="crypto_sx">MCE implementation</span></h4></caption><col width="255.85px"/><col width="141.37px"/><col width="141.37px"/><thead data-conditional="crypto_sx"><tr data-conditional="Crypto_Sx" height="28.00px"><th data-conditional="crypto_sx"><p class="TableHeadC"> MCE features</p></th><th data-conditional="crypto_sx"><p class="TableHeadC">MCE1</p></th><th data-conditional="crypto_sx"><p class="TableHeadC">MCE2/3</p></th></tr></thead><tr data-conditional="crypto_sx" height="22.67px"><td data-conditional="crypto_sx"><p class="TableBodyL">Number of regions</p></td><td colspan="2" data-conditional="crypto_sx"><p class="TableBodyC">4</p></td></tr><tr data-conditional="crypto_sx" height="22.67px"><td data-conditional="crypto_sx"><p class="TableBodyL">Cipher engines</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">AES x 2</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">12 rounds Noekeon x2</p></td></tr><tr data-conditional="crypto_sx" height="22.67px"><td data-conditional="crypto_sx"><p class="TableBodyL">Derive key function</p></td><td colspan="2" data-conditional="crypto_sx"><p class="TableBodyC">normal, fast</p></td></tr><tr data-conditional="crypto_sx" height="22.67px"><td data-conditional="crypto_sx"><p class="TableBodyL">Master key</p></td><td colspan="2" data-conditional="crypto_sx"><p class="TableBodyC">2</p></td></tr><tr data-conditional="crypto_sx" height="22.67px"><td data-conditional="crypto_sx"><p class="TableBodyL">Chaining modes (encryption mode)</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">block, stream</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">block</p></td></tr><tr data-conditional="crypto_sx" height="22.67px"><td data-conditional="crypto_sx"><p class="TableBodyL">Cipher context(s)</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">2</p></td><td data-conditional="crypto_sx"><p class="TableBodyC">0</p></td></tr></table></div>


**Note:**

When MCE is used in conjunction with XSPI it is mandatory to access the flash memory using the memory map mode of the flash memory controller.

## 3.36 Timers and watchdogs

The devices include one advanced-control timers, eleven general-purpose timers, two basic timers, five low-power timers, two watchdogs and a SysTick timer.

All timer counters can be frozen in Debug mode.

[Table 13](#XREF_92852__Table_3_3) compares the features of the advanced-control, general-purpose and basic timers.

 


<div align="center"><table class="TableTitle"><caption class="Body"><h4 class="TableCap" id="1066051">Table 13. <a id="3" name="XREF_92852__Table_3_3">Timer feature comparison</a></h4></caption><col width="69.64px"/><col width="82.91px"/><col width="71.60px"/><col width="70.30px"/><col width="91.89px"/><col width="90.30px"/><col width="68.46px"/><col width="69.05px"/><thead><tr height="57.33px"><th><p class="TableHeadC"><a id="1066067" name="38_TableHeadC_1066067"></a>Timer type</p></th><th><p class="TableHeadC">Timer</p></th><th><p class="TableHeadC">Counter resolution</p></th><th><p class="TableHeadC">Counter type</p></th><th><p class="TableHeadC">Prescaler factor</p></th><th><p class="TableHeadC">DMA request generation</p></th><th><p class="TableHeadC">Capture/<br/>compare channels</p></th><th><p class="TableHeadC">Comple-mentary output</p></th></tr></thead><tr height="52.00px"><td><p class="TableBodyC">Advanced-control</p></td><td><p class="TableBodyC">TIM1</p></td><td><p class="TableBodyC">16-bit</p></td><td><p class="TableBodyC">Up, Down, Up/down</p></td><td><p class="TableBodyC">Any integer between 1 and 65536</p></td><td><p class="TableBodyC">Yes</p></td><td><p class="TableBodyC">4</p></td><td><p class="TableBodyC">4</p></td></tr><tr height="52.00px"><td rowspan="5"><p class="TableBodyC">General purpose</p></td><td><p class="TableBodyC">TIM2,TIM3, TIM4 TIM5</p></td><td><p class="TableBodyC">32-bit</p></td><td><p class="TableBodyC">Up, Down, Up/down</p></td><td><p class="TableBodyC">Any integer between 1 and 65536</p></td><td><p class="TableBodyC">Yes</p></td><td><p class="TableBodyC">4</p></td><td><p class="TableBodyC">No</p></td></tr><tr height="52.00px"><td><p class="TableBodyC">TIM9,TIM12</p></td><td><p class="TableBodyC">16-bit</p></td><td><p class="TableBodyC">Up</p></td><td><p class="TableBodyC">Any integer between 1 and 65536</p></td><td><p class="TableBodyC">No</p></td><td><p class="TableBodyC">2</p></td><td><p class="TableBodyC">No</p></td></tr><tr height="52.00px"><td><p class="TableBodyC">TIM13,TIM14</p></td><td><p class="TableBodyC">16-bit</p></td><td><p class="TableBodyC">Up</p></td><td><p class="TableBodyC">Any integer between 1 and 65536</p></td><td><p class="TableBodyC">No</p></td><td><p class="TableBodyC">1</p></td><td><p class="TableBodyC">No</p></td></tr><tr height="52.00px"><td><p class="TableBodyC">TIM15</p></td><td><p class="TableBodyC">16-bit</p></td><td><p class="TableBodyC">Up</p></td><td><p class="TableBodyC">Any integer between 1 and 65536</p></td><td><p class="TableBodyC">Yes</p></td><td><p class="TableBodyC">2</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="52.00px"><td><p class="TableBodyC">TIM16, TIM17</p></td><td><p class="TableBodyC">16-bit</p></td><td><p class="TableBodyC">Up</p></td><td><p class="TableBodyC">Any integer between 1 and 65536</p></td><td><p class="TableBodyC">Yes</p></td><td><p class="TableBodyC">1</p></td><td><p class="TableBodyC">1</p></td></tr><tr height="52.00px"><td><p class="TableBodyC">Basic</p></td><td><p class="TableBodyC">TIM6, TIM7</p></td><td><p class="TableBodyC">16-bit</p></td><td><p class="TableBodyC">Up</p></td><td><p class="TableBodyC">Any integer between 1 and 65536</p></td><td><p class="TableBodyC">Yes</p></td><td><p class="TableBodyC">0</p></td><td><p class="TableBodyC">No</p></td></tr><tr height="52.00px"><td rowspan="2"><p class="TableBodyC">Low-power timer</p></td><td><p class="TableBodyC">LPTIM1, LPTIM2, LPTIM3</p></td><td rowspan="2"><p class="TableBodyC">16-bit</p></td><td><p class="TableBodyC">Up</p></td><td rowspan="2"><p class="TableBodyC">1, 2, 4, 8, 16, 32, 64, 128</p></td><td><p class="TableBodyC">Yes</p></td><td><p class="TableBodyC">2</p></td><td><p class="TableBodyC">No</p></td></tr><tr height="37.33px"><td><p class="TableBodyC">LPTIM4, LPTIM5</p></td><td><p class="TableBodyC">Up</p></td><td><p class="TableBodyC">No</p></td><td><p class="TableBodyC">0</p></td><td><p class="TableBodyC">No</p></td></tr></table></div>


### 3.36.1 Advanced-control timers (TIM1)

The advanced-control timers (TIM1) can be seen as three-phase PWM generators multiplexed on 6 channels. They have complementary PWM outputs with programmable inserted dead times. They can also be considered as complete general-purpose timers. Their 4 independent channels can be used for:

- Input capture
- Output compare
- PWM generation (edge or center-aligned modes) with full modulation capability (0 - 100%)
- One-pulse mode output

In Debug mode, the advanced-control timer counter can be frozen and the PWM outputs disabled in order to turn off any power switches driven by these outputs.

The advanced-control timer can work together with the TIMx timers via the Timer Link feature for synchronization or event chaining.

TIM1 support independent DMA request generation.

### 3.36.2 General-purpose timers (TIMx)

There are up to elven synchronizable general-purpose timers embedded in the STM32H7Sxx8 devices (see [Table 13: Timer feature comparison](#XREF_92852__Table_3_3) for differences).

- TIM2, TIM3, TIM4, TIM5

They are full-featured general-purpose timers with 32-bit auto-reload up/downcounter and 16-bit prescaler.

These timers feature four independent channels for input capture/output compare, PWM or one-pulse mode output. They can work together, or with the other general-purpose timers via the Timer Link feature for synchronization or event chaining.

The counters can be frozen in Debug mode.

All have independent DMA request generation and support quadrature encoders.

They are capable of handling quadrature (incremental) encoder signals and the digital outputs from 1 to 3 hall-effect sensors.

- TIM9, TIM12, TIM13, TIM14, TIM15, TIM16, TIM17

These timers are based on a 16-bit auto-reload upcounter and a 16-bit prescaler. TIM13, TIM14, TIM16 and TIM17 feature one independent channel,

TIM9, TIM12 and TIM15 have two independent channels for input capture/output compare, PWM or one-pulse mode output. They can be synchronized with the TIM2, TIM3, TIM4, TIM5 full-featured general-purpose timers or used as simple time bases.

### 3.36.3 Basic timers TIM6 and TIM7

These timers are mainly used for waveform generation. They can also be used as a generic 16-bit time base.

TIM6 and TIM7 support independent DMA request generation.

### 3.36.4 Low-power timers (LPTIM1, LPTIM2, LPTIM3, LPTIM4, LPTIM5)

The devices embed five low-power timers. These timers have an independent clock and are running in Stop mode if they are clocked by LSE, LSI or an external clock. They are able to wake up the system from Stop mode.

### 3.36.5 Independent watchdog

The independent watchdog is based on a 12-bit downcounter and 4-bit prescaler. It is clocked from an independent 32 kHz internal RC and as it operates independently from the main clock, it can operate in Stop and Standby modes. It can be used either as a watchdog to reset the device when a problem occurs, or as a free-running timer for application timeout management. It is hardware- or software-configurable through the option bytes.

### 3.36.6 Window watchdog

The window watchdog is based on a 7-bit downcounter that can be set as free-running. It can be used as a watchdog to reset the device when a problem occurs. It is clocked from the main clock. It has an early warning interrupt capability and the counter can be frozen in debug mode.

### 3.36.7 SysTick timer

This timer is dedicated to real-time operating systems, but could also be used as a standard downcounter. It features:

- A 24-bit downcounter
- Autoreload capability
- Maskable system interrupt generation when the counter reaches 0
- Programmable clock source.

## 3.37 Real-time clock (RTC)

The RTC provides an automatic wakeup to manage all low-power modes.

The real-time clock (RTC) is an independent BCD timer/counter. The RTC provides a time-of-day clock/calendar with programmable alarm interrupts.

The RTC includes also a periodic programmable wakeup flag with interrupt capability.

After backup domain reset, all RTC registers are protected against possible parasitic write accesses except the one’s configured in privilege mode.

As long as the supply voltage remains in the operating range, the RTC never stops, regardless of the device status (Run mode, Low-power mode or under reset).

The RTC unit main features are the following:

- Calendar with subseconds, seconds, minutes, hours (12 or 24 format), day (day of week), date (day of month), month, and year.
- Daylight saving compensation programmable by software.
- Programmable alarm with interrupt function. The alarm can be triggered by any combination of the calendar fields.
- Automatic wakeup unit generating a periodic flag that triggers an automatic wakeup interrupt.
- Reference clock detection: a more precise second source clock (50 or 60 Hz) can be used to enhance the calendar precision.
- Accurate synchronization with an external clock using the subsecond shift feature.
- Digital calibration circuit (periodic counter correction): 0.95 ppm accuracy, obtained in a calibration window of several seconds
- Timestamp function for event saving
- Maskable interrupts/events:
<br>- Alarm A
<br>- Alarm B
<br>- Wakeup interrupt
<br>- Timestamp

## 3.38 Tamper and backup registers (TAMP)

32 x 32-bit backup registers are retained in all low-power modes and also in VBAT mode. They can be used to store sensitive data as their content is protected by an tamper detection circuit. 8 tamper pins (8 input or 8 outputs) and 12 internal tampers are available for anti-tamper detection. The 8 external tamper pins can be configured for edge detection, edge and level, level detection with filtering, or up to 4 active tamper which increases the security level by auto checking that the tamper pins are not externally opened or shorted.

TAMP main features

- 32 backup registers:
<br>- the backup registers (TAMP\_BKPxR) are implemented in the RTC domain that remains powered-on by VBAT when the VDD power is switched off.
- 8 external tamper detection events.
<br>- Each external event can be configured to be active (4 Tamper) or passive (8 Tamper).
<br>- External passive tampers with configurable filter and internal pull-up.
- 11 internal tamper events.
- Any tamper detection can generate a RTC timestamp event.
- Any tamper detection erases the backup registers.
- Monotonic counter.

## 3.39 Inter-integrated circuit interface (I2C)

The STM32H7Sxx8 embeds three I2C interfaces.

The I2C bus interface handles communications between the microcontroller and the serial I2C bus. It controls all I2C bus-specific sequencing, protocol, arbitration and timing.

The I2C peripheral supports:

- I2C-bus specification and user manual rev. 5 compatibility:
<br>- Target and controller modes, multimaster capability
<br>- Standard-mode (Sm), with a bit rate up to 100 kbit/s
<br>- Fast-mode (Fm), with a bit rate up to 400 kbit/s
<br>- Fast-mode Plus (Fm+), with a bit rate up to 1 Mbit/s and 20 mA output drive I/Os
<br>- 7-bit and 10-bit addressing mode, multiple 7-bit slave addresses
<br>- Programmable setup and hold times
<br>- Optional clock stretching
- System management bus (SMBus) specification rev 2.0 compatibility:
<br>- Hardware PEC (packet error checking) generation and verification with ACK control
<br>- Address resolution protocol (ARP) support
<br>- SMBus alert
- Power system management protocol (PMBusTM) specification rev 1.1 compatibility
- Independent clock: a choice of independent clock sources allowing the I2C communication speed to be independent from the PCLK reprogramming.
- Wakeup from Stop mode on address match[^a]
- Programmable analog and digital noise filters
- 1-byte buffer with DMA capability

## 3.40 Improved inter-integrated circuit (I3C)

The I3C interface handles communication between this device and others, such as sensors and host processor(s) that are connected to an I3C bus.

- The I3C peripheral implements all the required features of the MIPI I3C specification v1.1. It can control all I3C bus-specific sequencing, protocol, arbitration, and timing. It acts as a controller (formerly known as master) or as a target (formerly known as slave).
- The I3C peripheral, acting as controller, improves the features of the I2C interface, while preserving some backward compatibility; it allows an I2C target to operate on an I3C bus in legacy I2C fast-mode (Fm) or legacy I2C fast-mode plus (Fm+), provided that the latter does not perform clock stretching.
- The I3C peripheral can be used with DMA in order to offload the CPU.

Refer to reference manual RM0477 for full details of the I3C controller features versus MIPI v1.1.

## 3.41 Universal synchronous/asynchronous receiver transmitter (USART/UART)    and low-power universal asynchronous receiver transmitter (LPUART)

The STM32H7Sxx8 has three embedded universal synchronous receiver transmitters (USART1, USART2 and USART3) and four universal asynchronous receiver transmitters (UART4, UART5, UART7 and UART8) and one low-power universal asynchronous receiver transmitter (LPUART1). Refer to [Table 14](#XREF_42342__Table_14__USART/LPUART_features%113) for a summary of USARTx UARTx and LPUART features.


<div align="left"><table class="TableTitle" style="margin-bottom:10.00pt;"><caption class="TableTitle"><h4 class="TableCap" id="1924047">Table 14. <a id="features%113" name="XREF_42342__Table_14__USART_LPUART_features%113">USART, UART and LPUART features</a></h4></caption><col width="269.81px"/><col width="93.10px"/><col width="93.10px"/><col width="82.57px"/><thead><tr height="42.67px"><th><p class="TableHeadC"><a id="1924061" name="38_TableHeadC_1924061"></a>Modes/features<span style="font-size : 10.00pt;"><a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"><sup>1</sup></a></span></p></th><th><p class="TableHeadC">Full feature set</p></th><th><p class="TableHeadC">Basic feature set</p></th><th><p class="TableHeadC">Low-power feature set</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">Hardware flow control for modem</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Continuous communication using DMA</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Multiprocessor communication</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Synchronous mode (master/slave)</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Smartcard mode</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Single-wire half-duplex communication</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">IrDA SIR ENDEC block</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">LIN mode</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Dual clock domain</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Receiver timeout interrupt</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Modbus communication</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Auto baud rate detection</p></td><td><p class="TableBodyC">X </p></td><td><p class="TableBodyC">X </p></td><td><p class="TableBodyC">-</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Driver Enable</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">USART data length</p></td><td colspan="3"><p class="TableBodyC">7, 8 and 9 bits</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Tx/Rx FIFO</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Tx/Rx FIFO size (bytes)</p></td><td colspan="3"><p class="TableBodyC">16</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Wake-up from low-power mode</p></td><td><p class="TableBodyC">X<a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"><sup>2</sup></a></p></td><td><p class="TableBodyC">X<a href="#XREF_58607__2__Wakeup_supported_from_Stop_mode_3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(2)</a><sup></sup></p></td><td><p class="TableBodyC">X<a href="#XREF_58607__2__Wakeup_supported_from_Stop_mode_3" style="font-family : Arial ; font-weight:normal;font-style:normal;font-size : 9.00pt;text-decoration:none;font-kerning:normal;text-transform:none;font-stretch:normal;color:#000000;background-color:transparent;letter-spacing : 0.00em;">(2)</a><sup></sup></p></td></tr></table><div class="Table_FootNotes"><p class="TableFootnote"><a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1">1.</a>“X” = supported, “-” = not supported.</p><p class="TableFootnote" style="font-kerning:none;"><a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2">2.</a><span style="font-size : 9.50pt;"><a id="3" name="XREF_58607__2__Wakeup_supported_from_Stop_mode_3" style="font-size : 9.50pt;"></a></span>Wake-up supported from Stop mode.</p></div></div>


### 3.41.1  Universal synchronous/asynchronous receiver transmitter   (USART/UART)

The USART offers a flexible means to perform full-duplex data exchange with external equipment requiring an industry standard NRZ asynchronous serial data format. A very wide range of baud rates can be achieved through a fractional baud rate generator.

The USART supports both synchronous one-way and half-duplex single-wire communications, as well as LIN (local interconnection network), smartcard protocol, IrDA (infrared data association) SIR ENDEC specifications, and modem operations (CTS/RTS).

Multiprocessor communications are also supported.

High-speed data communications are possible by using the DMA (direct memory access) for multibuffer configuration.

 


<div align="left"><table class="TableTitle" style="margin-bottom:10.00pt;"><caption class="TableTitle"><h4 class="TableCap" id="1954261">Table 15. Instance implementation on <span data-keyref="RPNGeneric">STM32H7Sxx8</span></h4></caption><col width="400.41px"/><col width="138.18px"/><thead><tr height="28.00px"><th><p class="TableHeadC">Instance</p></th><th><p class="TableHeadC" style="margin-top : 2.00pt;margin-bottom : 2.00pt;"><span data-keyref="RPNGeneric">STM32H7Sxx8</span></p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyC">USART1</p></td><td><p class="TableBodyC">Full</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">USART2</p></td><td><p class="TableBodyC">Full</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">USART3</p></td><td><p class="TableBodyC">Full</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">UART4</p></td><td><p class="TableBodyC">Basic</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">UART5</p></td><td><p class="TableBodyC">Basic</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">UART7</p></td><td><p class="TableBodyC">Basic</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">UART8</p></td><td><p class="TableBodyC">Basic</p></td></tr><tr height="22.67px"><td><p class="TableBodyC">LPUART1</p></td><td><p class="TableBodyC">Low-power</p></td></tr></table></div>


### 3.41.2 Low-power universal asynchronous receiver transmitter (LPUART)

The LPUART is an UART which enables bidirectional UART communications with a limited power consumption. Only 32.768 kHz LSE clock is required to enable UART communications up to 9600 baud. Higher baud rates can be reached when the LPUART is clocked by clock sources different from the LSE clock.

Even when the microcontroller is in low-power mode, the LPUART can wait for an incoming

UART frame while having an extremely low energy consumption. The LPUART includes all necessary hardware support to make asynchronous serial communications possible with minimum power consumption.

It supports half-duplex single-wire communications and modem operations (CTS/RTS). It also supports multiprocessor communications.

DMA (direct memory access) can be used for data transmission/reception.

## 3.42 Serial peripheral interface (SPI)/inter- integrated sound interfaces (I2S)

### 3.42.1 Introduction

The device embed six serial peripheral interfaces (SPI) that can be used to communicate with external devices while using the specific synchronous protocol. The SPI protocol supports half-duplex, full-duplex and simplex synchronous, serial communication with external devices.

The interface can be configured as master or slave and can operate in multi-slave or multi-master configurations. The device configured as master provides communication clock (SCK) to the slave device. The slave select (SS) and ready (RDY) signals can be applied optionally just to setup communication with concrete slave and to assure it handles the data flow properly. The Motorola® data format is used by default, but some other specific modes are supported as well.

### 3.42.2 SPI main features

- Full-duplex synchronous transfers on three lines
- Half-duplex synchronous transfer on two lines (with bidirectional data line)
- Simplex synchronous transfers on two lines (with unidirectional data line)
- From 4-bit up to 32-bit data size selection or fixed to multiply of 8-bit
- Multi master or multi slave mode capability
- Dual clock domain, the peripheral kernel clock is independent of APB bus clock
- Baud rate prescaler up to kernel frequency/2 or bypass from RCC in Master mode
- Protection of configuration and setting
- Hardware or software management of SS for both master and slave
- Adjustable minimum delays between data and between SS and data flow
- Configurable SS signal polarity and timing, MISO x MOSI swap capability
- Programmable clock polarity and phase
- Programmable data order with MSB-first or LSB-first shifting
- Programmable number of data within a transaction to control SS and CRC
- Dedicated transmission and reception flags with interrupt capability
- SPI Motorola and TI formats support
- Hardware CRC feature can verify integrity of the communication at the end of transaction by:
<br>- Adding CRC value in Tx mode
<br>- Automatic CRC error checking for Rx mode
- Error detection with interrupt capability in case of data overrun, CRC error, data underrun, the mode fault and frame error at dependency on the operating mode
- Two multiply of 8-bit embedded Rx and Tx FIFOs (FIFO size depends on instance)
- Configurable FIFO thresholds (data packing)
- Capability to handle data streams by system DMA controller
- Configurable behavior at slave underrun condition (support of cascaded circular buffers)
- optional status pin RDY signalizing the slave device ready to handle the data flow

### 3.42.3 SPI implementation

[Table 16](#XREF_92733__Table_581__SPI_features3) describes the SPI implementation. The instances are applied either with a full set or a limited set of features.

 


<div align="center"><table class="TableTitle"><caption class="Body"><h4 class="TableCap" id="1066629">Table 16. <a id="features3" name="XREF_92733__Table_581__SPI_features3">SPI features</a></h4></caption><col width="135.86px"/><col width="240.03px"/><col width="238.28px"/><thead><tr height="42.67px"><th><p class="TableHeadC" style="margin-top : 0.00pt;margin-bottom : 0.00pt;"><a id="1066635" name="38_TableHeadC_1066635"></a>SPI feature</p></th><th><p class="TableHeadC" style="margin-top : 0.00pt;margin-bottom : 0.00pt;">SPI2S1, SPI2S2, SPI2S3 and SPI2S6<br/>(full feature set instances)</p></th><th><p class="TableHeadC" style="margin-top : 0.00pt;margin-bottom : 0.00pt;">SPI4 and SPI5<br/>(full feature set instances)</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">Data and CRC size</p></td><td><p class="TableBodyC">Configurable from 4 to 32- bit</p></td><td><p class="TableBodyC">Configurable from 4 to 16- bit</p></td></tr><tr height="37.33px"><td><p class="TableBodyL">CRC computation</p></td><td><p class="TableBodyC">CRC polynomial length configurable from 5 to 33- bit</p></td><td><p class="TableBodyC">CRC polynomial length configurable from 5 to 17- bit</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Size of FIFOs</p></td><td><p class="TableBodyC">16x8-bit</p></td><td><p class="TableBodyC">8x8-bit</p></td></tr><tr height="37.33px"><td><p class="TableBodyL">Number of data control (TSIZE)</p></td><td><p class="TableBodyC">Up to 65536</p></td><td><p class="TableBodyC">Up to 65536</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">I2S feature</p></td><td><p class="TableBodyC">Yes</p></td><td><p class="TableBodyC">No</p></td></tr><tr height="52.00px"><td><p class="TableBodyL">Autonomous in Stop modes with wakeup capability</p></td><td><p class="TableBodyC">No</p></td><td><p class="TableBodyC">No</p></td></tr><tr height="52.00px"><td><p class="TableBodyL">Autonomous in LP-Stop and Standby modes with wakeup capability</p></td><td><p class="TableBodyC">No</p></td><td><p class="TableBodyC">No</p></td></tr></table></div>


**Note:**

For detailed information about instances capabilities to exit from Stop and Standby modes refer to SPI wakeup and interrupt requests in reference manual RM0477.

## 3.43 Serial audio interfaces (SAI)

The devices embed two SAI. Refer to [Table 17: STM32H7Sxx8 SAI features](#XREF_10304__Table_14__STM32H7RSxx_SAI_features%113) for the features implementation. The SAI bus interface handles communications between the microcontroller and the serial audio protocol.

### 3.43.1 SAI main features

The devices embed 2 SAIs that allow the design of many stereo or mono audio protocols such as I2S, LSB or MSB-justified, PCM/DSP, TDM or AC’97. An SPDIF output is available when the audio block is configured as a transmitter. To bring this level of flexibility and reconfigurability, the SAI contains two independent audio sub-blocks. Each block has it own clock generator and I/O line controller.

Audio sampling frequencies up to 192 kHz are supported.

In addition, up to 4 microphones can be supported thanks to an embedded PDM interface.

The SAI can work in master or slave configuration. The audio sub-blocks can be either receiver or transmitter and can work synchronously or asynchronously (with respect to the other one). The SAI can be connected with other SAIs to work synchronously.

### 3.43.2 SAI implementation

 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1066713">Table 17. <a id="features%113" name="XREF_10304__Table_14__STM32H7RSxx_SAI_features%113"></a><span data-keyref="RPNGeneric">STM32H7Sxx8</span> SAI features<a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"><sup>1</sup></a></h4></caption><col width="427.01px"/><col width="93.58px"/><col width="93.58px"/><thead><tr height="28.00px"><th><p class="TableHeadC">SAI features</p></th><th><p class="TableHeadC">SAI1</p></th><th><p class="TableHeadC">SAI2</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">I2S, LSB or MSB-justified, PCM/DSP, TDM, AC’97</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">FIFO size</p></td><td><p class="TableBodyC">8 words</p></td><td><p class="TableBodyC">8 words</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">SPDIF</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">PDM</p></td><td><p class="TableBodyC">X<a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"><sup>2</sup></a></p></td><td><p class="TableBodyC">-</p></td></tr></table><div class="Table_FootNotes"><p class="TableFootnote"><a id="1" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_1"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_1">1.</a>‘X’ = supported, ‘-’ = not supported.</p><p class="TableFootnote"><a id="2" name="DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTH_2"></a><a href="#DS%20STM32HRS%20functional%20desc2_DS%20STM32HRS%20functional%20desc2_FTB_2">2.</a>Only signals D[3:1], and CK[2:1] are available.</p></div></div>


## 3.44 SPDIFRX receiver interface (SPDIFRX)

The SPDIFRX peripheral is designed to receive an S/PDIF flow compliant with IEC-60958 and IEC-61937. These standards support simple stereo streams up to high sample rate, and compressed multi-channel surround sound, such as those defined by Dolby or DTS (up to 5.1).

The main SPDIFRX features are the following:

- Up to 4 inputs available
- Automatic symbol rate detection
- Maximum symbol rate: 12.288 MHz
- Stereo stream from 32 to 192 kHz supported
- Supports Audio IEC-60958 and IEC-61937, consumer applications
- Parity bit management
- Communication using DMA for audio samples
- Communication using DMA for control and user channel information
- Interrupt capabilities

The SPDIFRX receiver provides all the necessary features to detect the symbol rate, and decode the incoming data stream. The user can select the wanted SPDIF input, and when a valid signal is available, the SPDIFRX resamples the incoming signal, decode the Manchester stream, recognize frames, sub-frames and blocks elements. It delivers to the CPU decoded data, and associated status flags.

The SPDIFRX also offers a signal named spdif\_frame\_sync, which toggles at the S/PDIF sub-frame rate that is used to compute the exact sample rate for clock drift algorithms.

## 3.45 Management data input/output (MDIO) slaves

The devices embed an MDIO slave interface it includes the following features:

- 32 MDIO register addresses, each of which is managed using separate input and output data registers:
<br>- 32 x 16-bit firmware read/write, MDIO read-only output data registers
<br>- 32 x 16-bit firmware read-only, MDIO write-only input data registers
- Configurable slave (port) address
- Independently maskable interrupts/events:
<br>- MDIO register write
<br>- MDIO register read
<br>- MDIO protocol error
- Able to operate in and wake up from STOP mode

## 3.46 Secure digital input/output MultiMediaCard interface (SDMMC)

Two secure digital input/output MultiMediaCard interfaces (SDMMC) provide an interface between the AHB bus and SD memory cards, SDIO devices and e.MMC devices.

The SDMMC features include the following:

- Full compliance with MultiMediaCard System Specification Version 5.1.  
  Card support for three different databus modes: 1-bit (default), 4-bit and 8-bit.   
  (HS200 speed limited by maximum allowed I/O speed, HS400 is not supported)
- Full compatibility with previous versions of MultiMediaCards (backward compatibility).
- Full compliance with SD memory card specifications version 6.0.  
  (SDR104 SDMMC\_CK speed limited to maximum allowed I/O speed, SPI mode and UHS-II mode not supported).
- Full compliance with SDIO card specification version 4.0.  
  Card support for two different databus modes: 1-bit (default) and 4-bit.  
  (SDR104 SDMMC\_CK speed limited to maximum allowed I/O speed, SPI mode and UHS-II mode not supported).
- Data transfer up to 208 Mbyte/s for the 8-bit mode. (depending maximum allowed I/O speed).
- Data and command output enable signals to control external bidirectional drivers.
- The SDMMC host interface embeds a dedicated DMA controller allowing high-speed transfers between the interface and the SRAM.
- IDMA linked list support

Each SDMMC is coupled with a delay block (DLYB) allowing support of an external data frequency above 100 MHz.

## 3.47 Controller area network (FDCAN1, FDCAN2)

The controller area network (CAN) subsystem consists of two CAN module, a shared message RAM memory and a configuration block.

The modules (FDCAN) are compliant with ISO 11898-1: 2015 (CAN protocol specification version 2.0 part A, B) and CAN FD protocol specification version 1.0.

A 2 Kbyte message RAM implements filters, receives FIFOs, transmits event FIFOs and transmits FIFOs.

The FDCAN main features are:

- Conform with CAN protocol version 2.0 part A, B and ISO 11898-1: 2015, -4
- CAN FD with maximum 64 data bytes supported
- CAN error logging
- AUTOSAR and J1939 support
- Improved acceptance filtering
- 2 receive FIFOs of three payloads each (up to 64 bytes per payload)
- Separate signaling on reception of high priority messages
- Transmit FIFO / queue of three payload (up to 64 bytes per payload)
- Configurable transmit Event FIFO
- Programmable loop-back test mode
- Maskable module interrupts
- Two clock domains: APB bus interface and CAN core kernel clock
- Power-down support

## 3.48 Universal serial bus on-the-go full-speed (OTG\_FS)

The main features support both host-mode and device-mode.It is compliant with the Universal Serial Bus Specification Rev 2.0. it includes an on-chip full-speed PHY.

It includes full support (PHY) for the optional On-The-Go (OTG) protocol detailed in the On-The-Go Supplement Rev 2.0 specification. it support the A-B device identification (ID line) .It supports OTG monitoring of VBUS levels with internal comparators and the SOF pulse on PAD ALT function.

- SOF pulse internal connection to timer (TIM2 and.TIM5)

It includes power saving features such as system stop during USB suspend, switch-off of clock domains internal to the digital core, PHY and DFIFO power management. it includes a dedicated RAM of 1.25 Kbytes with advanced FIFO control as configurable partitioning of RAM space into different FIFOs for flexible and efficient use of RAM

It supports charging port detection as described in Battery Charging Specification Revision 1.2.

 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1066816">Table 18. OTG_FS speeds supported</h4></caption><col width="205.33px"/><col width="111.08px"/><col width="111.08px"/><col width="111.08px"/><thead><tr height="28.00px"><th><p class="TableHeadC">Mode</p></th><th><p class="TableHeadC">HS (480 Mbit/s)</p></th><th><p class="TableHeadC">FS (12 Mbit/s)</p></th><th><p class="TableHeadC">LS (1.5 Mbit/s)</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">Host mode</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Device mode</p></td><td><p class="TableBodyC">-</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td></tr></table></div>


## 3.49 Universal serial bus on-the-go high-speed (OTG\_HS)

The devices embed one USB High Speed host/device (up to 480 Mbit/s) with one physical port. OTG\_HS supports both low-speed, full-speed as well as high-speed modes. It integrates a physical interface (PHY) which can be used for either low-speed (1.5 Mbit/s), full-speed (12 Mbit/s) or high-speed operation (480 Mbit/s). it includes the SOF pulse on PAD ALT function.

- SOF pulse internal connection to timer (TIM2 and TIM5)

It includes power saving features such as system stop during USB suspend, switch-off of clock domains internal to the digital core, PHY and DFIFO power management. it includes a dedicated RAM of 1.25 Kbytes with advanced FIFO control as configurable partitioning of RAM space into different FIFOs for flexible and efficient use of RAM

It supports charging port detection as described in Battery Charging Specification Revision 1.2.

The OTG\_HS uses a dedicated digital power supply, DVDD. This should be connected to VCAP when used, and to GND when not used.

 


<div align="center"><table class="TableTitle"><caption class="TableCap"><h4 class="TableCap" id="1066857">Table 19. OTG_HS speeds supported</h4></caption><col width="205.33px"/><col width="111.08px"/><col width="111.08px"/><col width="111.08px"/><thead><tr height="28.00px"><th><p class="TableHeadC">Mode</p></th><th><p class="TableHeadC">HS (480 Mbit/s)</p></th><th><p class="TableHeadC">FS (12 Mbit/s)</p></th><th><p class="TableHeadC">LS (1.5 Mbit/s)</p></th></tr></thead><tr height="22.67px"><td><p class="TableBodyL">Host mode</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td></tr><tr height="22.67px"><td><p class="TableBodyL">Device mode</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">X</p></td><td><p class="TableBodyC">-</p></td></tr></table></div>


## 3.50 Ethernet MAC interface with dedicated DMA controller (ETH)

The devices provide an IEEE-802.3-2002-compliant media access controller (MAC) for ethernet LAN communications through an industry-standard medium-independent interface (MII) or a reduced medium-independent interface (RMII). The microcontroller requires an external physical interface device (PHY) to connect to the physical LAN bus (twisted-pair, fiber, and so on). The PHY is connected to the device MII port using 21 signals for MII or 12 signals for RMII, and can be clocked using the 25 MHz (MII) from the microcontroller.

The devices include the following features:

- Supports 10 and 100 Mbit/s rates
- Dedicated DMA controller allowing high-speed transfers between the dedicated SRAM and the descriptors
- Tagged MAC frame support (VLAN support)
- Half-duplex (CSMA/CD) and full-duplex operation
- MAC control sublayer (control frames) support
- 32-bit CRC generation and removal
- Several address filtering modes for physical and multicast address (multicast and group addresses)
- 32-bit status code for each transmitted or received frame
- Internal FIFOs to buffer transmit and receive frames. The transmit FIFO and the receive FIFO are both 2 Kbytes.
- Supports hardware PTP (precision time protocol) in accordance with IEEE 1588 2008 (PTP V2) with the time stamp comparator connected to the TIM2 input
- Triggers interrupt when system time becomes greater than target time

## 3.51 USB Type-C power delivery controller (UCPD)

The devices embed one controllers compliant with USB Type-C Rev.2.1 and USB Power Delivery Rev. 3.1 specifications.

The controllers use specific I/Os supporting the USB Type-C and USB Power Delivery requirements, featuring the USB Type-C pull-up (Rp, current source) and pull-down (Rd, resistors) and the USB Power Delivery message transmission and reception

The digital controller handles embed the USB Type-C level detection with de-bounce, generating interrupts and FRS detection, generating an interrupt

The interface offers low-power operation compatible with Stop mode, maintaining the capacity to detect incoming USB Power Delivery messages and FRS signaling.

## 3.52 High-definition multimedia interface - consumer electronics control (HDMI-CEC)

The device embeds a HDMI-CEC controller that provides hardware support for the consumer electronics control (CEC) protocol (supplement 1 to the HDMI standard).

This protocol provides high-level control functions between all audiovisual products in an environment. It is specified to operate at low speeds with minimum processing and memory overhead. It has a clock domain independent from the CPU clock, allowing the HDMI-CEC controller to wake up the MCU from Stop mode on data reception.

## 3.53 Development support

### 3.53.1 Serial-wire/JTAG debug port (SWJ-DP)

The Arm SWJ-DP interface is embedded and is a combined JTAG and serial-wire debug port that enables either a serial wire debug or a JTAG probe to be connected to the target.

Debug is performed using two pins only instead of five required by the JTAG (JTAG pins can be re-used as GPIO with alternate function): the JTAG TMS and TCK pins are shared with SWDIO and SWCLK, respectively, and a specific sequence on the TMS pin is used to switch between JTAG-DP and SW-DP.

### 3.53.2 Embedded Trace Macrocell

The Arm Embedded Trace Macrocell (ETM) provides a greater visibility of the instruction and data flow inside the CPU core by streaming compressed data at a very high rate from the devices through a small number of ETM pins to an external hardware trace port analyzer (TPA) device.

Real-time instruction and data flow activity be recorded and then formatted for display on the host computer that runs the debugger software. TPA hardware is commercially available from common development tool vendors.

The ETM operates with third party debugger software tools.

[^a]: MCE1,2,and 3 are not available in STM32H7Rxx parts
