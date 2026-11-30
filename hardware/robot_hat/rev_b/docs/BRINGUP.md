# Bring-up and integration

[Hardware overview](../README.md) · [Pinout](PINOUT.md) · [Validation](../validation/VALIDATION.md)

These are planned validation steps, not a record of completed tests. Add measured results, instrument setup, firmware version, and board serial number to the validation record as each stage is completed.

## 1. Board and assembly inspection

Compare the received boards with the assembly drawing and approved supplier preview. Inspect IC pin 1, USB-C joints, connector keys, inductor orientation where applicable, polarized capacitors, and the underside Pi socket. Check the camera/PCIe openings, mounting-hole alignment, and clearance to the cooler with the assembly unpowered.

Measure resistance between each power rail and ground before applying power. Account for capacitor charging and normal low-resistance paths; continuity beeps alone are not a diagnosis. Check that local 3.3 V and Pi 3.3 V are not directly shorted.

## 2. Standalone power stage

Start with the Pi, speaker, OLED modules, and servo signal harness disconnected. Use a current-limited bench supply within the battery-input range. Measure input current, regulator output, local logic supply, startup overshoot, and output-enable default state.

Exercise the 5 V output with an electronic load before attaching the Pi. Record the minimum input voltage, load current, rail voltage at the header, ripple with a short probe ground, and temperatures after reaching thermal equilibrium. Include representative load steps and repeat with the intended cooler and enclosure airflow. Do not infer continuous current capability from the regulator's headline rating.

Verify reverse-current blocking using controlled bench sources, including the case where the Pi-side 5 V rail is present and battery input is absent. Do not connect two unrestricted supplies merely to see what happens. The final simultaneous-source test must follow the implemented power-path design.

## 3. MCU and PWM controllers

Bring up the MCU through SWD or its documented USB boot path. The service USB connection requires the board to be powered; USB VBUS is not the board's main supply.

Before connecting any servo signals, verify both PCA9685 OE pins remain HIGH, keeping PWM outputs disabled, during reset, blank flash, firmware startup, and a deliberate MCU watchdog reset. Check both I²C buses independently, configure the selected PWM periods, and measure all 17 signal outputs with an oscilloscope or logic analyser.

Exercise communication loss, malformed packets, a stalled I²C bus, and a command-source change. PCA9685 continues generating its last programmed waveform unless firmware or the hardware enable path changes its behavior. Disabling its output does not disconnect the servo's power, and a powered hobby servo's loss-of-signal response depends on its model. See the [PCA9685 datasheet](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf).

## 4. Pi interfaces and power states

Connect the Pi using the correct header orientation and standoffs. Confirm UART communication, both OLED chip selects, the IMU's interrupt/reset/wake behavior, and audio clocks one interface at a time. Confirm the Pi 5 device-tree settings match [Pinout](PINOUT.md); software configuration is not proven by the physical pin mapping.

Test Pi startup, shutdown, standby, reboot, battery removal, and host USB attachment in the power combinations supported by the circuit. Measure Pi-facing signal voltages when Pi 3.3 V is off. Record any unexpected back-powering or boot-loop behavior and resolve it before robot installation. Raspberry Pi defines standby and supply requirements in the [HAT+ specification](https://datasheets.raspberrypi.com/hat/hat-plus-specification.pdf).

## 5. Battery monitoring

Check the external shunt's wiring before connecting the sense cable. Compare the INA229's bus voltage and current with calibrated external measurements at several known loads. Program calibration using the actual shunt resistance and current range, verify current polarity, and confirm that all three power branches pass through the shunt.

Check charge and energy accumulation against a timed load test. The INA229 provides electrical measurements; state of charge still requires a software model and capacity calibration. This board does not replace a battery protection or balancing system. [INA229 documentation](https://www.ti.com/product/INA229)

## 6. Loaded harness and IMU test

Connect one unloaded servo first, using conservative calibrated pulse limits. Verify its physical identity and direction against the connector table. Add the remaining servos only after the mapping is confirmed.

Record the signal at the far end of each PWM harness while multiple loaded servos move. Simultaneously observe battery voltage, Pi 5 V, local 3.3 V, UART errors, and IMU data. This tests the real shared-ground return path omitted from the PWM connector, not just the board on a quiet bench.

For the IMU, compare stationary noise, bias, and reported orientation with motors disabled, holding position, and moving. Repeat with speaker playback and high Pi load. Separate electrical disturbances from actual chassis vibration and magnetometer interference. Record the sensor's body-frame orientation, lever arm, selected report type, sample interval, and calibration state.

## 7. Robot installation

Install the board using the measured clearance envelope and secure the harness against connector strain. Confirm camera and PCIe cable access after the upper cover is installed. Import the actual robot's joint limits, directions, offsets, and neutral pose; the new PCB channel order is not evidence that old calibration constants are valid.

Begin with the robot supported so that a startup pulse or communication fault cannot produce an uncontrolled fall. Verify each joint, then the assembled stance, before running coordinated motion. Record the exact firmware, Pi image, configuration, and harness revision used for the successful test.
