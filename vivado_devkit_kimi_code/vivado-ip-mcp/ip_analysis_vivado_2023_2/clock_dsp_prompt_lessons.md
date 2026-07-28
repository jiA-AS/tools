# Clock / DSP IP Prompt Lessons

本文件记录从 `clk_wiz` 工程态探针开始提炼出的通用提示词规则，供后续 `clk_wiz`、`dds_compiler`、`fir_compiler`、`cordic`、`xfft` 等复杂 IP 使用。

## clk-wiz-user-vs-derived

- applies_to: `clk_wiz`
- failure_type: `overconfigured_derived`
- symptom: 子智能体容易把 `MMCM_*`、`PLL_*` 分频/倍频/相位误差字段当成必须手写参数。
- root_cause: `clk_wiz` 的 `component.xml` 同时包含 user parameters 和 generated model parameters。
- fix_prompt: 对 `clk_wiz`，必须先把参数分为 user-declared、derived/generated、port-enabler 三类。除非目标分支明确是 manual primitive tuning，否则 `MMCM_*` / `PLL_*` 只能列为 derived/validate observation，不得进入 minimal Tcl。
- regression_check: `clocking.two_outputs.input50.output50_100.reset_locked` 分支的 minimal Tcl 应包含 `PRIM_IN_FREQ`、`CLKOUTn_USED`、`CLKOUTn_REQUESTED_*`、`USE_RESET`、`USE_LOCKED`，不应强行写 `MMCM_CLKFBOUT_MULT_F`、`MMCM_DIVCLK_DIVIDE`。

## clock-frequency-pairs

- applies_to: `clk_wiz`, clocking IP
- failure_type: `wrong_unit`
- symptom: 输入时钟只写频率，不写周期；或者 MHz/ns 单位混乱。
- root_cause: Clocking Wizard 同时暴露 `PRIM_IN_FREQ` 和 `PRIM_IN_TIMEPERIOD`。
- fix_prompt: 点开输入时钟分支时，必须同时记录频率和周期，并写明单位。`50 MHz` 对应 `20 ns`，`100 MHz` 对应 `10 ns`。
- regression_check: 50 MHz 输入分支必须写 `CONFIG.PRIM_IN_FREQ {50.0}` 与 `CONFIG.PRIM_IN_TIMEPERIOD {20.0}`。

## clock-output-branch-contract

- applies_to: `clk_wiz`
- failure_type: `missed_parameter`
- symptom: 只写 `CLKOUT1_REQUESTED_OUT_FREQ`，漏掉 `CLKOUT1_USED`、`NUM_OUT_CLKS` 或端口名。
- root_cause: 输出时钟分支既有频率参数，也有使能和端口命名参数。
- fix_prompt: 点开 `output_clock.N` 分支时，必须记录 `CLKOUTn_USED`、`CLKOUTn_REQUESTED_OUT_FREQ`、`CLKOUTn_REQUESTED_PHASE`、`CLKOUTn_REQUESTED_DUTY_CYCLE`、`CLK_OUTn_PORT`；多输出时还要记录 `NUM_OUT_CLKS`。
- regression_check: 双输出分支必须声明 `CLKOUT1_USED=true`、`CLKOUT2_USED=true`、`NUM_OUT_CLKS=2`、`CLK_OUT1_PORT`、`CLK_OUT2_PORT`。

## dsp-format-interface-channel-split

- applies_to: `dds_compiler`, `fir_compiler`, `cordic`, `xfft`
- failure_type: `wrong_dependency`
- symptom: 子智能体把算法参数、数据格式、AXIS 端口、reload/config channel 混在一个分支里。
- root_cause: DSP IP 的 GUI 分支通常是 algorithm -> format/width -> interface/channel -> implementation/latency。
- fix_prompt: DSP IP 必须先划分四层：algorithm mode、numeric format/width、interface/channel、implementation/latency。每层单独 opened_path，未点开的 channel 必须写入 unopened_paths。
- regression_check: DDS/FIR 输出中必须能看见 format/width 与 AXIS/config/reload channel 的分离。
