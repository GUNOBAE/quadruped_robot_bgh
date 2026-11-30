# Third-party design material

The RP2354A power/clock reference geometry and six associated footprints derive from Raspberry Pi’s RP2350A Minimal R4-S1 design. The original MIT notice is retained in [RaspberryPi-MIT.txt](RaspberryPi-MIT.txt). The exact source and revision are recorded in `source/core_layout.json` and the hardware sources document.

KiCad stock symbols and footprints are used under the KiCad library licence, CC BY-SA 4.0 with its electronic-design exception. The bundled header footprint is adapted from the KiCad pin-socket footprint; its body, courtyard, and drill dimensions were adjusted for PRT-16764, and the unverified generic 3D model was removed. The mounting-hole footprint is adapted for the stated spacer and copper envelopes. The distribution licence and exception are preserved in [KiCad-libraries.txt](KiCad-libraries.txt).

The firmware’s copied Pico SDK CMake import helper retains its original notice; the SDK licence is in [firmware/third_party](../firmware/third_party/pico_sdk_LICENSE.txt). External datasheets are referenced by URL, not redistributed here. These third-party notices do not assign a new blanket licence to the pre-existing robot repository.
