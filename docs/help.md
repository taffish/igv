taf-igv 3.0.0-r1 — IGV Desktop, IGVTools and browser viewing.
Usage: taf-igv --help  # Wrapper. IGV uses taf-igv -- --help or taf-igv -- --version
  taf-igv igvtools <command> [arguments]    # See taf-igv igvtools help count
  taf-igv igv-gui --genome reference.fa [options] -- [IGV arguments]  # See taf-igv igv-gui --help
Local files (use a writable directory, remote arguments blocked by default):
    taf-igv igvtools index reference.fa
    taf-igv igvtools sort input.bed sorted.bed
    taf-igv igvtools index sorted.bed
  Expect reference.fa.fai, sorted.bed and sorted.bed.idx. Back up files. Use new paths.
  sort replaces output and can empty its input via the same file or a hard link (Done, 0).
  In-place formatexp can empty input (255). Sort before index. Unsorted input or a missing
  sort/index output directory can give 0 without a file. Verify all sidecars.
  count -w 0 can delete both old TDF and WIG files and return 0. Use a positive integer.
  A BED output name can yield no new file. For count, avoid comma pairs with stdout.
  Either order can write the file and exit 0. With .wig, stdout can contain just Done.
  With .tdf, progress dots can touch the WIG track header on stdout. Use stdout alone
  or fresh lowercase .tdf or .wig paths (one each at most, a.tdf,b.wig). Check headers and rows.
  count ignores -z/--maxZoom (even 0 gave z0 through z7). Do not rely on it to cap file
  size. Check levels in a TDF reader. toTDF honored the zoom limit.
  toTDF with GCT and positions can delete NAME.gct.igv in -t even on success.
  Use a private empty temp directory and a .tdf output or check for added .tdf.
  Empty calls, bad options or missing/bad values can give 0. Unknown commands, missing inputs,
  empty sizes or missing count/toTDF/formatexp output dirs can give 255. Check both
  streams and read back files even after Done or URL errors. Supply tab-separated .chrom.sizes.
    taf-igv igvtools count sorted.bed coverage.tdf reference.chrom.sizes
    taf-igv igvtools toTDF values.wig values.tdf reference.chrom.sizes
    taf-igv igvtools formatexp numbers.gct formatted.gct

Browser session (run in the directory containing the reference and tracks):
    TAFFISH_CONTAINER_BACKEND=docker TAFFISH_DOCKER_RUN_ARGS="-p 127.0.0.1:5801:5801" taf-igv igv-gui --genome reference.fa
    TAFFISH_CONTAINER_BACKEND=podman TAFFISH_PODMAN_RUN_ARGS="-p 127.0.0.1:5801:5801" taf-igv igv-gui --genome reference.fa
    TAFFISH_CONTAINER_BACKEND=apptainer taf-igv igv-gui --bind-address 127.0.0.1 --genome reference.fa
  Open http://127.0.0.1:5801/vnc.html?autoconnect=1&resize=scale after "ready".
  Remote server: ssh -N -L 5801:127.0.0.1:5801 USER@HOST
  Use -p 127.0.0.1:15801:5801 with --host-port 15801. Linux Apptainer shares
  host networking (no -p, use --port 15801). Open and forward 15801 at both ends.
  Keep HTTP local (no TLS or password by default). Tunnel with SSH. Keep VNC and
  IGV command ports private. --password-file secret.txt adds VNC auth, no encryption.
  Close the window or use Ctrl-C (130). Attached runtime TERM gives 143.
  Group TERM can hide messages. Hangup can leave a session. Read both streams
  continuously. On macOS, paused terminal reads can leave Podman waiting after
  container exit. Check the exact container, ports and client. Avoid repeated signals.
  igv-gui --tools opens IGVTools. On X use igv --genome reference.fa or igvtools_gui.
  With --outdir views, outer --genome and offline -g/--genome after -- use the
  launch directory. Lookup can fail or select the wrong file. Tracks and scripts
  can use views. Stay offline, omit --outdir and check the reference path and axes.
  UI_SCALE 3/4 cannot fit 1440x900. For right toolbar clipping use --geometry
  1920x1440 (2x on 1440x900) or 3840x2160 (3x/4x on 1920x1440). Check for 4x
  number overlap. Try fresh state and noVNC scaling. Zoom cannot undo clipping.
  ready confirms a window and connection. Press OK or Enter on the offline genome
  list warning. Check the reference, tracks, locus and ruler. If only the locus
  disagrees, enter it again. Local loading can stop without -b. Once on ARM64 Docker,
  igv-gui --genome reference.fa -- fresh.json showed a second dialog with
  "Unexpected error: null" and no tracks. Never save an empty view over a session.

Desktop batches (default or direct X11 igv, or igv-gui -- -b commands.txt)
  -b/--batch uses the script for startup. Even with exit 0, exports can lack
  command-line tracks and locus. Omit it to load a session or tracks normally.
  Offline reference checks still apply. Start the script with genome ./reference.fa
  (or genome /igv-resources/ID--VERSION/genome.json for the mounted member).
  Use load for tracks and goto before snapshot. Check names, tracks, reference,
  locus and ruler labels in every export. The first PNG can show stripes instead
  of a ruler. Scaling can crop the range. Recenter, repeat goto and save to new names.
  Use saveSession ./view.json on a mount. A bare name can stall without saving.
  saveSession ./view.xml creates ./view.xml.json. Reopen and verify all paths.
  A Swing Unexpected error (null paintingChild) can stop a batch at normal scale
  with no PNG or JSON. Enter dismisses it. Neither Enter, goto nor delays ensure success.
For load or batch errors, check files, app.log (igv-gui --log-dir logs) and igv0.log.
  Preserve inputs, sessions, outputs, logs and backups. Stop all writers. Back up
  all state including hidden .taf-igv-prefs-* files. Check all paths and indexes
  inside the container, including absolute paths. Exit autosaves can lack tracks.
  Try verified copies in fresh work and exclusive state directories. Use new names.
  State is temporary by default. Reserve --state-dir state (IGV_STATE_DIR for
  direct igv) for IGV alone. One writer, no links. Keep all other files, backups
  and exports outside. Exit autosave can replace autosave/exit_session_autosave.json.
  Timed rotation can delete unrelated files in autosave/. Verify backups before reuse.
  Close normally to save preferences. Interrupts can lose edits. Command port,
  offline proxy/provisioning and managed bounds stay temporary. Offline startup
  rejects a saved active proxy. Choose separate proxy-free state.

Shared references (explicit setup only, review with taf-igv igv-resources catalog)
  mkdir -p "$HOME/.local/share/taffish/resources/igv"
  Use one writer. Locks can differ across hosts and VMs. Export your backend's run args:
    Docker: TAFFISH_DOCKER_RUN_ARGS="-v $HOME/.local/share/taffish/resources/igv:/resources:rw"
    Podman: TAFFISH_PODMAN_RUN_ARGS="-v $HOME/.local/share/taffish/resources/igv:/resources:rw"
    Apptainer: TAFFISH_APPTAINER_RUN_ARGS="--bind $HOME/.local/share/taffish/resources/igv:/resources:rw"
    TAFFISH_IGV_RESOURCE_AUTO_MOUNT=0 taf-igv igv-resources install --genome sacCer3 --resource-root /resources --rights-reviewed --dry-run
    TAFFISH_IGV_RESOURCE_AUTO_MOUNT=0 taf-igv igv-resources install --genome sacCer3 --resource-root /resources --rights-reviewed --allow-network
  Unset the :rw run args. Use your browser settings above and read-only discovery below.
    taf-igv igv-gui --resource sacCer3--GCF_000146045.2-sequence-20261122
  Read-only discovery checks $HOME/.local/share/taffish/resources/igv, then
  /usr/local/share/taffish/resources/igv and /opt/taffish/resources/igv. Override with
  TAFFISH_IGV_RESOURCE_PATH=/absolute/root or disable with TAFFISH_IGV_RESOURCE_AUTO_MOUNT=0.
  Auto paths exclude whitespace, commas, colons and glob characters. See README for spaces and site setup.
  For manual use, disable discovery and bind SOURCE:/igv-resources:ro with -v (Docker/Podman) or --bind (Apptainer).
  Create state before --allow-network --state-dir state. IGV downloads bypass library checks.

TAFFISH joins command text. Quote spaces as below (also for GUI). Avoid shell metacharacters.
    taf-igv igvtools sort "'input data.bed'" "'sorted data.bed'"
https://github.com/taffish/igv   https://igv.org/doc/desktop/
