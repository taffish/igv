# Integrative Genomics Viewer

IGV displays genomic tracks alongside a local reference and includes IGVTools for sorting and indexing data.

Integrative Genomics Viewer is developed by the [Integrative Genomics Viewer project](https://igv.org/doc/desktop/). [TAFFISH](https://taffish.com) maintains this package and its container images.

> If you find TAFFISH useful in your research, please [cite our paper](https://doi.org/10.1093/bioinformatics/btag825).

**TAFFISH Tool** · `igv` · `3.0.0-r1`

📖 **Usage guide** — See how to install and use this version on [TAFFISH Hub](https://taffish.github.io/en/apps/igv/3.0.0-r1/).\
📦 **Container images** — Available on [Docker Hub](https://hub.docker.com/r/taffish/igv) and [GHCR](https://github.com/taffish/igv/pkgs/container/igv).

**[Installation](#installation) · [Data and Databases](#data-and-databases) · [Quick Start](#quick-start) · [Usage](#usage) · [Graphical Interface](#graphical-interface) · [Inputs and Outputs](#inputs-and-outputs) · [Citation](#license-and-citation)**

## What's Included

**IGV Desktop 3.0.0** includes a genome browser and IGVTools. Put the selected name after the TAFFISH launcher.

- **Desktop** uses `igv`, `igvtools_gui` or `igvtools_gui_hidpi` on an X display.
- **Browser access** uses `igv-gui` for IGV or `igv-gui --tools` for IGVTools. Keep the session on localhost. It defaults to HTTP without a password.
- **File processing** uses `igvtools`. Use fresh output and temporary paths. Some operations can erase files even on a successful exit.
- **References** can be supplied locally or downloaded separately with `igv-resources` after explicit network approval.

## Installation

New to TAFFISH? [Install TAFFISH](https://github.com/taffish/taffish-docs/blob/main/en/quick-start.en.md#install-taffish) and prepare a supported container backend first.

Container platforms: `linux/amd64`, `linux/arm64`.

```sh
taf update
taf install igv 3.0.0-r1
```

## Data and Databases

<details>
<summary>Shared reference resources</summary>

A hosted genome is independently reusable; its catalog is not itself the sequence.
`igv-resources` accepts exact fixed recipes and never selects a reference for the
user. `catalog` lists the bundled reviewed recipe(s). The initial sacCer3 recipe
contains only GCF_000146045.2 sequence and chromosome sizes (3,558,746 download
bytes), not annotations, optional hubs or the entire IGV catalog.

```sh
taf-igv igv-resources catalog
mkdir -p "$HOME/.local/share/taffish/resources/igv"
```

Choose exactly one writable setup binding and backend (ordinary personal install):

```sh
export TAFFISH_CONTAINER_BACKEND=docker
export TAFFISH_DOCKER_RUN_ARGS="-v $HOME/.local/share/taffish/resources/igv:/resources:rw"

# Or:
export TAFFISH_CONTAINER_BACKEND=podman
export TAFFISH_PODMAN_RUN_ARGS="-v $HOME/.local/share/taffish/resources/igv:/resources:rw"

# Or, on Linux:
export TAFFISH_CONTAINER_BACKEND=apptainer
export TAFFISH_APPTAINER_RUN_ARGS="--bind $HOME/.local/share/taffish/resources/igv:/resources:rw"

TAFFISH_IGV_RESOURCE_AUTO_MOUNT=0 taf-igv igv-resources install --genome sacCer3 --resource-root /resources --rights-reviewed --dry-run
TAFFISH_IGV_RESOURCE_AUTO_MOUNT=0 taf-igv igv-resources install --genome sacCer3 --resource-root /resources --rights-reviewed --allow-network
unset TAFFISH_DOCKER_RUN_ARGS TAFFISH_PODMAN_RUN_ARGS TAFFISH_APPTAINER_RUN_ARGS
```

A dry-run reports exact ID/version, HTTPS sources, sizes, SHA256, license notice and
free-space reserve without changing files or connecting. Installation needs either
`--allow-network` or an offline `--source-dir` containing those exact named files.
Use the same port setup as Quick start, then:

```sh
taf-igv igv-gui --resource sacCer3--GCF_000146045.2-sequence-20261122
```

Discovery order is `TAFFISH_IGV_RESOURCE_PATH`, then
`~/.local/share/taffish/resources/igv`,
`/usr/local/share/taffish/resources/igv`, and
`/opt/taffish/resources/igv`. The selected root is mounted read-only at
`/igv-resources`; every visible installed member is fully verified by the launcher
and helper. A corrupt higher-priority root stops startup.
`TAFFISH_IGV_RESOURCE_AUTO_MOUNT=0` disables discovery. Valid root symlinks resolve
to their physical target; dangling links fail. Auto-mount paths reject whitespace,
commas, colons and glob characters. Use an explicit backend bind for those paths
and `--genome /igv-resources/ID--VERSION/genome.json` or `--resource ID--VERSION`.
For a source directory with spaces, disable automatic mounting and use a
manual read-only bind. Keep the backend's port mapping for browser use.

```sh
export TAFFISH_IGV_RESOURCE_AUTO_MOUNT=0
# Choose the setting for the selected backend.
export TAFFISH_DOCKER_RUN_ARGS="-v '/path/shared lib':/igv-resources:ro"
export TAFFISH_PODMAN_RUN_ARGS="-v '/path/shared lib':/igv-resources:ro"
export TAFFISH_APPTAINER_RUN_ARGS="--bind '/path/shared lib':/igv-resources:ro"
taf-igv igv-resources list --resource-root /igv-resources
```

For characters reserved by the engine, use a simple directory name.
 Explicit `--resource` verifies the complete library even without
auto-discovery. Project-generated references may instead be mounted anywhere and
selected explicitly; they are not falsely labelled as a global database.

For site installation, the administrator creates and owns one 0755 root, for
example `/usr/local/share/taffish/resources/igv`, then runs the same explicit setup
with that host path as the writable binding. For Docker the installer can map its
UID/GID with `--user UID:GID`; rootless Podman can use `--userns keep-id`.
For Apptainer the installer is the invoking Linux user. No helper invokes sudo
or changes directory ownership. Ordinary users only need traverse/read access;
they run the read-only discovery or manual bind without network or administrator
privileges. Published member directories/files are 0755/0644; private download
cache/staging is 0700 and the persistent flock inode is 0600.

Keep one writer in one installation environment per library. The nonblocking
file lock works within the same lock domain. On macOS the host and Docker and
Podman VMs may each accept a lock on the same shared file. Serialize all
cross-environment writes externally. Mount the library read-only for readers.

Installation supports resumable bounded-retry HTTPS
downloads, SHA/size checks, per-file free-space checks and same-filesystem
no-replace atomic promotion. Allow roughly twice the download size plus a default
1 GiB reserve (`--reserve-gb`). A complete same-recipe member is an idempotent
skip. Bad cache, conflicting identity, unexpected files, hardlinks or unsafe
permissions fail closed. Zero-byte partials can resume. INT/TERM retain old
members and reusable private partials; only files owned by the interrupted
transaction are eligible for cleanup. SIGKILL may leave a private staging
directory; it is never treated as installed or automatically deleted. The lock
file is deliberately retained so waiters cannot acquire different lock inodes.
There is no destructive `--force`: inspect/quarantine a specific broken member
while no installer runs, then repeat installation. Use a new version for changed
source bytes.

Custom recipes can be pinned with `igv-resources pin --spec spec.json
--source-dir files --license-file rights.txt --rights-reviewed` (redirect JSON
output to a new file). The spec uses the bundled recipe's schema, ID, version,
source, genome definition and named HTTPS files; pin computes size/SHA from
reviewed local acquisition. Local genome URLs must name exactly the recipe files;
FASTA requires a prepared index. First-acquisition SHA is not an upstream-signed
authenticity guarantee. Review source and acquisition/site-sharing rights
separately; program MIT licensing does not license all genome/annotation data.

</details>

## Quick Start

Use Docker on a trusted host with port `5801` free. Start in the directory containing `reference.fa`, the sorted track `sorted.bed` and their respective indexes `reference.fa.fai` and `sorted.bed.idx`.

```sh
(
  export TAFFISH_CONTAINER_BACKEND=docker
  export TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:5801:5801 --network bridge"
  taf-igv-v3.0.0-r1 igv-gui --genome reference.fa -- sorted.bed
)
```

After `ready`, open the printed URL. Check the locus and track labels to confirm that both files loaded.

## Usage

Use `igvtools` to prepare local files and `igv-gui` to view them together.

<details>
<summary>View local files offline</summary>

Work in the directory containing your data. Supply your own local reference. Use indexed FASTA, 2bit, or a complete local genome JSON.
Generate a FASTA index once if necessary:

```sh
taf-igv igvtools index reference.fa
taf-igv igvtools sort input.bed sorted.bed
taf-igv igvtools index sorted.bed
```

Back up originals, use new output paths in existing writable directories and
avoid aliases, including hard links. **Never sort in place.** With IGVTools 3.0.0,
`sort` emptied the input with the same path or another hard link to the same file,
reported an exception, printed `Done` and returned 0. It also replaces ordinary
existing output files. Sort before indexing. Unsorted input to `index` can yield
only `Done` and 0, without an index. A missing output directory for `sort` or
`index --outputDir` can also give 0 with no result. Verify that the sorted file
and its readable sidecar were actually generated in this run.

Start one of the following backends.

```sh
TAFFISH_CONTAINER_BACKEND=docker \
TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:5801:5801 --network bridge" \
taf-igv igv-gui --genome reference.fa -- sorted.bed

TAFFISH_CONTAINER_BACKEND=podman \
TAFFISH_PODMAN_RUN_ARGS="-p 127.0.0.1:5801:5801" \
taf-igv igv-gui --genome reference.fa -- sorted.bed

# Apptainer uses the Linux host network; do not pass Docker -p.
TAFFISH_CONTAINER_BACKEND=apptainer \
taf-igv igv-gui --bind-address 127.0.0.1 --genome reference.fa -- sorted.bed
```

Open http://127.0.0.1:5801/vnc.html?autoconnect=1&resize=scale after the
`ready` message. This confirms the connection and main window. It cannot tell
you whether a file has finished loading. On a first offline launch, IGV 3 can
show **Error loading genome list** while consulting hosted catalogs. Click
**OK** or press **Enter**, then check the displayed locus and track labels.
Enabling network access is unnecessary for the local example. If a second
error appears or tracks are missing, see [local loading and recovery](#if-local-files-or-a-session-fail-to-load).
For a batch, check [what the script actually loaded](#a-local-batch-file)
even when all outputs exist.

#### Choosing the right file with `--outdir`

With `igv-gui --outdir views`, two directories matter. A file called
`reference.fa` in both can silently select the wrong reference.

| Relative path | Where to look |
| --- | --- |
| Outer `--genome`, `--log-dir` and `--state-dir` | The directory where you started `taf-igv`. |
| `-g` or `--genome` after `--` | Offline, the launcher checks the file in the starting directory and passes its absolute path to IGV. With `--allow-network`, this argument can reach IGV unchanged and resolve in `views`. The outer `--genome` still uses the starting directory. |
| Ordinary positional track, batch file and local paths like `./sorted.bed` in that script | IGV runs in `views`. Put the files there or use absolute paths visible inside the container. For batch outputs set the destination explicitly. |

If the reference exists only in `views`, a bare filename can fail the
offline check. If both copies exist, the one outside `views` can win.
Keep networking off. For the examples above, start in the data directory
and omit `--outdir`. Alternatively, use
`igv-gui --outdir views --genome views/reference.fa -- sorted.bed` with the
indexed reference and track in `views`. Check the reference path, axis
names and lengths in the opened view or saved session before exporting.

For remote use, first open an SSH tunnel from your workstation.

```sh
ssh -N -L 5801:127.0.0.1:5801 USER@HOST
```

Save your work and close the main window normally, or use foreground Ctrl-C
(130). TERM to the attached Docker or Podman client, or the dedicated Apptainer
session group, gives 143. A signal to the whole foreground group can hide stop
messages, especially on macOS. Hanging up the terminal can leave a session
running. Keep the terminal attached until shutdown. Automation should keep
reading both stdout and stderr. In macOS tests, pausing terminal reads could
leave the Podman client waiting even after the container exited. This also
happened with a plain text command. Check the exact container, listening
ports and local client before intervening. Avoid sending additional signals
while cleanup is in progress.

Normal window closure succeeds only when the supporting components are healthy.
Startup prints the URL and diagnostic directory before waiting. Readiness requires
the JVM, Xvfb, Openbox, x11vnc, HTTP bridge, an RFB handshake and the real main window.
A support failure remains an error even when the main window exits at the same time.

Use `--host-port 15801` with a Docker/Podman mapping
`-p 127.0.0.1:15801:5801`. For Apptainer change the listener too with
`--port 15801 --host-port 15801 --bind-address 127.0.0.1`.
Apptainer defaults to loopback. Give concurrent sessions distinct HTTP ports,
`--display :N` values and `--vnc-port N` values. Keep all VNC listeners private.
The packaged x11vnc can also use IPv6 loopback on port 5900. Publish only
the HTTP mapping shown above. Use identical host ports on both sides of SSH.

The 1440×900 virtual desktop holds a 1408×812 main window. noVNC scales the
desktop to smaller browser windows. Collapse its side panel if it covers text.
A saved Linux `UI_SCALE` changes the program itself. IGV requires a minimum
300×300 logical frame plus room for positioning. The default desktop cannot
accommodate 3× or 4×. Before announcing readiness, `igv-gui` checks that the
window fits, allowing for AWT rounding. **Check the right end of the toolbar
inside the window.** IGV can clip the zoom slider and buttons even when the
whole frame is visible and the File menu works.

| Saved UI scale | Desktop where controls were clipped | Tested setting that showed the right controls |
| --- | --- | --- |
| 2× | 1440×900 | `--geometry 1920x1440` |
| 3× | 1920×1440 | `--geometry 3840x2160` |
| 4× | 1920×1440, also with overlapping ruler numbers | `--geometry 3840x2160` |

The wider desktop separated interior ruler numbers at 3× and 4× in tests.
These sizes are examples. Check the controls, text and edges on your
display. Compare the locus field with the ruler and tracks. In one 2×
session the field initially read `chr1:1-0` while the ruler extended past
2,000. If the expected tracks are present but the field and ruler disagree,
enter the intended locus and check again before exporting.
Direct X11 users also need enough room for IGV itself. For browser
access you can start with fresh, unscaled state and use noVNC scaling.
Enlarging the browser cannot recover controls already clipped by IGV.

Use **File → Save PNG Image** for snapshots and **Sessions** for sessions.
Save to the mounted working directory. The file picker sees container paths.
Keep input files in place when reopening a saved session.

#### If local files or a session fail to load

Initial reference loading can stop even without a batch file. We saw this
once when reopening a valid session with
`taf-igv igv-gui --state-dir state --genome reference.fa -- fresh.json`.
In offline ARM64 Docker at 1440×900, normal scale and with empty state,
IGV showed **Unexpected error: null** after the catalog warning was
dismissed. The locus read `chr1:1-0` and the expected tracks were absent.
The log showed a `ConcurrentModificationException` in IGV's event handling
while loading the reference, before the startup task read the session
argument. The trigger is unknown. A fresh launch and direct IGV tests
opened the same session. The error alone does not show that the JSON is damaged.

**A missing file can also leave a partial session.** In a separate test,
the track was present in the working directory but missing at the absolute
path in the JSON. IGV reported a track error. When stopped, it could write
an exit autosave with the correct locus but without that track. Check every
layer before using an autosave. Keep the original session for recovery.

1. **Do not save an empty or incomplete view over your session.** Check the
   terminal, `app.log` (start `igv-gui` with `--log-dir logs` to keep it)
   and `igv0.log` in the state directory. Keep the original session, inputs,
   old outputs, logs and any earlier backups.
2. Stop the session and confirm all writers have stopped. Back up the full
   state directory, including hidden files, elsewhere and verify the copy.
   Check that the reference, tracks and indexes are readable **inside the
   container** at the paths in the session. Some paths are absolute.
   Copying just the JSON to a new directory may leave those paths out of reach.
3. Try verified copies in a new working directory with a new, private
   `--state-dir`. Keep the referenced paths accessible. Check the actual
   reference, track names and contents, locus and ruler before using the
   view. Save new work under fresh names. A retry can still fail.

</details>

<details>
<summary>Command line, batch files and other windows</summary>

| Command | Input and result |
| --- | --- |
| `igvtools sort` | Write a sorted copy of a tab-separated track to a new filename. |
| `igvtools index` | Add a neighboring index, such as `.idx` for sorted BED or `.fai` for FASTA. |
| `igvtools count` | Supply sorted input and a tab-separated chromosome name/length file ending in `.chrom.sizes`. Choose TDF, WIG or both files, or use `stdout` alone for WIG. |
| `igvtools toTDF` | Convert numeric values with an explicit local genome or sizes file. Check the resulting TDF. |
| `igvtools formatexp` | Format a numeric table such as GCT. It takes an input and an output, without a genome argument. |
| `igv-gui` | Open the main window in a browser or use `--tools` to open the fixed-size IGVTools dialog. |
| `igv`, `igvtools gui`, `igvtools_gui` | Supply an existing X display, its connection and permissions. `igvtools_gui_hidpi` uses the Java 2× scale option and needs room for the larger dialog. |

```sh
taf-igv igvtools count sorted.bed coverage.tdf reference.chrom.sizes
taf-igv igvtools toTDF values.wig values.tdf reference.chrom.sizes
taf-igv igvtools formatexp numbers.gct formatted.gct
taf-igv igv-gui --genome reference.fa -- -b commands.txt
taf-igv igv-gui --tools
taf-igv igv-gui --java-xmx 8g --genome reference.fa
```

Keep the same backend and port settings for each browser command. Symbolic
aliases that could trigger a download are rejected for offline `count`,
`toTDF` and its `tile` alias. Local CLI jobs can run with networking disabled.
IGVTools can return 0 for an empty invocation, an unknown option such as
`sort --unknown`, a missing value such as `sort -m` or an invalid number.
A missing index input, an unknown command, empty sizes for `count` or `toTDF`,
and nonexistent output parents for `count`, `toTDF` and `formatexp` returned 255
in tests. Check inputs, arguments and directories first. Read stdout and stderr,
then verify each new file and its contents. Offline `count` and `toTDF` can
report a severe URL mapping error even when the local result is readable.

| IGVTools 3.0.0 operation | Observed risk and precautions |
| --- | --- |
| `formatexp` | In-place formatting emptied the source table and returned 255. Keep a backup and format into a separate new file. |
| `count` | `-w 0` deleted both pre-existing TDF and WIG outputs, reported an arithmetic exception and returned 0. Use a positive integer window. A BED input name used as output gave 0 without a new result. Use fresh `.tdf` and `.wig` paths and check both when requesting both. |
| `toTDF` | For a GCT file and a positions table (`-p`), the conversion deleted a pre-existing `numbers.gct.igv` in `-t` for input `numbers.gct`, even on success. Use an empty private temporary directory for each run. A `.wig` output name gained `.tdf`. Specify a new `.tdf` path and verify the actual filename. |

**Keep `count` file output separate from `stdout`.** The original
`igvtools help count` allows `stdout` in either position of a comma-separated
output argument. In IGVTools 3.0.0, both the original tool and this package
returned 0 and wrote the named file in all four tests below.

| Output argument to avoid | What reached standard output |
| --- | --- |
| `a.wig,stdout` or `stdout,a.wig` | Only `Done`. The WIG data went to the file. |
| `a.tdf,stdout` or `stdout,a.tdf` | Progress text and WIG data shared the stream. A progress dot ran into the header (`.track type=wiggle_0`). A reader expecting a WIG header can reject it. |

For a WIG stream, use `stdout` alone. For files, choose new names ending
in lowercase `.tdf` or `.wig`. To get both, use one argument such as
`a.tdf,b.wig`. Keep backups and capture stdout and stderr separately.
Before passing results on, check that the WIG starts with the expected
`track` header and that the coordinates and values are correct. Confirm
each requested file is new and read it back, including the TDF.

Other names can be misleading. In tests with two names of the same type,
`count` selected only the last one. An existing first file kept its old
contents. Uppercase `.TDF` and `.WIG` produced no new file. The name
`wordtdf` produced `wordtdf.tdf`.

**Check the zoom levels in TDF files.** IGVTools 3.0.0 parses `count -z`
(`--maxZoom`) but ignores the value when building the TDF. With no option
and with values 0, 1, 2 and 7, native and packaged runs all produced levels
`z0` through `z7`. A readable WIG alongside the TDF does not verify the
requested limit. Do not rely on this option to limit levels or file size.
Use a TDF reader to list the datasets for the intended axis and check
their `z` numbers (for example, `/chr1/z7/mean`). The separate `toTDF`
conversion honored the requested maximum in these tests. It converts
existing values and does not perform the `count` calculation.

#### A local batch file

**A batch can save the wrong view and exit successfully.** With `-b` or
`--batch`, IGV Desktop 3.0.0 uses the script for initialization. This applies
to the default desktop, explicit `igv` (including arguments after `--`)
and `igv-gui -- -b commands.txt`. In native IGV and this package, a script
that selected a reference and exported a snapshot and session omitted the
track and range given on the command line. The window closed with status 0.
IGV received those arguments. It skipped the usual startup loading step.

For normal startup with a track, a saved session or an initial locus,
omit the batch option. In a batch, do not depend on positional files,
session settings, `--name`, `--locus` or a trailing location. The usual
handling of associated index and coverage arguments also belongs to the
non-batch loading step. Offline launch still checks the supplied reference
or shared member. The script can select a different one. Put `genome`
first and explicitly `load` each track and `goto` the desired range.
For a shared member, keep the read-only mount and `--resource ID--VERSION`
and use `genome /igv-resources/ID--VERSION/genome.json` in the script.
Replace the placeholder with the actual installed member. Check track
names, settings and visible boundaries independently.

The following example uses files from the current working directory. It assumes
a local axis named `chr1` with at least 1,000 positions. Substitute your own
locus and fresh filenames for each run.

```text
genome ./reference.fa
load ./sorted.bed
snapshotDirectory .
goto chr1:1-1000
snapshot view.png
setSleepInterval 500
goto chr1:1-1000
snapshot view-checked.png
saveSession ./view.json
```

The first PNG can show diagonal stripes in place of a ruler while the tracks
look correct. We observed this in IGV even without resizing the window.
A default view can also cover only part of the range, particularly with a
saved UI scale. Set the locus before the first snapshot. The browser helper
sets initial frame bounds before batch execution and checks the resulting
window. Avoid resizing during export. The delay only paces the commands.
Check each PNG for the intended locus, ruler ticks and labels, and track contents.
Edge labels can be clipped even with an intact ruler. Move the edge of
interest toward the middle for a second look. If the ruler or a track is
missing, let the layout settle, navigate to the intended locus
again and export under a fresh name. Verify it before use.

The batch can write PNGs and JSON without dismissing the interactive catalog
warning. The GUI stays open until stopped. A batch that exits before readiness
can produce a startup failure.
Always include a directory when saving a new session. With just a basename,
the original 3.0.0 batch runner can stall without writing the session or
executing subsequent instructions. Use `./view.json` in the working directory.
In IGV 3.0.0, `saveSession ./view.xml` creates `view.xml.json`. Use a new
`.json` path and verify the saved reference, tracks and locus. Reopen with
`taf-igv igv-gui --genome reference.fa -- view.json`.

#### If batch outputs are missing

The default desktop command, direct `igv` on X11 with `-b commands.txt` and
`igv-gui` with `-- -b commands.txt` use IGV's batch runner. Even at normal
scale with local files, a Swing **Unexpected error** mentioning
`this.paintingChild` being null can interrupt loading. A window can be
`ready` while both the PNG and session JSON are missing. This occurred
intermittently with native IGV 3.0.0 and the browser launcher on ARM64
Docker at 1440×900 with saved preferences. Native IGV in AMD64 Docker
also showed the error with a batch containing `goto`. It can fail before
reaching that command. **Enter dismisses this error.
Do not expect the interrupted batch to resume.** Neither `goto` nor a
delay guarantees completion.

1. Check for newly written files. Inspect the terminal, the managed
   `app.log` (use `--log-dir logs` at launch) and `igv0.log` in saved state
   when available. Distinguish this error from the offline catalog warning,
   a bare session filename and a PNG with a missing ruler. One valid PNG
   does not guarantee that the remaining files were written.
2. Preserve the inputs, existing outputs and logs. Close the main window
   or stop the session as described above. Confirm that no writer remains.
   Back up the entire state directory, including hidden files, to a
   separate location outside that directory.
3. Create new working and state directories. Use verified copies of the
   inputs and, if needed, preferences from before the failure. Keep the
   originals untouched. Rerun with the intended locus and fresh names
   for both snapshots and the session. Check each PNG and reopen the
   JSON to verify the reference, tracks and locus.

#### Paths with spaces

IGV 3 also handled `genome reference.fa` and `genome "./reference data.fa"`
inside a batch file. Shell quoting differs from batch-file syntax. TAFFISH
command mode joins shell text. Pass literal quotes for paths containing spaces.

```sh
taf-igv igvtools sort "'input data.bed'" "'sorted data.bed'"
taf-igv igv-gui --genome "'reference data.fa'" -- "'sorted data.bed'"
```

Apply the same quoting to `--log-dir`, `--state-dir` and recipe or source
paths. Avoid shell metacharacters in filenames.

</details>

### TAFFISH help

```sh
taf-igv-v3.0.0-r1 --help
```

See [this release on TAFFISH Hub](https://taffish.github.io/en/apps/igv/3.0.0-r1/) for the original help and, where available, structured guides, parameters and command previews.

## Graphical Interface

On first offline launch, dismiss **Error loading genome list** with **OK** and check the local tracks. Close the IGV window or press Ctrl-C to stop.

## Inputs and Outputs

IGV accepts an indexed FASTA, a 2bit file or a complete local genome JSON. For sorted BED tracks, verify that the `.idx` file exists. Never sort in place: even a hard link to the input can cause data loss.

## Technical Details

Release: [v3.0.0-r1](https://github.com/taffish/igv/tree/v3.0.0-r1) · [Package manifest](https://github.com/taffish/igv/blob/40892366fb9f649ed0caa4cce4896dda16130be6/taffish.toml) · Image: `ghcr.io/taffish/igv:3.0.0-r1`

<details>
<summary>Package overview</summary>

This package runs IGV Desktop 3.0.0 and IGVTools from the official Java
distribution. Release `3.0.0-r1` includes a supervised noVNC desktop for browser
access. The upstream Java code and its algorithms are unchanged.

</details>

<details>
<summary>Installation notes and alternatives</summary>

```sh
taf update
taf install igv
# Exact release:
taf install igv 3.0.0-r1
# Local checkout, from this app directory:
taf install --from .
```

`taf-igv --help` shows use-time help. `taf-igv -- --help` and
`taf-igv -- --version` call IGV. `taf-igv igvtools help count` opens the corresponding tool help. No separate installation of Java or a host desktop is required.

</details>

<details>
<summary>Runtime state and online sources</summary>

Private HOME, XDG and temporary directories are created per session. Normal
shutdown removes only that session's runtime data and owned display endpoints.
No write to the image's /opt tree or another user's HOME is required.
Use `--log-dir logs` to retain component logs, process IDs and geometry receipts;
private VNC credentials are removed even when diagnostics are retained.
Cleanup errors are reported and cause failure; suspect paths are retained for
diagnosis rather than followed through replacement symlinks.

Preferences and upstream-managed downloads are ephemeral unless you explicitly
supply an existing writable state directory:

```sh
mkdir -p state
# Add the chosen backend's GUI port options from above.
taf-igv igv-gui --state-dir state --allow-network -- --genome hg38
```

`--allow-network` is an explicit opt-in to IGV's hosted catalogs, tracks and other
online facilities. The state directory must be a persistent writable mount.
Such upstream downloads are not a TAFFISH-verified shared library: they may lack
fixed checksums and can be changed by IGV. Never point this writable state root at
the read-only shared references below. For the direct launcher/IGVTools, the
equivalent variables are `IGV_ALLOW_NETWORK=1` and `IGV_STATE_DIR`, explicitly
passed into the container with the backend's environment options.

Offline launch requires explicit local inputs. The launcher disables the IGV
command listener and directs default HTTP(S) lookups to unused loopback port 9.
IGV can still *attempt* hosted catalog lookups and report connection failures.
No implicit catalog download is needed. In a shared network namespace, keep that
port unused. The launcher configuration cannot isolate untrusted sessions,
plugins, Java options or servers. Disable container networking for strict
offline jobs that do not need browser access.

IGV 3 reads a saved proxy before session overrides. Offline desktop startup
therefore fails early for a state directory with an active saved proxy. It leaves
that directory intact. Omit `--state-dir` for a private session or create a new
directory with no proxy. Keep online and offline state separate. Private fallback
preferences now live outside IGV's legacy import path, including on interrupted
first use. Use the
documented state options. The launcher rejects a custom `--igvDirectory`,
`--preferences` or command port. The managed browser port is separate.

#### Keeping desktop preferences and sessions

For `igv-gui --state-dir state` or direct `igv` with `IGV_STATE_DIR`, use a
private writable directory on a persistent mount. **Reserve the entire
directory for IGV state.** Keep all other files, including backups and
exports, outside it. Back it up before use.

Session autosaves are separate from preference writes. With autosave on
exit enabled, IGV can replace `autosave/exit_session_autosave.json`. With
timed autosaves enabled, IGV tries to delete excess entries in
`autosave/`. Only the exit autosave is excluded. Even unrelated
files can be deleted. Check the directory before reuse. If you find
unrelated files there, stop all writers, copy the entire state directory
elsewhere and verify the copy. Start again in a new, empty directory.

Use physical paths and one writable regular `prefs.properties` file without
links. An empty directory works. Do not move the directory, edit the file
or run another writer while IGV is open. A directory lock guards cooperating
launchers on the same filesystem. Serialize externally across hosts or VMs.

IGV 3.0.0 can drop keys from the saved file when given temporary overrides.
The launcher uses IGV's public preferences API and a memory copy. Close the
main window normally to save ordinary changes. A failure, Ctrl-C or TERM
can discard this session's preference changes. Logs, caches, downloads and
user exports can already be on disk. The command listener setting,
offline proxy and provisioning overrides and the managed window bounds
remain session-only. Their original values, including an enabled listener,
are preserved. Review them before using unwrapped IGV. A direct X11 window
can still save its bounds. Do not enable a command port during a session.

A changed file or directory can prevent saving. Check the launcher exit
status and messages. On an interrupted write, stop all writers and copy
the entire directory, including hidden files. Inspect `prefs.properties`
and any `.taf-igv-prefs-*.previous` (prior file) and `.pending` (proposed
file) before restoring a verified copy as `prefs.properties` in a fresh
directory. Leftover transaction files block reuse. Keep the original for
recovery. A mount must support locks and no-replace renames. The tiny Java
adapter is compiled with Eclipse ECJ 3.40.0 at build time. Only the class
ships with IGV, and the original JAR remains unchanged.

</details>

<details>
<summary>Security, scope and provenance</summary>

The HTTP UI has **no TLS** and no authentication by default. Always bind the host
port to loopback and use SSH for remote access. `--password-file` provides legacy
VNC authentication (1–8 bytes), not encryption; the old `--password` option exposes
a secret in argv and is discouraged. Never expose VNC or the IGV command socket.
Multiuser public deployments require site-managed authentication/TLS outside this app.

IGV-Web, igv.js, igv-notebook and igv-reports are independently versioned companions,
not dependencies invoked by IGV Desktop. They are not bundled. Normal IGV snapshots
and sessions are native outputs; this app does not invent a new scientific report.

The official v3.0.0 tag is `d5e2802a8422c917fe44fbcb14500f9092be7877`.
The official all-platform zip SHA256 is
`e6890955889057402434ee46226f30ef4f9e57b56161e850b844900e9087a60d`.
This candidate follows the upstream tag. The project homepage has also
described the 3.0 line as beta. Confirm the release status for your deployment.
Compared with 2.19.9, the new distribution uses the Java classpath and
`org.igv` entry points. It no longer supplies a dedicated HiDPI shell script.
The package retains the existing command with Java scaling, uses the bundled
`igv.args`, and drops the obsolete path-based local catalog override.
The upstream IGV, Java look-and-feel artwork and slider notices are preserved
in `/opt/igv`.

Debian Bookworm base is manifest-pinned; APT security packages remain a moving
source, with drift/retention comments beside the relevant Dockerfile instructions.
Temurin 21.0.13.1+2 and noVNC 1.7.0 archives are byte-pinned for each architecture.
No GUI, timing-sensitive integration test or CPU-specific output assertion runs
during Dockerfile construction. Full runtime checks run separately.

IGV metadata catalog snapshot:
`igvteam/igv-data@28a3b40cdb8313e90e84617e5336f3f947221c0d`.
The reviewed recipe is a deliberate sequence-only local configuration based on
that source; optional annotation/hub URLs remain outside its claimed scope.
The full MIT metadata notice and UCSC resource-use references are stored in the
recipe and installed RESOURCE_LICENSE.txt. The image's IGV/JRE/noVNC distribution
licenses remain with their upstream files. Packaging license: Apache-2.0; IGV: MIT.

</details>

<details>
<summary>Development checkout</summary>

The short `taf run -- --version` and `taf run igvtools help` commands worked
with TAFFISH 0.13.0. **Avoid `taf run igv-gui` for long sessions.** In a Docker
checkout test, startup messages were buffered. Ctrl-C returned 1 while the
container kept running. If this happens, verify the container ID, image, command
and working directory before stopping only that session. For a local candidate,
build once and use the generated wrapper with the backend settings above.

```sh
taf build
TAFFISH_CONTAINER_BACKEND=docker \
TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:5801:5801" \
./target/taf-igv-v3.0.0-r1 igv-gui --genome reference.fa -- sorted.bed
```

Use the installed `taf-igv` after installation. Release source includes
`target/.gitkeep` and excludes generated wrappers and build snapshots.

</details>

<details>
<summary>Verification and limits</summary>

| Native platform | Tested backends | Candidate image size in bytes |
| --- | --- | ---: |
| linux/arm64 | Docker and Podman | 770,715,393 |
| linux/amd64 on xjp | Docker, Podman and Apptainer | 772,169,071 |

Sizes are Docker image inspection values. The main components are Debian,
the X desktop, Temurin and the IGV distribution. No large reference library
is baked into the image.

Offline checks included read-only non-root Docker and Podman runs and a
read-only SIF on xjp. The first SIF window-manager fault test timed out
waiting for an export before fault injection. Later runs passed on the same
SIF. The cause remains unknown. Generated wrapper checks covered CLI outputs,
aliases, X windows, real browser access,
menu input, scaling, batch PNG and session export, Ctrl-C, TERM, normal close,
failed supporting processes, busy ports and temporary-file cleanup. A browser
test also saved an image through the File menu and changed the zoom level.

Resource checks used small synthetic files. They exercised local installation,
a controlled HTTPS fixture, resume and error handling, checksums, read-only
binding, repeat installation and access from a second container UID.
The bundled recipe was inspected and dry-run only. Production references,
external hosted services, real credentials, every file format and scientific
interpretation are outside this test. Local verification does not publish a
release.

</details>

## License and Citation

TAFFISH packaging: `Apache-2.0`.

Upstream license information: MIT.

### References

- Manual: https://igv.org/doc/desktop/
- Source: https://github.com/igvteam/igv/tree/v3.0.0
- Genome metadata: https://github.com/igvteam/igv-data
- Resource terms: https://hgdownload.soe.ucsc.edu/downloads.html
- Citation: Thorvaldsdottir, Robinson and Mesirov (2013), DOI 10.1093/bib/bbs017, PMID 22517427.

### Citing TAFFISH

Han K et al. [TAFFISH: shell-native command-level reproducibility for bioinformatics](https://doi.org/10.1093/bioinformatics/btag825). *Bioinformatics*. 2026;42(12):btag825.
