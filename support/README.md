# Pyro Support Tools

Scripts for flashing, testing, and managing the Pyro flight computers (MK1A,
MK1B, MK1B-8MB, MK1C).

Each board is a point-to-point USB network at `192.168.<n>.1`, the third octet
the last byte of its MAC, which comes from its flash chip's unique ID (DD-099);
`register_board.py` lists them. No address is fixed, so no script assumes one:
`install.py` and `update_from_release.py` take the one board attached unless
`--host` names another, and `pyro.local` finds one board.

A write the board refuses while it prepares its flash for the pad (503,
WEB-API-21) is sent again: `pyro_http.py`'s `post()` and the bench checks send it once `/api/fs`
reports the cleanup done, and `upload_www.sh` sends it each second for up to
two minutes.

`flash_picotool.sh`, `install.py` and `test_network.py` run the picotool on
`PATH`, or else the newest under `~/.pico-sdk/picotool/`, where the Pico VS
Code extension installs it. Windows needs a driver for picotool: see
[Windows](#windows).

## Scripts

| Script | Purpose |
|--------|---------|
| `test_network.py` | Comprehensive network/API test suite with TUI |
| `http_stream_check.py` | The HTTP server over raw sockets: requests split byte by byte, bodies in later writes, coalesced requests, odd-chunk uploads round-tripped, parallel fetches past a stalled connection (rewrites /www/app.js and index.html with the local copies) |
| `api_check.py` | Bench check of every HTTP route, a stored configuration that waits for the next start, the board's limits, silence on USB, test mode, a file deleted, /api/fs listing a file uploaded at its size, a scan of every sector, and a write refused while the cleanup erases (erases the flight log; about 15 s in test mode) |
| `failed_write_check.py` | An upload past the board's room, refused part-way and let go without a restart: its part file gone, a write of its name refused while the cleanup erases, the cleanup done at five sectors a second or more on USB, its name taken again, and no sensor fault latched by the readings beside the writes and erases (WEB-API-18, WEB-API-21, SNS-PRES-14, USB-10) |
| `pressure_trace.py` | Every pressure conversion a board makes, judged for the faults a sample rate hides (DD-063) |
| `import_telemetrum_v1.py` | A TeleMetrum v1.0 (AltOS 0.6) `.eeprom` dump into an AltOS CSV laid out as `test_data/altos/` is, its 16-bit tick unwrapped (`test_data/psas/`) |
| `import_psas_2005.py` | PSAS LV2's 2005 pressure and IMU spreadsheets into the same layout (`test_data/psas/`) |
| `import_raven_teensy.py` | A Featherweight Raven `.csv` export or an HMC Teensy logger `.TXT` into a plain table the Flight Data Explorer reads (`test_data/hmc/`) |
| `noise_baseline.py` | A still board's pressure noise and pad speed noise, from `/api/status` |
| `pressure_disturbance.py` | Whether a board's own buzzer or flash writes disturb its pressure sensor: every conversion through rest, beeps, rest and config saves (DD-106) |
| `compensation_range.py` | Both sensors' compensation, integer for integer as the firmware does it, over every ADC code and past the rated ranges (`docs/pressure_collector.md`) |
| `collect_board_data.py` | Everything a board reports and holds, into one zip file to e-mail: status, settings, every flight and boot log, ten seconds of pressure readings. Reads only; one file, no dependencies |
| `register_board.py` | Record the attached boards in `boards/BOARD_REGISTRY.json` and report subnet collisions |
| `bench_flight.py` | Fly a profile on a board through its flight software, channels mocked, with a canopy that fails if asked (DD-078, SIM-04) |
| `hr_log.py` | Decode a high-rate log from the SD card into CSV (DD-077) |
| `prove_core0.py` | Prove from the linked ELF that no flight-critical root can reach a wait core1 can hold |
| `prove_flight_ram.py` | Prove from the linked ELF that the flight path, from the first period airborne to landing, fetches and reads nothing from flash (`--strict`); `--list` its functions, `--why FN` how it reaches one, `--emit` the sections that place it [FLT-RT-02] |
| `flight_ram_link.py` | The firmware's link: links once, finds the flight path, links again with it renamed into RAM (CMake's RULE_LAUNCH_LINK) [FLT-RT-02] |
| `trace_check.py` | Check the requirements, decisions, traceability and living documents against each other and the code |
| `trace_matrix.py` | Write `TRACEABILITY.md` from the tests' own citations and `trace_notes.tsv` |
| `structure_check.py` | Check the requirements that are properties of the source |
| `wait_check.py` | Fail if any source in `src/` or `boards/` sleeps or busy-waits (DD-053) |
| `flash_picotool.sh` | Flash bootloader + app via picotool |
| `upload_fw.sh` | OTA firmware update via HTTP |
| `upload_www.sh` | Upload web files to device |
| `install.py` | Interactive installer: BOOTSEL, picotool or OTA, then the web files |
| `update_from_release.py` | Update firmware from GitHub releases |
| `pyro_http.py` | The scripts' shared board access: discovery, picotool, and a POST with `X-Pyro: 1` that waits out the cleanup |
| `version.py` | The version number rules CI and the release job apply (`--selftest`, `--check`, `--next`, `--release`) |

## Test Suite (test_network.py)

### Quick Start

```bash
# Interactive mode — guided setup
python3 support/test_network.py

# Direct mode
python3 support/test_network.py 192.168.<n>.1

# Full test suite, don't stop on failure
python3 support/test_network.py --all 192.168.<n>.1
```

With options and no host it tests `pyro.local`.

### Features

- **Live TUI** — split screen with test checklist (left) and UART log (right)
- **Color coded** — current test bold, passed green, failed red, pending grey
- **UART monitoring** — live serial output via pyserial
- **Timestamped logging** — complete timeline of commands, responses, and UART
- **Pre-test diagnostics** — mDNS, ping, interfaces, DNS-SD logged automatically
- **Log analyzer** — diagnose failures from a log file without device access
- **Interactive mode** — guided setup for new users, shows repeat command
- **picotool integration** — reset device before testing

### Options

```
  --all           Run all tests even if one fails (default: stop on first failure)
  --uart PORT     Monitor UART during tests (e.g. /dev/tty.usbmodem201202)
  --reset         Reset device via picotool before testing
  --repeat N      Repeat test suite N times (stress testing)
  --plain         Plain text output (no TUI, for CI/scripts)
  --log FILE      Write timestamped diagnostic log
  --analyze FILE  Analyze a previous log file
```

### Test Coverage

| Section | Tests |
|---------|-------|
| Connectivity | ping |
| HTTP API | status JSON, config INI, same-origin headers |
| File Serving | index.html, app.js, style.css with size validation |
| File Consistency | 5x repeated downloads, size comparison |
| Error Handling | 404 response |
| Parallel Connections | 6 simultaneous status + 6 mixed requests |
| Sequential Requests | 20 status + 10 file downloads |
| mDNS/DNS-SD | _pyro._tcp service discovery (macOS `dns-sd`) |
| picotool | reboots the board through the vendor reset interface |

### UART Monitoring

Requires [pyserial](https://pypi.org/project/pyserial/):

```bash
pip install pyserial
```

If the port is busy (e.g. open in another terminal), the test continues without UART and shows a clear error message.

### Log Analysis

After a test run with `--log`, analyze the results:

```bash
python3 support/test_network.py --analyze pyro_test_20260305.log
```

The analyzer shows:
- System info (OS, Python version)
- Pre-test diagnostics (network state, mDNS, interfaces)
- Test results with pass/fail counts
- Failure context (±2 seconds of log entries around each failure)
- Auto-diagnosis of common issues (TCP PCB exhaustion, memory failures, mDNS problems)

### Remote Debugging

When a user reports a problem:

1. Ask them to run: `python3 support/test_network.py --all --uart /dev/tty.usbmodem* --log test.log`
2. Have them send the `.log` file
3. Analyze with: `python3 support/test_network.py --analyze test.log`

The log contains everything needed for diagnosis without device access.

## Collecting a board's data

For a board that misbehaves somewhere else: its operator runs one program
and e-mails one file.

```bash
python3 support/collect_board_data.py
python3 support/collect_board_data.py --note "three beeps, pause, repeating, on a charger"
python3 support/collect_board_data.py --host 192.168.<n>.1 --out board.zip
```

On Windows, `py collect_board_data.py`. The script is one file with no
dependency but Python 3.8 or later, so it can be sent by itself; it is also
in a release's `pyro-support.zip`.

It finds every attached board from the computer's own interfaces, as
`register_board.py` does, and `--host` names one where that fails (the
address is in the browser when the board's page is open). It sends only GET
requests: nothing on the board is changed, erased or restarted.

**Run it before removing the board's power** when the question is what the
board is doing now. The state, the fault list and the announcement are lost
at a restart; the logs are not.

It writes `pyro_data_<date>_<time>.zip` in the current directory, with a
folder for each board named by its serial number:

| Entry | Holds |
|---|---|
| `status_1.json` .. `status_3.json`, `status_end.json` | `/api/status` three times, 3 s apart, and once at the end: the state, the faults, the announcement and every counter |
| `config.txt`, `pins.txt`, `pins_caps.json`, `beeps.txt`, `limits.json` | the settings, the ground test switch's wiring among them |
| `fs.json`, `log_space.json`, `net.json`, `lua_console.json`, `sim.json` | the file list and the store's state, the network, the script's console |
| `files/` | every file on the board but the web pages: each `flight_NNNN.bin`, `boot_log.txt` and `boot_log.1.txt` with every start-up and its cause (FLT-LOG-14), the settings files |
| `flight.csv` | the newest flight as `/api/flight.csv` gives it |
| `pressure_trace/` | about 10 s of `/api/pressure/trace`, in the parts it was polled in |
| `manifest.json` | what was fetched, and what was not with the board's reason |

`sd.json` and `hr.json` are fetched too and are listed as not available on a
board without a card. In flight the log holds the filesystem, so the files
are refused (423) and the manifest says so. Older flights come only as the
binary logs; the newest is in CSV as well.

## Bench Checks

Each capture takes the board's address. `api_check.py`, `http_stream_check.py`,
`failed_write_check.py` and `noise_baseline.py` want the board in PAD_IDLE.

```bash
python3 support/api_check.py <board-ip>           # every route; erases the flight log
python3 support/http_stream_check.py <board-ip>   # the server as a byte stream
python3 support/failed_write_check.py <board-ip>  # an upload past the room, and the cleanup after it
python3 support/noise_baseline.py <board-ip> [seconds]
python3 support/pressure_trace.py <board-ip> [seconds [save.json]]
python3 support/pressure_trace.py --analyze save.json...
python3 support/pressure_trace.py --selftest      # the judge, on made-up traces
```

`api_check.py` restores the stored pyro settings it changes before it exits. A saved change takes effect only at the next start (CFG-10), so the running board is not altered.
`http_stream_check.py` turns test mode on and off.

`noise_baseline.py` polls for 60 s by default and reports the RMS of `raw_pa`
about a straight-line fit, so weather drift is not counted, and of
`pad_speed_cms`, the speed the launch detector reads. The host tests fly at 1.2 Pa and at 9 Pa,
the noisiest bench board's figure (`test/board_harness.h`). Nobody may touch the board while it runs.

`pressure_trace.py` polls `/api/pressure/trace` for 60 s by default and
reports per board: the rate and the spread of the intervals, repeated codes
against the count chance gives, rejects and missed slots, conversions a flash
operation ran beside (DD-106, counted, not a fault), the lag from the driver's
stamp to the loop, and the noise. A record lost to the ring fails the capture,
not the sensor.

`test/web/hw_ui_check.js <board-ip>` runs the web UI's read-only checks on a
board.

### A flight on the bench

```bash
python3 support/bench_flight.py <board-ip>                       # 3 km, the board's defaults
python3 support/bench_flight.py <board-ip> --apogee 30000 --boost 4
python3 support/bench_flight.py <board-ip> --host-log f.bin     # the log to the host, nothing to the flash (USB-09)
python3 support/bench_flight.py <board-ip> --fail drogue          # that canopy never opens
python3 support/hr_log.py --fetch <board-ip> hr0001              # the high-rate log after it
```

`bench_flight.py` turns test mode on, starts the profile (`POST
/api/sim/flight`), and follows `/api/sim` and `/api/status` until the board
lands. MK1A, MK1B, MK1B-8MB and MK1C carry the profile. It fails a flight whose pyro 1 is not within 4 s of the profile's
apogee, whose pyro 2 did not fire, during which the loop overran or a flash
operation was refused, or whose log misses a reading: a step between sample
rows wider than 1.5 times the median (FLT-LOG-07, SNS-PRES-14). From the start
every fire on the board is mocked until it reboots, and the board must be
rebooted to fly again. `/api/sim` also reports the newest pressure estimate
and the estimator flying, for a flight that goes wrong.

The profile's descent starts from rest at apogee and gathers speed under
gravity toward each rate. `--fail drogue`, `--fail main` or `--fail both`
flies a canopy that never opens (SIM-04): the rocket falls toward
`--ballistic` m/s (80 by default) where that canopy would have held it. With
a re-fire or emergency speed set in the stored configuration, the script
also requires that a channel fired more than once.

## Board Registry

```bash
python3 support/register_board.py              # discover, record, report
python3 support/register_board.py --dry-run    # report without writing
python3 support/register_board.py --host ADDR  # probe this address instead of discovering
```

Discovery reads the host's own interfaces: a board hands the host
`192.168.<n>.2`, so each such address is a board at `192.168.<n>.1`. The
registry is a record, not an allocator; deleting it loses nothing that running
this again with the boards attached does not rebuild. Two boards on one octet
cannot share a host: POST 12 hex digits to `/api/serial` on one of them and
reboot it. A record is keyed by the flash chip's whole unique ID
(`flash_uid`, DD-098), so a reworked board, with a new chip, is a new record;
firmware that does not report it is keyed by `hw_id` and MAC. `hw_id` is the
SDK's first 8 bytes of that ID, which two MK1Cs share; their whole IDs differ.

## Static Checks (CI)

```bash
python3 support/prove_core0.py --core1 lua_task build/pyro_fw_mk1b.elf
python3 support/prove_flight_ram.py --strict build/pyro_fw_mk1b.elf
python3 support/trace_check.py [--counts]
python3 support/trace_matrix.py --check
python3 support/structure_check.py
python3 support/wait_check.py
```

`prove_core0.py` rebuilds the call graph from `arm-none-eabi-objdump` (on
`PATH` or under `~/.pico-sdk/toolchain/`) and exits 1 if a flight-critical root
reaches an unbounded wait, or, with `--core1`, if core1's entry acquires
anything. `--root` adds a root. It follows an indirect call only through a
table whose symbol ends in `_vt`. A pass means no root calls such a wait: spin
lock acquires are inlined, so they are reported by address, never failed. CI
runs it on every board's ELF but the reference template's.

`prove_flight_ram.py` follows the flight path from its roots through the
linked ELF and its link map, and with `--strict` exits 1 if anything on it
fetches or reads from flash (FLT-RT-02). The link that places the path in
RAM is `flight_ram_link.py`'s. CI runs it on every board's ELF.

`trace_check.py` holds every requirement ID the code, tests and living
documents cite to `REQUIREMENTS.md`, every DD to `DECISIONS.md`, every live
requirement to a row in `TRACEABILITY.md`, and every test a row names to the
code. A function a living document names in backticks with its parentheses,
in this file too, must exist in the tree.

`trace_matrix.py` writes `TRACEABILITY.md`: a requirement is verified by a
test named for it or citing it, a suite whose header says `Verifies [...]`, a
Playwright file or a hardware script that cites it, a rule of
`structure_check.py`, or a line of `trace_notes.tsv`. `--check` fails when
the file is out of date.

`structure_check.py` reads the source for the requirements that are
properties of it: no platform code in the flight software (HAL-01, HAL-02),
no receive path on the telemetry port (TEL-12), no reload of the
configuration (CFG-10), no test-only construct (CODE-09), no wait on or call
into the script (SYS-LUA-02), no fire from the script interface
(LUA-ISO-03), no sensor reset from the flight software (SNS-REC-01), no
refused fire (PYR-FIRE-01), the flight task's 10 ms period (FLT-RT-04), no
clamped altitude (SNS-ALT-01), and each board's declarations (BRD-01).

`wait_check.py` fails on any call in `src/` or `boards/` to the SDK's sleeps,
busy-waits, blocking DMA and PIO waits, or blocking I2C transfers; its
per-file allowance is empty. Bounded waits on a bus or a hardware handshake
are outside it.

## Flashing

### Via picotool (recommended)

```bash
./support/flash_picotool.sh [build_dir]
```

Loads the bootloader and the first `pyro_fw_mk1*.uf2` in `build_dir` (default
`build`). A running board that reports another board than the image's
(`board_id` on `/api/status`) is refused. A board already in BOOTSEL is
loaded as it is; one running firmware with the vendor reset interface is
forced into BOOTSEL first. One board at a time: with several running,
picotool cannot tell which to force. It reboots the
board and waits up to 15 s for a board link that was not up before the reboot
to answer a ping.

### Via OTA

```bash
./support/upload_fw.sh [path_to_bin] [host]
```

Uploads `build/pyro_fw_c_fota_image.bin` (by default) to `http://pyro.local/api/ota`,
the A/B bootloader's download slot, with the `X-Pyro: 1` header the board asks
of a POST (WEB-API-07). Device reboots automatically. The image name does not
carry the board: send each board its own build's. An image for another board
refuses to arm or fire and declines to commit, so the bootloader puts the
previous one back (DD-081).

### Via BOOTSEL (first time only)

On a board with a BOOTSEL button; MK1A has none (see
[A board without a BOOTSEL button](#a-board-without-a-bootsel-button)).

1. Hold BOOTSEL, plug in USB
2. Copy `build/_deps/pico_fota_bootloader-build/pico_fota_bootloader.uf2`
3. Hold BOOTSEL again
4. Copy `build/pyro_fw_<board>.uf2`

### Installer

```bash
python3 support/install.py
```

Run from a checkout, or from a release's `pyro-support.zip` with the board's
images beside it. The board is the one the device reports on `/api/status`
(`--host`, default the one attached); with no device answering, `--board` names
it, and a `--board` that disagrees with the device is refused. With a board
answering it offers OTA with the web files, the web files alone, or a full
picotool flash; without one, a BOOTSEL copy or picotool. It takes the newest
`fw_<board>.uf2`, `fw_<board>_fota.bin` and `fw_<board>_bootloader.uf2`
anywhere under the directory above `support/`, or else a local build's
`pyro_fw_<board>.uf2` and the `pyro_fw_c_fota_image.bin` beside it. It exits
non-zero when anything did not install.

### Windows

The board is an RNDIS network adapter on Windows (`src/usb_descriptors.c`).
`ipconfig` shows this host's side of it as `192.168.N.2`; the board is
`192.168.N.1`.

`install.py` is the installer on Windows, with Python 3 from python.org:

```bat
py support\install.py [--host 192.168.N.1] [--board mk1c]
```

It finds the board from `ipconfig`, the BOOTSEL drive by its `INFO_UF2.TXT`,
and picotool on `PATH` or as `picotool.exe` under
`%USERPROFILE%\.pico-sdk\picotool\`. `update_from_release.py` runs as it
is. `collect_board_data.py` runs as it is too.
`flash_picotool.sh`, `upload_fw.sh` and `upload_www.sh` run under Git
Bash (Git for Windows). `test_network.py` does not run on Windows: it needs
curses, `dns-sd` and the Unix `ping`.

picotool reaches two USB interfaces that Windows gives no driver of its own.
Install WinUSB on each once, with [Zadig](https://zadig.akeo.ie/) (Options >
List All Devices):

| Interface | Board state | Without it |
|---|---|---|
| `RP2 Boot (Interface 1)` | in BOOTSEL | picotool cannot load images |
| the board's `Reset` interface, `(Interface 2)` | running firmware | picotool cannot force BOOTSEL; hold BOOTSEL while plugging in, as the installer asks |

Leave interfaces 0 and 1 of the running board alone: they are the network
adapter.

### A board without a BOOTSEL button

MK1A has no BOOTSEL button. It reaches BOOTSEL four ways:

1. picotool through the running firmware's reset interface:
   `picotool reboot -u -f --vid 0x2E8A --pid 0x4002`. Every pyro_fw image
   carries it, another board's image included.
2. The bootloader starts BOOTSEL itself when the application slot is empty.
3. The RP2040's boot ROM starts BOOTSEL when the flash holds no boot code.
4. The flash's chip select (QSPI_SS: U2 pin 1, or the nBOOTSEL end of R15)
   held to ground while power comes up, as a button would. This is bench
   work with a probe. SWCLK and SWDIO are the other way in; MK1A brings
   neither out to a connector.

So on MK1A:

- **The application goes by OTA.** The bootloader swaps the new image in at
  the next start and swaps the old one back unless the new one commits, so
  an image that dies before USB comes up is undone by a power cycle. An
  image loaded by picotool has no way back but 1 to 4.
- **Power stays on for 3 minutes after an OTA.** The swap copies the image a
  sector at a time, up to about 2 minutes on MK1A; power lost in it leaves
  neither image whole. USB powers MK1A (VBUS through D2 to its regulator),
  as does VSW.
- **picotool loads only an image known to start**: a release's, or a build
  already running on another board. `flash_picotool.sh` and `install.py`
  load with verification and reboot only after both images verify; a failed
  load leaves the board in BOOTSEL to be loaded again. Keep it powered.

When the board does not come back:

| Seen | Do |
|---|---|
| `Pyro MK1A` (2E8A:4002) on USB, no network | force BOOTSEL (1) and load both images |
| on USB for seconds at each start | run the forced reboot in a loop until it catches; with several boards name this one with `--bus` and `--address`, read just before each try (macOS `ioreg -p IOUSB -l -w0`, bus = locationID >> 24; Linux `lsusb -d 2e8a:4002`) |
| `picotool reboot -u -f` does not return | stop it after 20 s and run `picotool info`: a board in BOOTSEL takes the loads |
| `picotool reboot` from BOOTSEL left it in BOOTSEL | load both images again and reboot again |
| nothing on USB after an OTA | wait 3 minutes, then remove all power once: an image that never committed is swapped back |
| nothing on USB after a picotool load | 4, by hand |
| an application loaded by picotool reports another version | an OTA that never committed left a rollback pending, and the bootloader ran it: load the application again |
| Windows, picotool finds no board | the reset interface needs WinUSB first (see [Windows](#windows)); in BOOTSEL the RPI-RP2 drive takes the `.uf2` files by copy with no driver |

## Web Files

```bash
./support/upload_www.sh [host]
```

Uploads `www/` directory contents to the device's filesystem, one
`POST /www/<name>` each (default host `pyro.local`), then `VERSION` as
`/www/version.txt`, which the page shows as the web files' version. The
installer uploads the same files.

## Self-Update from GitHub Releases

```bash
# Check if update is available
python3 support/update_from_release.py --check

# Update to latest release
python3 support/update_from_release.py

# Update to specific version
python3 support/update_from_release.py --version 2.0.0

# Force update even if same version
python3 support/update_from_release.py --force
```

`--host` names the board (default the one attached; with several, it must),
and `--beta` includes prereleases.

The tool:
1. Queries the device's current version **and board** via `/api/status`
2. Checks GitHub releases API for the latest (or specified) version
3. Downloads `fw_<board>_fota.bin` from the release -- the image for
   the board the device reported, since the boards do not take each other's
   firmware (mk1b is a 2 MB part, mk1b_8mb 8 MB, mk1a and mk1c 16 MB). If the device
   does not report a board, pass `--board`. A release with no image for the
   board is tried for an unqualified `pyro_fw_c_fota_image.bin`, the one
   image of releases up to v2.2.0.
4. Pushes it to the device via `/api/ota`
5. Waits for reboot and verifies the new version

A release carries `fw_<board>.uf2`, `fw_<board>_fota.bin` and
`fw_<board>_bootloader.uf2` for MK1A, MK1B, MK1B-8MB and MK1C
(`.github/workflows/release.yml`).
Configure the GitHub repo by editing `REPO` at the top of the script.
