#!/usr/bin/python3 -I
"""Container runtime paths and explicit resource selection; upstream Java is unchanged."""
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import signal
import stat
import subprocess
import sys
import tempfile
import uuid
from xml.sax.saxutils import quoteattr


def resources():
    return runpy.run_path('/opt/igv/libexec/igv-resources.py')


def shared_check():
    if os.environ.get('TAFFISH_IGV_RESOURCE_ACTIVE') == '1':
        resources()['verify_root'](Path('/igv-resources'))


def resource_genome(member):
    module = resources()
    module['safe_name'](member)
    root = Path('/igv-resources')
    module['verify_root'](root)
    module['verify'](root / member, member)
    return str(root / member / 'genome.json')


def local_genome(value):
    path = Path(value).resolve(strict=True)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError('reference must be a nonempty local file')
    if path.suffix.lower() in ('.fa', '.fasta', '.fna'):
        index = Path(str(path) + '.fai')
        if not index.is_file() or not index.stat().st_size:
            raise ValueError('prepare the local FASTA .fai index first (igvtools index reference.fa)')
    elif path.suffix.lower() == '.json':
        data = json.loads(path.read_text())
        if not isinstance(data, dict) or not (data.get('twoBitURL') or data.get('fastaURL')):
            raise ValueError('local genome JSON requires a sequence source')
        def check(node, key=''):
            if key in {'hubs', 'urlTemplate'}:
                raise ValueError('offline genome cannot contain remote hubs/templates')
            if key.lower().endswith('url'):
                if not isinstance(node, str) or '://' in node:
                    raise ValueError('offline genome contains a remote reference')
                target = Path(node) if Path(node).is_absolute() else path.parent / node
                if not target.is_file() or not target.stat().st_size:
                    raise ValueError('missing local genome component: ' + str(target))
            elif isinstance(node, dict):
                for k, v in node.items():
                    check(v, k)
            elif isinstance(node, list):
                for v in node:
                    check(v)
        check(data)
        if data.get('fastaURL') and not data.get('indexURL'):
            raise ValueError('offline FASTA genome JSON requires indexURL')
    elif path.suffix.lower() != '.2bit':
        raise ValueError('offline reference must be indexed FASTA, 2bit or a complete local JSON')
    return str(path)


def fields(data):
    # Same line and category semantics as PreferencesManager.load, including
    # repeated sections, values containing '=' and last assignment wins.
    section = 'NULL'
    for line in re.split(r'\r\n?|\n', data.decode('utf-8')):
        if line.startswith('##'):
            section = line[2:].strip()
            continue
        key, sep, value = line.partition('=')
        if sep and key:
            yield (section, key), value


def saved_proxy(settings):
    port = settings.get('PROXY.PORT', '')
    return (settings.get('PROXY.USE', '').lower() == 'true'
            and bool(settings.get('PROXY.HOST', '').strip())
            and bool(re.fullmatch(r'[+]?\d+', port)) and 0 < int(port) <= 65535)


def merged_preferences(original, saved, reserved):
    # IGV 3.0.0 drops all overridden keys when printing, even pre-existing
    # values. Keep those keys from the original *generic* section only.
    before, after = dict(fields(original)), dict(fields(saved))
    if not saved.endswith(b'\n') or not {b'##RNA', b'##THIRD_GEN'} <= set(saved.splitlines()):
        raise ValueError('incomplete IGV preference save; original retained')
    for group, key in list(after):
        if group == 'NULL' and key in reserved:
            del after[group, key]
    for (group, key), value in before.items():
        if (group == 'NULL' and key in reserved) or group not in ('NULL', 'RNA', 'THIRD_GEN'):
            after[group, key] = value
    if after == before:
        return original
    # Keep comments, unknown sections and unchanged lines in place. Apply
    # ordinary edits (including deletions) and append new keys by section.
    lines = []
    group = 'NULL'
    for line in re.split(r'\r\n?|\n', original.decode('utf-8')):
        if line.startswith('##'):
            group = line[2:].strip()
        else:
            key, sep, value = line.partition('=')
            if sep and key and after.get((group, key)) != before.get((group, key)):
                continue
        lines.append(line)
    if lines[-1] == '':
        lines.pop()
    for (category, key), value in after.items():
        if value != before.get((category, key)):
            if category != group:
                lines.append('##' + category)
                group = category
            lines.append(key + '=' + value)
    return ('\n'.join(lines) + '\n').encode('utf-8')


class DesktopPreferences:
    """Give IGV an anonymous working copy. Publish only after a normal close."""
    name = 'prefs.properties'
    prefix = '.taf-igv-prefs-'

    def __init__(self, state, create=False):
        helpers = resources()
        self.promote = helpers['promote']
        self.durable_mode = helpers['durable_mode']
        self.copy = None
        path = Path(os.path.abspath(state))
        if create and not path.exists():
            if path.resolve() != path:
                raise ValueError('use a physical IGV_STATE_DIR without symlinks')
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.root = helpers['Directory'](path)
        try:
            if self.root.path != path:
                raise ValueError('use a physical state directory without symlinks')
            try:
                fcntl.flock(self.root.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError('state directory in use; close the other session or choose a separate directory')
            if any(name.startswith(self.prefix) for name in self.root.names()):
                raise ValueError('unfinished preference save; back up this directory and inspect .taf-igv-prefs-* before reuse')
            self.original = b''
            self.identity = None
            if self.root.exists(self.name):
                self.identity, self.original = self.read(self.name)
            self.settings = {key: value for (category, key), value in fields(self.original)
                             if category == 'NULL'}
        except BaseException:
            self.close()
            raise

    def read(self, name):
        info = self.root.info(name)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_mode & 0o222:
            raise ValueError('prefs.properties must be a writable single-link regular file; back up and use a private copy')
        with os.fdopen(self.root.file(name, os.O_RDWR), 'rb') as source:
            data = source.read()
            check = os.fstat(source.fileno())
        def stamp(s):
            # A Mac bind mount can update ctime after creating a file, even
            # without a write. Check identity, access, mtime and exact bytes.
            return (s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode, s.st_size, s.st_mtime_ns)
        if stamp(info) != stamp(check) or stamp(check) != stamp(self.root.info(name)):
            raise ValueError('preferences changed while reading; close other writers and retry')
        return stamp(check), data

    def prepare(self, entries):
        self.reserved = {entry.partition('=')[0] for entry in entries}
        # Main discards all options on parser failure. Seed the copy with
        # the listener disabled even when --preferences is never processed.
        self.seed = self.original + b'\n##NULL\nPORT_ENABLED=false\n'
        self.copy = os.fdopen(os.memfd_create('igv-preferences'), 'w+b')
        self.copy.write(self.seed)
        self.copy.flush()
        if self.identity is None:
            with os.fdopen(self.root.file(self.name, os.O_CREAT | os.O_EXCL | os.O_RDWR), 'wb') as new:
                os.fchmod(new.fileno(), 0o600)
            self.identity, data = self.read(self.name)
            if data:
                raise ValueError('preferences changed during creation; retained')
        self.verify()

    def verify(self):
        self.root.guard()
        if self.read(self.name) != (self.identity, self.original):
            raise ValueError('prefs.properties changed during this session; concurrent edits retained')

    def commit(self):
        if self.copy is None:
            return
        self.verify()
        self.copy.seek(0)
        saved = self.copy.read()
        if saved == self.seed:
            return
        merged = merged_preferences(self.original, saved, self.reserved)
        if merged == self.original:
            return
        token = self.prefix + uuid.uuid4().hex
        pending, previous = token + '.pending', token + '.previous'
        root = self.root
        try:
            with os.fdopen(root.file(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL), 'wb') as out:
                out.write(merged)
                out.flush()
                uid, gid, mode = self.identity[2:5]
                if (os.geteuid(), os.getegid()) != (uid, gid):
                    os.fchown(out.fileno(), uid, gid)
                self.durable_mode(out.fileno(), mode & 0o777, lambda: root.info(pending))
            staged = self.read(pending)
            if staged[1] != merged:
                raise ValueError('staged preferences changed')
            self.verify()
            # renameat2(NOREPLACE) claims the current entry without ever
            # replacing another writer's file. Check again after the move.
            self.promote(root, self.name, previous)
            try:
                moved = self.read(previous)
                if moved != (self.identity, self.original):
                    raise ValueError('preferences changed during save')
                if self.read(pending) != staged:
                    raise ValueError('staged preferences changed during save')
                self.promote(root, pending, self.name)
            except BaseException:
                self.promote(root, previous, self.name)
                raise
            root.guard()
            if self.read(previous) != moved or self.read(self.name)[1] != merged:
                raise ValueError('preferences changed after save')
            os.unlink(previous, dir_fd=root.fd)
        except Exception as error:
            raise RuntimeError(f'preference save interrupted; back up state and inspect {token}.*: {error}') from error

    def close(self):
        try:
            if self.copy is not None:
                self.copy.close()
        finally:
            os.close(self.root.fd)


def session_preferences(home, entries):
    # If parsing fails Main can discard both --preferences and --igvDirectory.
    # Give DirectoryManager a private fallback via its Java Preferences key.
    # Never seed ~/igv/prefs.properties: IGV migrates that legacy file into
    # every newly selected state directory before applying session overrides.
    fallback = home / 'fallback'
    fallback.mkdir(mode=0o700)
    prefs = fallback / 'prefs.properties'
    prefs.write_text('\n'.join(entries) + '\n')
    node = home / '.java' / '.userPrefs' / 'org' / 'igv'
    node.mkdir(mode=0o700, parents=True)
    (node / 'prefs.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE map SYSTEM "http://java.sun.com/dtd/preferences.dtd">\n'
        '<map MAP_XML_VERSION="1.0">'
        f'<entry key="igvDir" value={quoteattr(str(fallback))}/></map>\n',
        encoding='utf-8')
    return prefs


def java_command(name, args, env, frame=None, preferences=None):
    shared_check()
    network = env.get('IGV_ALLOW_NETWORK', '0')
    if network not in ('0', '1'):
        raise ValueError('IGV_ALLOW_NETWORK accepts only 0 or 1')
    home = Path(env['HOME'])
    state = Path(env.get('IGV_STATE_DIR', str(home / 'igv')))
    if network == '1' and not env.get('IGV_STATE_DIR'):
        raise ValueError('online use requires an explicit writable IGV_STATE_DIR')
    if preferences is None:
        state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not os.access(state, os.W_OK):
        raise ValueError('IGV_STATE_DIR must be writable; shared reference libraries stay read-only')
    version_help = args[:1] in (['--version'], ['--help'], ['-h'], ['-v'])
    gui = name != 'igvtools' or args[:1] == ['gui']
    desktop = name == 'igv'
    args = list(args)
    if desktop and args[:1] == ['-v']:
        args = ['--version']
    if desktop and args[:1] == ['-h']:
        args = ['--help']
    if gui and not (desktop and version_help) and not env.get('DISPLAY'):
        raise ValueError('no X DISPLAY is available; use igv-gui for browser access')
    if desktop and not version_help:
        selected = None
        for i, token in enumerate(args):
            if token in ('-g', '--genome'):
                if i + 1 == len(args):
                    raise ValueError('missing genome argument')
                selected = args[i + 1]
                if network == '0':
                    args[i + 1] = local_genome(selected)
        if network == '0' and selected is None:
            raise ValueError('local reference required: --genome reference.fa; no implicit download')
        if network == '0' and any('://' in token for token in args):
            raise ValueError('remote input requires explicit IGV_ALLOW_NETWORK=1 and IGV_STATE_DIR')
        # IGV skips these keys when it saves preferences. Persistent states
        # therefore use a separate copy and a checked merge on normal close.
        entries = ['PORT_ENABLED=false']
        if frame is not None:
            entries.append('IGV.Bounds=' + ','.join(map(str, frame)))
        if network == '0':
            # Main initializes the proxy from saved state BEFORE --preferences.
            # Never use an existing online proxy for an offline session.
            if preferences is not None and saved_proxy(preferences.settings):
                raise ValueError('saved proxy is enabled; use a separate offline state directory')
            entries += ['PROVISIONING_URL_DEFAULT=', 'PROVISIONING.URL=',
                        'PROXY.USE=true', 'PROXY.HOST=127.0.0.1', 'PROXY.PORT=9',
                        'PROXY.TYPE=HTTP', 'PROXY.DISABLE_CHECK=true']
        # Do not silently override a second user preferences file.
        if any(token.split('=', 1)[0] in ('-o', '--preferences', '--igvDirectory', '-p', '--port') for token in args):
            raise ValueError('use IGV_STATE_DIR/igv-gui --state-dir; custom preferences and command ports are not exposed by this launcher')
        prefs = session_preferences(home, entries)
        if preferences is not None:
            preferences.prepare(entries)
        args = ['--igvDirectory', str(state), '--preferences', str(prefs)] + args
    if name == 'igvtools' and network == '0':
        if any('://' in token for token in args):
            raise ValueError('remote input requires explicit IGV_ALLOW_NETWORK=1 and IGV_STATE_DIR')
        if args and args[0].lower() in ('count', 'totdf', 'tile') and len(args) >= 4:
            if not Path(args[-1]).is_file():
                raise ValueError('IGVTools requires an explicit local genome file; aliases would download')
    heap = env.get('IGV_JAVA_XMX' if desktop else 'IGVTOOLS_JAVA_XMX', '4g' if desktop else '1500m')
    if not re.fullmatch(r'[1-9][0-9]*[mMgG]', heap):
        raise ValueError('heap must be a positive m/g value')
    command = ['/opt/java/bin/java', '@/opt/igv/igv.args', '-Xmx' + heap,
               '-Duser.home=' + str(home), '-Djava.io.tmpdir=' + env.get('TMPDIR', '/tmp')]
    if network == '0':
        command += ['-Dhttp.proxyHost=127.0.0.1', '-Dhttp.proxyPort=9',
                    '-Dhttps.proxyHost=127.0.0.1', '-Dhttps.proxyPort=9', '-Dhttp.nonProxyHosts=']
    if not gui or (desktop and version_help):
        command += ['-Djava.awt.headless=true']
    if name == 'igvtools_gui_hidpi':
        command += ['-Dsun.java2d.uiScale=2']
    if name in ('igvtools_gui', 'igvtools_gui_hidpi'):
        args = ['gui'] + args
    # IGV 3 uses the distribution classpath. HiDPI is the upstream Java scale option.
    main_class = 'org.igv.ui.Main' if desktop else 'org.igv.tools.IgvTools'
    if preferences is not None and preferences.copy is not None:
        command += ['-Dtaffish.preferences=/proc/self/fd/' + str(preferences.copy.fileno())]
        return command + ['-cp', '/opt/igv/lib/*:/opt/igv/libexec', 'TafIgv'] + args
    return command + ['-cp', '/opt/igv/lib/*', main_class] + args


def main():
    name = Path(sys.argv[0]).name
    number = 0
    child = None
    preferences = None
    def stop(sig, _):
        nonlocal number
        number = number or sig
        if child is not None and child.poll() is None:
            child.terminate()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, stop)
    try:
        with tempfile.TemporaryDirectory(prefix='igv-runtime-') as private:
            env = dict(os.environ, HOME=private)
            if (name == 'igv' and env.get('IGV_STATE_DIR')
                    and sys.argv[1:2] not in (['--version'], ['--help'], ['-v'], ['-h'])):
                preferences = DesktopPreferences(env['IGV_STATE_DIR'], create=True)
            command = java_command(name, sys.argv[1:], env, preferences=preferences)
            if number:
                return 128 + number
            fds = (preferences.copy.fileno(),) if preferences else ()
            child = subprocess.Popen(command, env=env, pass_fds=fds)
            if number:
                child.terminate()
            while child.poll() is None:
                try:
                    child.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    if number:
                        try:
                            child.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            child.kill(); child.wait(timeout=3)
            if preferences and not number and child.returncode == 0:
                preferences.commit()
            return 128 + number if number else (child.returncode if child.returncode >= 0 else 128 - child.returncode)
    except Exception as error:
        print(name + ': ' + str(error), file=sys.stderr)
        return 1
    finally:
        if preferences is not None:
            preferences.close()
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait(timeout=3)


if __name__ == '__main__':
    sys.exit(main())
